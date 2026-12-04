"""Validate release metadata and extract only the upstream Node LSP and resources."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'release.json').read_text())
UPSTREAM = CONFIG['upstreamVersion']
VERSION = CONFIG['packageVersion']
BASE = f'https://github.com/Autonomy-Logic/STruCpp/releases/download/v{UPSTREAM}'


def validate():
    pkg = json.loads((ROOT / 'package.json').read_text())
    lock = json.loads((ROOT / 'package-lock.json').read_text())
    manifest = json.loads((ROOT / 'oneware-extension.json').read_text())
    assert manifest['id'] == 'STruCpp'
    assert pkg['version'] == lock['version'] == lock['packages']['']['version'] == UPSTREAM
    expected = f'{BASE}/strucpp-{UPSTREAM}.tgz'
    assert pkg['dependencies']['strucpp'] == lock['packages']['']['dependencies']['strucpp'] == expected
    assert lock['packages']['node_modules/strucpp']['resolved'] == expected
    assert lock['packages']['node_modules/strucpp']['version'] == UPSTREAM
    assert manifest['versions'][0]['version'] == VERSION
    target = manifest['versions'][0]['targets'][0]
    assert target['target'] == 'all' and target['isArchive'] is True
    assert target['url'] == f'https://github.com/pcbpat/OneWare.STruCpp/releases/download/{VERSION}/STruCpp_{VERSION}_all.tar.gz'
    assert {'id': 'NodeJS', 'minVersion': '22.0.0'} in manifest['versions'][0]['dependencies']
    print(f'Package {VERSION}; upstream {UPSTREAM}; locked compiler API unchanged')


def verify_digest(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f'SHA-256 mismatch: {path.name}: {actual}')


def extract_vsix(vsix, destination, expected_digest=CONFIG['vsixSha256']):
    verify_digest(vsix, expected_digest)
    if destination.exists():
        raise FileExistsError(f'Use a fresh destination: {destination}')
    with zipfile.ZipFile(vsix) as archive:
        original = json.loads(archive.read('extension/package.json'))
        if original['version'] != UPSTREAM or original.get('license') != 'GPL-3.0-only':
            raise ValueError('Unexpected VSIX version or license')
        selected = []
        for entry in archive.infolist():
            parts = PurePosixPath(entry.filename).parts
            if not parts or parts[0] != 'extension' or len(parts) < 2:
                continue
            relative = PurePosixPath(*parts[1:])
            # Keep the byte-identical Node bundle and its relative resource paths.
            keep = (str(relative) == 'out/server.js' or relative.parts[0] in ('bundled-libs', 'runtime')
                    or (len(relative.parts) == 1 and relative.name.lower().startswith(('license', 'copying', 'notice', 'thirdparty', 'third-party'))))
            if not keep or entry.is_dir():
                continue
            if ('..' in relative.parts or '\\' in str(relative) or ':' in str(relative)
                    or stat.S_ISLNK(entry.external_attr >> 16)):
                raise ValueError(f'Unsafe archive entry: {entry.filename}')
            selected.append((entry, relative))
        names = [str(relative) for _, relative in selected]
        if len(set(name.casefold() for name in names)) != len(names):
            raise ValueError('Duplicate or case-conflicting archive entries')
        if 'out/server.js' not in names or not any(n.startswith('bundled-libs/') and n.endswith('.stlib') for n in names):
            raise ValueError('Missing native server or bundled libraries')
        for resource in ('include', 'repl', 'test'):
            if not any(n.startswith(f'runtime/{resource}/') for n in names):
                raise ValueError(f'Missing runtime/{resource} in upstream VSIX')
        destination.mkdir(parents=True)
        for entry, relative in selected:
            path = destination.joinpath(*relative.parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source, path.open('xb') as output:
                shutil.copyfileobj(source, output)
        (destination / 'upstream-vsix-package.json').write_bytes(archive.read('extension/package.json'))
        # Explicit CommonJS boundary; no patching of server.js or VS Code runtime.
        (destination / 'package.json').write_text(json.dumps({
            'name': 'oneware-strucpp-language-server', 'version': UPSTREAM,
            'private': True, 'type': 'commonjs', 'license': original['license']
        }, indent=2) + '\n')
        assert (destination / 'out/server.js').read_bytes() == archive.read('extension/out/server.js')
    print(f'Extracted {len(selected)} native-server/resource/notice files from {vsix.name}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--vsix', type=Path)
    parser.add_argument('--npm', type=Path)
    parser.add_argument('--destination', type=Path)
    args = parser.parse_args()
    validate()
    if args.npm:
        verify_digest(args.npm, CONFIG['npmSha256'])
    if args.vsix:
        if not args.destination:
            parser.error('--vsix requires --destination')
        extract_vsix(args.vsix, args.destination)
