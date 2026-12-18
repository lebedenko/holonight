"""Disposable inputs for offline preview publication regressions."""

from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'tests/fixtures/preview-publication'
IMAGE = b'Synthetic source identity for the offline publication verifier\n'


def provider_build(path, write):
    path.mkdir()
    write(path / 'package.json', {'path': str(path.parent / 'package'), 'seal': 'fixture'})
    write(path / 'seal.json', {})
    for arm in ('control', 'early'):
        runtime = path / arm / 'runtime'
        relative = 'usr/libexec/holonight-images-helper'
        payload = runtime / relative
        payload.parent.mkdir(parents=True)
        payload.write_text('synthetic provider payload')
        helper = path / arm / 'build/holonight-images/holonight-images-helper'
        helper.parent.mkdir(parents=True)
        shutil.copyfile(payload, helper)
        write(runtime / 'manifest.json', {'files': []})
        archives = path / arm / 'prefix/lib'
        archives.mkdir(parents=True)
        for library in ('holonight_file_browser_preview', 'holonight_file_browser_core',
                        'holonight_thumbnails_isolated', 'holonight_images_isolated',
                        'holonight_images', 'holonight_thumbnails'):
            (archives / f'lib{library}.a').write_text(f'synthetic {library} archive')
    return path


def publication_package(path, harness=None):
    path.mkdir()
    (path / '3200x2400.png').write_bytes(IMAGE)
    for arm in ('control', 'early'):
        for repo, relative in (
            ('holonight-images', 'tests/format-fixtures.py'),
            ('holonight-images', 'tests/isolated_verification_test.cpp'),
            ('holonight-images', 'tests/isolated_generation_test.cpp'),
            ('holonight-images', 'tests/isolated_cleanup_test.cpp'),
            ('holonight-images', 'tests/isolated_session_test.cpp'),
            ('holonight-file-browser', 'tests/session_pool_test.cpp'),
            ('holonight-file-browser', 'tests/isolated_preview_test.cpp'),
        ):
            destination = path / arm / 'source' / repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            name = Path(relative).name
            fixture = SOURCES / 'membership' / (name + '.txt' if name.endswith('.cpp') else name)
            shutil.copyfile(fixture, destination)
        if harness is not None:
            destination = path / arm / 'harness-source/reuse.cpp'
            destination.parent.mkdir()
            destination.write_text(harness)
    return path
