# OneWare.STruCpp

Independent NativeTool distribution of [STruCpp](https://github.com/Autonomy-Logic/STruCpp) for OneWare Studio. This is a packaging repository, not a fork of the compiler or a OneWare plugin.

## Package

- Package ID: `STruCpp`
- Version: `0.8.1` (upstream release `v0.8.1`)
- Dependency: `NodeJS` >= 22.0.0, supplied by [OneWare.NodeJS](https://github.com/pcbpat/OneWare.NodeJS).
- Platform-independent JavaScript package; no bundled Node.js, native executables or executable npm shims. The RetroPLC launcher itself currently supports Linux/macOS, not Windows.

## Publish

1. Push these files to `pcbpat/OneWare.STruCpp` on `main`.
2. In GitHub Actions, run **Publish STruCpp NativeTool** manually from `main`. Enable Actions if needed.
3. Wait for the workflow to succeed and verify the release `0.8.1` contains `STruCpp_0.8.1_all.tar.gz`, `STruCpp_0.8.1_source.tar.gz` and `SHA256SUMS.txt`.
4. Review the upstream source archive against the published npm distribution and the GPL corresponding-source requirements before public distribution. The workflow retains upstream tagged source, submodules, build scripts and packaging scripts. It does not prove a reproducible build of the upstream npm artifact. Runtime dependency source and license notices are retained in node_modules; review any bundled third-party source requirements.

The manifest is not usable for downloading STruCpp until the first release succeeds. The workflow refuses to replace an existing release. Update the manifest, package.json, package-lock.json and source reference together for a new upstream version; review new dependencies and licenses.

## Install in OneWare Studio

In Settings → Package Manager → Sources, add the direct manifests (NodeJS first if not already registered):

- https://raw.githubusercontent.com/pcbpat/OneWare.NodeJS/main/nodejs.json
- https://raw.githubusercontent.com/pcbpat/OneWare.STruCpp/main/strucpp.json

Refresh the Extension Manager and install STruCpp. The NodeJS dependency must be discoverable by the package manager. No install hooks or automatic settings are needed. Do not select the GitHub-generated repository source ZIP as the NativeTool archive.

Expected Linux default layout:

```text
~/OneWareStudio/Packages/NativeTools/
├── NodeJS/
└── STruCpp/
    ├── package.json
    ├── package-lock.json
    ├── LICENSE
    ├── README.md
    └── node_modules/
        └── strucpp/
            ├── package.json
            ├── dist/
            │   ├── browser-server.js
            │   └── node/index.js
            ├── libs/
            └── src/runtime/
```

RetroPLC discovers this location automatically when no custom installation path is configured. Clear any previous custom STruCpp setting or Rider dependency override if applicable. This repository does not change the existing RetroPLC extension or its local provisioning tasks. OneWare source and binaries remain untouched.

## Local verification

With Node.js 22+ and npm installed for packaging, run `npm ci --omit=dev --ignore-scripts --no-bin-links` and `node node_modules/strucpp/dist/node/cli.js --version`. Consumers use the compiler API `strucpp/node` and the worker entry point `strucpp/dist/browser-server.js` through their own Node process. The RetroPLC LSP adapter remains part of RetroPLC, not this NativeTool.

## License and source

STruCpp is developed by Autonomy and distributed under GPL-3.0-only. This packaging repository uses GPL-3.0-only; upstream and dependency copyright and license notices remain intact. Each release provides the upstream tagged source and packaging files alongside the installable archive. Upstream: https://github.com/Autonomy-Logic/STruCpp/tree/v0.8.1 . No endorsement by OneWare or Autonomy is implied.
