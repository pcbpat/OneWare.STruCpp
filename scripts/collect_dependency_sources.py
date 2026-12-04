"""Collect locked npm dependency distributions and notices for source review.
Registry tarballs are not necessarily preferred-form source: review before release.
"""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def closure(lock_path, roots):
    packages = json.loads(lock_path.read_text())['packages']
    pending = [('', name) for name in roots]
    seen = set()
    while pending:
        parent, name = pending.pop()
        prefix = parent
        while True:
            candidate = f'{prefix}/node_modules/{name}' if prefix else f'node_modules/{name}'
            if candidate in packages:
                break
            if not prefix:
                raise ValueError(f'{name} not found in {lock_path} (from {parent})')
            prefix = prefix.rsplit('/node_modules/', 1)[0] if '/node_modules/' in prefix else ''
        if candidate in seen:
            continue
        seen.add(candidate)
        entry = packages[candidate]
        if entry.get('link'):
            raise ValueError(f'Unexpected linked dependency {candidate}')
        yield name, entry
        pending.extend((candidate, dep) for dep in entry.get('dependencies', {}))


def collect(upstream, source, notices):
    source.mkdir(parents=True, exist_ok=True)
    notices.mkdir(parents=True, exist_ok=True)
    groups = [
        ('compiler-distribution', ROOT / 'package-lock.json', ['chevrotain']),
        ('upstream-compiler-build', upstream / 'package-lock.json', ['chevrotain']),
        ('upstream-native-lsp', upstream / 'vscode-extension/package-lock.json',
         ['vscode-languageserver', 'vscode-languageserver-textdocument', 'vscode-uri'])
    ]
    index = []
    for group, lock, roots in groups:
        for name, entry in closure(lock, roots):
            url = entry['resolved']
            if not url.startswith('https://registry.npmjs.org/'):
                raise ValueError(f'Unexpected registry URL: {url}')
            algorithm, encoded = entry['integrity'].split('-', 1)
            if algorithm not in ('sha512', 'sha384', 'sha256', 'sha1'):
                raise ValueError(f'Unsupported integrity format: {algorithm}')
            # Include integrity prefix to distinguish differently resolved packages.
            filename = name.replace('/', '__').replace('@', '') + '-' + entry['version'] + '-' + hashlib.sha256(url.encode()).hexdigest()[:10]
            target = source / (filename + '.tgz')
            if not target.exists():
                with urllib.request.urlopen(url, timeout=60) as response:
                    target.write_bytes(response.read())
            if hashlib.new(algorithm, target.read_bytes()).digest() != base64.b64decode(encoded):
                raise ValueError(f'Integrity mismatch for {name}')
            dest = notices / filename
            dest.mkdir(exist_ok=True)
            with tarfile.open(target, 'r:gz') as archive:
                for member in archive.getmembers():
                    parts = PurePosixPath(member.name).parts
                    if len(parts) != 2 or parts[0] != 'package' or not member.isfile():
                        continue
                    leaf = parts[1]
                    if leaf == 'package.json' or leaf.lower().startswith(('license', 'licence', 'copying', 'notice', 'thirdparty', 'third-party')):
                        if '\\' in leaf or ':' in leaf or leaf in ('.', '..'):
                            raise ValueError(f'Unsafe notice path: {member.name}')
                        (dest / leaf).write_bytes(archive.extractfile(member).read())
            index.append({'group': group, 'name': name, 'version': entry['version'],
                          'archive': target.name, 'resolved': url, 'integrity': entry['integrity']})
    data = json.dumps(index, indent=2) + '\n'
    (source / 'index.json').write_text(data)
    (notices / 'index.json').write_text(data)
    print(f'Collected {len(index)} locked dependency references and notices')


if __name__ == '__main__':
    collect(*(Path(p) for p in sys.argv[1:]))
