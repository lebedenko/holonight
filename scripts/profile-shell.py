#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Record Linux shell and optional compositor resource counters as private JSONL."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


CPU_FIELDS = {'user_ticks': 11, 'system_ticks': 12}
SWITCH_FIELDS = ('voluntary_ctxt_switches', 'nonvoluntary_ctxt_switches')
IO_FIELDS = ('read_bytes', 'write_bytes', 'cancelled_write_bytes')
DRM_MEMORY_UNITS = {'': 1, 'B': 1, 'KiB': 1024, 'MiB': 1024**2}
DRM_GROUPS = ('engine_ns', 'engine_capacity', 'memory_bytes', 'resident_bytes')
DRM_PREFIXES = {
    'drm-engine-capacity-': ('engine_capacity', None),
    'drm-engine-': ('engine_ns', {'ns': 1}),
    'drm-total-': ('memory_bytes', DRM_MEMORY_UNITS),
    'drm-memory-': ('resident_bytes', DRM_MEMORY_UNITS),
    'drm-resident-': ('resident_bytes', DRM_MEMORY_UNITS),
}
MEMORY_FIELDS = ('anon', 'file', 'shmem', 'kernel', 'sock', 'slab')


def read(path):
    try:
        return path.read_text(errors='replace')
    except OSError:
        return ''


def fields(text, separator=':'):
    return {key: value.strip() for line in text.splitlines()
            for key, found, value in [line.partition(separator)] if found}


def number(value, units=None):
    parts = value.split()
    if not parts or (units is None and len(parts) != 1):
        return None
    unit = parts[1] if len(parts) == 2 else ''
    if units is not None and (len(parts) > 2 or unit not in units):
        return None
    try:
        return int(parts[0]) * (1 if units is None else units[unit])
    except ValueError:
        return None


def selected(values, names):
    return {name: number(values.get(name, '')) for name in names}


def stat(path):
    text = read(path / 'stat')
    prefix, closing, suffix = text.rpartition(')')
    if not closing:
        return None
    values = suffix.split()
    if len(values) <= 19:
        return None
    return {'start_ticks': int(values[19]), 'name': prefix.partition('(')[2],
            **{name: int(values[index]) for name, index in CPU_FIELDS.items()}}


def entries(path):
    try:
        return sorted(path.iterdir(), key=lambda item: item.name)
    except OSError:
        return []


def cpu(path, identity):
    return {**identity, **selected(fields(read(path / 'status')), SWITCH_FIELDS)}


def drm_clients(path):
    clients = {}
    unidentified = False
    for descriptor in entries(path / 'fdinfo'):
        values = fields(read(descriptor))
        if 'drm-driver' not in values:
            continue
        # Client IDs are scoped to a DRM device. PCI drivers expose drm-pdev.
        # For other devices, use the character device minor when accessible.
        device = values.get('drm-pdev')
        if not device:
            try:
                device = str((path / 'fd' / descriptor.name).stat().st_rdev)
            except OSError:
                pass
        client_id = values.get('drm-client-id')
        if not device or client_id is None:
            unidentified = True
            continue
        key = f"{values['drm-driver']}/{device}/{client_id}"
        client = clients.setdefault(key, dict.fromkeys(DRM_GROUPS))
        for name, value in values.items():
            for prefix, (group, units) in DRM_PREFIXES.items():
                if not name.startswith(prefix) or name.startswith('drm-total-cycles-'):
                    continue
                if client[group] is None:
                    client[group] = {}
                counters = client[group]
                field = name.removeprefix(prefix)
                parsed = number(value, units)
                # Duplicates may be read at different times within a sample.
                old = counters.get(field)
                if old is None or (parsed is not None and parsed > old):
                    counters[field] = parsed
                break
    return {'clients': clients or None, 'unidentified_clients': unidentified}


def cgroup_memory(path, root):
    membership = next((line[3:] for line in read(path / 'cgroup').splitlines()
                       if line.startswith('0::/')), None)
    directory = root / membership.lstrip('/') if membership is not None and '..' not in Path(membership).parts else None
    return {'path': membership,
            'current_bytes': number(read(directory / 'memory.current')) if directory is not None else None,
            'swap_bytes': number(read(directory / 'memory.swap.current')) if directory is not None else None,
            'stat_bytes': selected(fields(read(directory / 'memory.stat'), ' '), MEMORY_FIELDS)
            if directory is not None else dict.fromkeys(MEMORY_FIELDS)}


