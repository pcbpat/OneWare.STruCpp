"""Verify the archive after extraction, including the shell-free LSP launch."""
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
from smoke_lsp import smoke
from package_native import CONFIG, VERSION, UPSTREAM, ROOT


def main():
    dist = ROOT / 'dist'
    for line in (dist / 'SHA256SUMS.txt').read_text().splitlines():
        checksum, name = line.split(maxsplit=1)
        assert hashlib.sha256((dist / name).read_bytes()).hexdigest() == checksum, name
    with tempfile.TemporaryDirectory(prefix='Native Tools install ') as temp:
        home = Path(temp) / 'STruCpp'
        home.mkdir()
        with tarfile.open(dist / f'STruCpp_{VERSION}_all.tar.gz', 'r:gz') as archive:
            archive.extractall(home, filter='data')
        assert json.loads((home / 'release.json').read_text()) == CONFIG
        assert json.loads((home / 'LanguageServer/package.json').read_text())['type'] == 'commonjs'
        subprocess.run(['node', '--input-type=module', '-e', '''
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {compile, discoverSTFiles, discoverStlibs} from 'strucpp/node';
const require = createRequire(import.meta.url);
assert.equal(require('strucpp/package.json').version, require('./package.json').version);
for (const fn of [compile, discoverSTFiles, discoverStlibs]) assert.equal(typeof fn, 'function');
console.log('Compiler API OK:', require.resolve('strucpp/node'));
console.log('Legacy browser bundle:', require.resolve('strucpp/dist/browser-server.js'));
'''], cwd=home, check=True, timeout=30)
        version = subprocess.check_output(['node', str(home / 'node_modules/strucpp/dist/node/cli.js'), '--version'], text=True, timeout=30)
        assert UPSTREAM in version, version
        smoke(home / 'LanguageServer/out/server.js')


if __name__ == '__main__':
    main()
