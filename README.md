# R36S Performance & Compatibility Lab

A practical embedded-Linux project for retro handheld storage management, repeatable diagnostics and reversible changes.

[Leia em português](docs/README.pt-BR.md) · [Test protocol](docs/test-protocol.md)

**Experimental source code, not a universal installer.** Back up both cards and your saves before any change. Hardware and firmware variants can behave differently. Software is provided as-is under the [MIT license](LICENSE).

## Corvino Manager v0.5 RC

[Manager source and usage](scripts/manager/README.md) · [Archive features](scripts/manager/ARCHIVES.md) · [Patch/rollback](scripts/manager/PATCH.md) · [Testing](scripts/manager/TESTING.md)

- Copy/move supported games and associated saves, trash and restore.
- Dedicated archive menu: browse folders or list archives across cards.
- Cached filename search, controller keyboard, platform/card/type filters.
- ZIP/TAR/TAR.GZ/TGZ extraction into a new folder or directly into a selected folder, without automatic overwrite. RAR/7z/multipart are detected but not extractable in this build.
- Persistent transaction markers, logs, verification, and conservative interruption protection.

The v0.5 RC passed **94 synthetic tests** plus an independent stress matrix. Physical validation of this candidate remains pending. Do not treat fixture timings as handheld benchmarks.

![Simulated v0.5 RC home](docs/images/manager-v05-home.png)

[Simulated interface previews](docs/interface-preview.md)

## Design principles

Preserve existing files, avoid implicit system changes, verify sources and targets, report failures clearly and keep rollback options. This source release does not install firmware, configure DualSD or activate Focus mode. Do not use real-device mode without confirming the exact environment and backups.

No ROMs, game assets, BIOS, personal logs or third-party game binaries are distributed. Copyright (c) 2026 Shadow (ShadCorvino).