def process(pid, proc_root=Path('/proc'), cgroup_root=Path('/sys/fs/cgroup')):
    path = proc_root / str(pid)
    identity = stat(path)
    if identity is None:
        return None
    threads = {}
    for thread in entries(path / 'task'):
        thread_identity = stat(thread)
        if thread_identity is not None:
            threads[thread.name] = cpu(thread, thread_identity)
    sample = {
        'pid': pid,
        **cpu(path, identity),
        'threads': threads or None,
        'pss_bytes': number(fields(read(path / 'smaps_rollup')).get('Pss', ''), {'kB': 1024}),
        'io_bytes': selected(fields(read(path / 'io')), IO_FIELDS),
        'cgroup_memory': cgroup_memory(path, cgroup_root),
        'drm': drm_clients(path),
    }
    current = stat(path)
    return sample if current is not None and identity['start_ticks'] == current['start_ticks'] else None


def counter_delta(current, previous, names):
    result = {}
    for name in names:
        new, old = current.get(name), previous.get(name)
        result[name] = new - old if new is not None and old is not None and new >= old else None
    return result


def same_process(current, previous):
    return (current is not None and previous is not None
            and current['pid'] == previous['pid'] and current['start_ticks'] == previous['start_ticks'])


def deltas(current, previous):
    if not same_process(current, previous):
        return None
    names = (*CPU_FIELDS, *SWITCH_FIELDS)
    threads = {}
    for tid, thread in (current['threads'] or {}).items():
        old = (previous['threads'] or {}).get(tid)
        if old is not None and old['start_ticks'] == thread['start_ticks']:
            threads[tid] = counter_delta(thread, old, names)
    engines = {}
    for key, client in (current['drm']['clients'] or {}).items():
        old = (previous['drm']['clients'] or {}).get(key, {})
        if client['engine_ns'] is not None:
            engines[key] = counter_delta(client['engine_ns'], old.get('engine_ns') or {}, client['engine_ns'])
    return {**counter_delta(current, previous, names), 'threads': threads or None,
            'io_bytes': counter_delta(current['io_bytes'], previous['io_bytes'], IO_FIELDS),
            'drm_engine_ns': engines or None}


def service_pid():
    value = subprocess.check_output(
        ['systemctl', '--user', 'show', '--property=MainPID', '--value', 'holonight-shell.service'],
        text=True, timeout=5)
    return int(value.strip())


def capture(write, resolve_shell, compositor_pid, duration, interval):
    start = time.monotonic()
    deadline = start + duration
    target = start
    previous_shell = previous_compositor = None
    write({'type': 'metadata', 'version': 1, 'clock_ticks_per_second': os.sysconf('SC_CLK_TCK'),
           'duration_seconds': duration, 'interval_seconds': interval})
    while True:
        now = time.monotonic()
        try:
            shell = process(resolve_shell())
        except (OSError, ValueError, subprocess.SubprocessError):
            shell = None
        if shell is None or (previous_shell is not None and not same_process(shell, previous_shell)):
            write({'type': 'end', 'reason': 'shell_unavailable' if shell is None else 'shell_replaced',
                   'elapsed_seconds': now - start})
            return False
        compositor = process(compositor_pid) if compositor_pid is not None else None
        write({'type': 'sample', 'elapsed_seconds': now - start, 'unix_seconds': time.time(),
               'shell': shell, 'shell_delta': deltas(shell, previous_shell),
               'compositor': compositor, 'compositor_delta': deltas(compositor, previous_compositor)})
        if target >= deadline or now >= deadline:
            write({'type': 'end', 'reason': 'duration_elapsed', 'elapsed_seconds': now - start})
            return True
        previous_shell, previous_compositor = shell, compositor
        target = min(deadline, start + (int((now - start) / interval) + 1) * interval)
        time.sleep(max(0, target - time.monotonic()))


def positive(value):
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError('expected finite positive seconds')
    return seconds


def pid_argument(value):
    pid = int(value)
    if pid <= 0:
        raise argparse.ArgumentTypeError('expected a positive PID')
    return pid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shell-pid', type=pid_argument, help='override systemd PID lookup')
    parser.add_argument('--compositor-pid', type=pid_argument)
    parser.add_argument('--duration', type=positive, default=1800, help='capture duration in seconds')
    parser.add_argument('--interval', type=positive, default=10, help='sampling interval in seconds')
    parser.add_argument('--output', type=Path, help='create a new file at this path')
    args = parser.parse_args()
    if args.output is None:
        output = tempfile.NamedTemporaryFile(mode='w', prefix='holonight-shell-profile-', suffix='.jsonl',
                                             delete=False, encoding='utf-8')
    else:
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        output = os.fdopen(fd, 'w', encoding='utf-8')
    with output:
        print(args.output or output.name, flush=True)

        def write(record):
            print(json.dumps(record), file=output, flush=True)

        def resolve_shell():
            return args.shell_pid if args.shell_pid is not None else service_pid()

        try:
            return 0 if capture(write, resolve_shell, args.compositor_pid, args.duration, args.interval) else 1
        except KeyboardInterrupt:
            write({'type': 'end', 'reason': 'interrupted'})
            return 130


if __name__ == '__main__':
    try:
        sys.exit(main())
    except OSError as error:
        sys.exit(f'profile-shell: {error}')
