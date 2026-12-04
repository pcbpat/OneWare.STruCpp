"""Exercise the extracted native server via the exact StructuredText launch contract.
No shell, browser adapter or synthetic opens of dependency files.
"""
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import time

NODE_ARGUMENTS = '--input-type=commonjs -e process.argv=[process.execPath,process.env.STRUCPP_SERVER,"--stdio"];require(process.argv[1])'


def smoke(server):
    with tempfile.TemporaryDirectory(prefix='Native Tools workspace ') as temp:
        root = Path(temp)
        # Exercise path containing spaces, including actual server installation path.
        types = root / 'ProjectFiles' / 'DataTypes'
        types.mkdir(parents=True)
        (types / 'eLED_STATE.st').write_text('TYPE\n    eLED_STATE : (LED_ON, LED_OFF);\nEND_TYPE\n')
        (root / 'Libraries').mkdir()
        main = root / 'ProjectFiles' / 'Main.st'
        source = 'PROGRAM Main\nVAR\n    ledState_s : eLED_STATE;\nEND_VAR\nledState_s := eLED_STATE.LED_ON;\nEND_PROGRAM\n'
        main.write_text(source)
        uri = main.as_uri()
        received = queue.Queue()
        with tempfile.TemporaryFile() as stderr:
            process = subprocess.Popen(['node', *NODE_ARGUMENTS.split(' ')],
                env={**os.environ, 'STRUCPP_SERVER': str(server.resolve())},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, cwd=root)

            def read_messages():
                try:
                    while True:
                        headers = {}
                        while True:
                            line = process.stdout.readline()
                            if not line:
                                raise EOFError('Language server stdout closed')
                            if line in (b'\r\n', b'\n'):
                                break
                            key, value = line.decode('ascii').split(':', 1)
                            headers[key.lower()] = value.strip()
                        count = int(headers['content-length'])
                        body = process.stdout.read(count)
                        if len(body) != count:
                            raise EOFError('Incomplete JSON-RPC frame')
                        received.put(json.loads(body))
                except Exception as error:
                    received.put(error)

            threading.Thread(target=read_messages, daemon=True).start()
            settings = {'libraryPaths': [str(root / 'Libraries')], 'autoDiscoverLibraries': True,
                        'outputDirectory': './Build', 'autoAnalyze': True, 'analyzeDelay': 400,
                        'formatOnSave': False}
            seen = set()

            def send(message):
                body = json.dumps({'jsonrpc': '2.0', **message}).encode('utf-8')
                process.stdin.write(f'Content-Length: {len(body)}\r\n\r\n'.encode() + body)
                process.stdin.flush()

            def wait_for(predicate, timeout=30):
                deadline = time.monotonic() + timeout
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError('Timed out waiting for expected LSP response')
                    msg = received.get(timeout=remaining)
                    if isinstance(msg, Exception):
                        raise msg
                    if 'method' in msg and 'id' in msg:
                        method = msg['method']
                        seen.add(method)
                        if method == 'workspace/configuration':
                            result = [settings if i.get('section') == 'strucpp' else None
                                      for i in msg['params']['items']]
                        elif method == 'client/registerCapability':
                            result = None
                        elif method == 'workspace/workspaceFolders':
                            result = [{'uri': root.as_uri(), 'name': root.name}]
                        else:
                            send({'id': msg['id'], 'error': {'code': -32601, 'message': 'Unsupported test-client method'}})
                            continue
                        send({'id': msg['id'], 'result': result})
                    if predicate(msg):
                        return msg

            def response(request_id):
                msg = wait_for(lambda m: m.get('id') == request_id and 'method' not in m)
                if 'error' in msg:
                    raise AssertionError(msg)
                return msg.get('result')

            def diagnostics():
                return wait_for(lambda m: m.get('method') == 'textDocument/publishDiagnostics'
                                and m.get('params', {}).get('uri') == uri)['params']['diagnostics']

            try:
                send({'id': 1, 'method': 'initialize', 'params': {
                    'processId': os.getpid(), 'rootUri': root.as_uri(),
                    'workspaceFolders': [{'uri': root.as_uri(), 'name': root.name}],
                    'capabilities': {'workspace': {'configuration': True, 'workspaceFolders': True,
                        'didChangeWatchedFiles': {'dynamicRegistration': False}}, 'textDocument': {}}}})
                capabilities = response(1)['capabilities']
                assert isinstance(capabilities.get('completionProvider'), dict) and capabilities.get('definitionProvider')
                send({'method': 'initialized', 'params': {}})
                wait_for(lambda m: m.get('method') == 'client/registerCapability')
                assert 'workspace/configuration' in seen
                send({'method': 'textDocument/didOpen', 'params': {'textDocument': {
                    'uri': uri, 'languageId': 'structured-text', 'version': 1, 'text': source}}})
                errors = [d for d in diagnostics() if d.get('severity', 1) == 1]
                assert not errors, f'Unopened enum did not resolve: {errors}'
                send({'id': 2, 'method': 'textDocument/definition', 'params': {
                    'textDocument': {'uri': uri}, 'position': {'line': 2, 'character': 21}}})
                result = response(2)
                # The key regression is diagnostic resolution; definition result is recorded separately.
                print('Definition response:', json.dumps(result))
                send({'id': 3, 'method': 'textDocument/completion', 'params': {
                    'textDocument': {'uri': uri}, 'position': {'line': 4, 'character': 25}}})
                response(3)
                send({'method': 'textDocument/didClose', 'params': {'textDocument': {'uri': uri}}})
                send({'id': 4, 'method': 'shutdown'})
                response(4)
                send({'method': 'exit'})
                assert process.wait(timeout=10) == 0
                print('PASS: native stdio, configuration, registration, unopened enum, definition/completion requests, shutdown')
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=10)
                stderr.seek(0)
                logs = stderr.read().decode(errors='replace')
                if logs:
                    print(logs, file=sys.stderr)
                process.stdin.close()
                process.stdout.close()


if __name__ == '__main__':
    smoke(Path(sys.argv[1]))
