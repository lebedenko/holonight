# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression tests for the shell sampler's Linux counter accounting."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
SPEC = importlib.util.spec_from_file_location('profile_shell', SCRIPTS / 'profile-shell.py')
profile = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(profile)


def process_sample(pid, start, ticks, engine, *, thread_start=1):
    return {
        'pid': pid, 'start_ticks': start, 'user_ticks': ticks, 'system_ticks': 0,
        'voluntary_ctxt_switches': ticks * 2,
        'threads': {'7': {'start_ticks': thread_start, 'user_ticks': ticks}},
        'io_bytes': {'read_bytes': ticks * 1024},
        'drm': {'clients': {'gpu/client': {'engine_ns': {'render': engine}}}},
    }


class ProfileShellTests(unittest.TestCase):
    def test_reports_cpu_context_switch_io_and_drm_deltas(self):
        old = process_sample(5, 1, 30, 200)
        new = process_sample(5, 1, 34, 280)
        delta = profile.deltas(new, old)
        self.assertEqual(delta['user_ticks'], 4)
        self.assertEqual(delta['voluntary_ctxt_switches'], 8)
        self.assertEqual(delta['threads']['7']['user_ticks'], 4)
        self.assertEqual(delta['io_bytes'], {
            'read_bytes': 4096, 'write_bytes': None, 'cancelled_write_bytes': None})
        self.assertEqual(delta['drm_engine_ns'], {'gpu/client': {'render': 80}})

    def test_reused_thread_and_decreasing_engine_have_no_delta(self):
        old = process_sample(5, 1, 34, 300)
        new = process_sample(5, 1, 36, 280, thread_start=2)
        delta = profile.deltas(new, old)
        self.assertIsNone(delta['threads'])
        self.assertEqual(delta['drm_engine_ns'], {'gpu/client': {'render': None}})

    def test_stops_on_new_pid_or_reused_pid(self):
        for pid, start in ((6, 1), (5, 2)):
            with self.subTest(pid=pid, start=start):
                old = process_sample(5, 1, 34, 300)
                new = process_sample(pid, start, 1, 0)
                records = []
                with (patch.object(profile, 'process', side_effect=[old, new]),
                      patch.object(profile.time, 'sleep'),
                      patch.object(profile.time, 'monotonic', side_effect=[0, 0, 0, 1])):
                    self.assertFalse(profile.capture(records.append, lambda: pid, None, 10, 1))
                self.assertEqual([record['type'] for record in records], ['metadata', 'sample', 'end'])
                self.assertEqual(records[-1]['reason'], 'shell_replaced')

    def test_duplicate_descriptors_keep_one_client_and_preserve_missing_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            proc = Path(directory)
            fdinfo = proc / 'fdinfo'
            fdinfo.mkdir()
            header = 'drm-driver: i915\ndrm-pdev: 0000:00:02.0\ndrm-client-id: 42\n'
            (fdinfo / '1').write_text(header + ('drm-engine-render: 200 ns\ndrm-engine-capacity-render: 2\n'
                                               'drm-resident-system: 5 KiB\ndrm-total-system: 8192\n'))
            (fdinfo / '2').write_text(header + 'drm-engine-render: 210 ns\n')
            (fdinfo / '3').write_text(header.replace('02.0', '03.0') + 'drm-engine-render: 10 cycles\n')
            (fdinfo / '4').write_text('pos: 0\n')

            self.assertEqual(profile.drm_clients(proc), {'unidentified_clients': False, 'clients': {
                'i915/0000:00:02.0/42': {'engine_ns': {'render': 210}, 'engine_capacity': {'render': 2},
                                        'memory_bytes': {'system': 8192},
                                        'resident_bytes': {'system': 5120}},
                'i915/0000:00:03.0/42': {'engine_ns': {'render': None}, 'engine_capacity': None,
                                        'memory_bytes': None,
                                        'resident_bytes': None},
            }})
        self.assertEqual(profile.drm_clients(proc), {'unidentified_clients': False, 'clients': None})


if __name__ == '__main__':
    unittest.main()
