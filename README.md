# OneWare.STruCpp

Independent NativeTool distribution of [STruCpp](https://github.com/Autonomy-Logic/STruCpp) for OneWare Studio. Packaging only, not a fork or a OneWare plugin.

## Versions and consumers

- NativeTool ID: `STruCpp`; packaging revision **0.8.1.1**.
- Upstream compiler and language server: **v0.8.1**. The npm package and lockfile retain upstream version 0.8.1; `release.json` distinguishes the packaging revision from the upstream version and pins both asset hashes and the exact source commit.
- NodeJS NativeTool >= 22.0.0, supplied by [OneWare.NodeJS](https://github.com/pcbpat/OneWare.NodeJS).
- `OneWare.StructuredText` requires NativeTool >= 0.8.1.1. Its existing locator and shell-free launch contract are unchanged.
- `RetroPLC_BuildEnvironment` continues to import `strucpp/node` from the existing npm layout. The legacy browser bundle is retained so old RetroPLC installations continue to work until migrated. The previous 0.8.1 package remains listed in the manifest.

The 1.0.47 OneWare SDK's `SemanticVersion` supports four numeric components and considers 0.8.1.1 newer than 0.8.1. No upstream change is necessary.

## Build and publish

The GitHub Actions workflow downloads the two official release assets:

- `strucpp-0.8.1.tgz` (locked npm compiler distribution)
- `strucpp-vscode-0.8.1.vsix` (native Node.js language server)

Both SHA-256 digests are pinned in `release.json` and checked before extraction. `npm ci` uses the existing lockfile integrity checks. The workflow retains `extension/out/server.js` byte-for-byte, `bundled-libs/`, `runtime/` and applicable notices, creates an explicit CommonJS package boundary, and omits the VS Code client and duplicate browser bundle. No source compilation, VS Code installation, platform-specific launcher or Git submodule is required. The source archive is downloaded at the exact pinned commit.

1. Copy the updated repository files into your existing `pcbpat/OneWare.STruCpp` checkout and commit/push them. Do not overwrite `.git`.
2. In GitHub Actions run **Publish STruCpp NativeTool**, leaving `publish_release` unchecked for the first validation run.
3. The workflow packages and uploads the release archives as Actions artifacts and tests the actual extracted package on Linux, Windows and macOS with Node.js 22. It checks compiler API imports, CLI version, exact shell-free LSP invocation, configuration and registration requests, unopened enum discovery, definition/completion requests and shutdown. Tests use a path containing spaces. A mock LSP client is not a live OneWare test.
4. Review the source and notices as described below. Once satisfied, rerun with `publish_release` checked. The publish job requires the cross-platform verification jobs to pass and refuses to replace an existing release.
5. Confirm release `0.8.1.1` contains `STruCpp_0.8.1.1_all.tar.gz`, `STruCpp_0.8.1.1_source.tar.gz` and `SHA256SUMS.txt`. Do not distribute the manifest to users until the new release is available.

## Install in OneWare Studio

Add the direct manifests in Settings → Package Manager → Sources:

- https://raw.githubusercontent.com/pcbpat/OneWare.NodeJS/main/nodejs.json
- https://raw.githubusercontent.com/pcbpat/OneWare.STruCpp/main/strucpp.json

Refresh Extension Manager and install/update STruCpp to 0.8.1.1. Expected installed layout:

```text
Packages/NativeTools/
├── NodeJS/
└── STruCpp/
    ├── package.json
    ├── package-lock.json
    ├── release.json
    ├── LICENSE
    ├── README.md
    ├── ThirdPartyNotices/
    ├── node_modules/strucpp/
    │   ├── package.json
    │   ├── dist/browser-server.js
    │   ├── dist/node/index.js
    │   ├── libs/
    │   └── src/runtime/
    └── LanguageServer/
        ├── package.json             # CommonJS
        ├── upstream-vsix-package.json
        ├── out/server.js
        ├── bundled-libs/
        ├── runtime/
        └── upstream license files
```

No install hooks or automatic settings are needed. Clear any old custom STruCpp path in StructuredText settings, or select the absolute root of the new package. Do not load the old RetroPLC language module and OneWare.StructuredText simultaneously.

For direct local debugging, run `node <absolute-server-path> --stdio` (quote paths in your own shell). The plugin uses its own shell-free launch through `STRUCPP_SERVER` and a fixed Node expression to avoid OneWare argument splitting. It needs no script from this repository at runtime.

## Local checks

Python 3.12+ and Node.js 22+ for packaging and tests:

```text
python scripts/package_native.py
python -m unittest discover -s tests -v
```

After downloading the official assets and generating archives following the workflow, run `python scripts/verify_archive.py`. The tests under `tests/` use synthetic VSIX fixtures; the verify job runs the actual upstream server. The source of OneWare and the StructuredText plugin are not changed by this repository.

## License and corresponding-source review

STruCpp and this packaging repository are GPL-3.0-only; the upstream runtime exception, third-party notices and original server bytes are retained. The source artifact includes the exact upstream tagged commit archive (v0.8.1 has no Git submodules), upstream build scripts and lockfiles, packaging scripts and dependency distributions with integrity hashes. The dependency collector covers the compiler runtime and native LSP dependency closure, including different locked versions when present. Copies of dependency notices are included in the installed archive. No claim is made that every npm tarball is preferred-form source, or that the published VSIX is reproducible from these inputs. Before public distribution, review all bundled components (including any additional dependencies found in the actual bundle), obtain any missing preferred-form source and build scripts, verify notices and corresponding source completeness, and include missing material in the source artifact. The manual publish input is an explicit review gate, not an automatic legal compliance certification.

Source: https://github.com/Autonomy-Logic/STruCpp/tree/v0.8.1. No endorsement by OneWare or Autonomy is implied.
