# R36S Performance & Compatibility Lab

A practical embedded-Linux project for retro handheld storage management, repeatable diagnostics and reversible changes.

**This is Brazil! 🇧🇷💪**

[Leia em português](docs/README.pt-BR.md) · [Incident register](docs/incidents.md) · [Test protocol](docs/test-protocol.md) · [Measurements](benchmarks/measurements.csv) · [December 28 checkpoint](docs/checkpoint-2026-12-28.md) · [DualSD and Focus status](docs/dualsd-focus.md)

**Experimental source code, not a universal installer.** Back up both cards and your saves before any change. Hardware and firmware variants can behave differently. Software is provided as-is under the [MIT license](LICENSE).

## 🐦‍⬛ Coming soon: Corvino Advanced Hub

A new offline game-library frontend for the R36S is in active development. The experimental prototype has been tested on the maintainer's own device, with GTA San Andreas reaching gameplay. The next development build targets:

- A unified TF1/TF2 library with cover carousel, console categories, search and controller-friendly filters.
- Local artwork and synopsis discovery, archive detection and integration with Corvino Manager.
- Safer game launching using validated firmware emulator configurations, and return to the selected game when it exits.
- Reversible performance tuning, disposable caches, diagnostics and an original Corvino opening animation.

**Status:** private hardware testing; no public package or release date yet. Compatibility and performance are not guaranteed for all games or firmware variants. No game assets, ROMs, BIOS or proprietary game binaries will be distributed.

**Em breve:** Corvino Advanced Hub, uma biblioteca offline unificada com carrossel de capas, categorias por console, busca, integração com o Manager e diagnósticos de desempenho. Ainda em testes no hardware; lançamento público somente depois da validação. Sugestões da comunidade são bem-vindas!

## ⬇️ Download Corvino Manager v0.6 RC

[**Download updater (.sh)**](https://github.com/ShadCorvino/r36s-performance-lab/releases/download/v0.6-rc/CORVINO_Manager_Atualizar_v06.sh) · [Release notes](https://github.com/ShadCorvino/r36s-performance-lab/releases/tag/v0.6-rc) · [Source code ZIP](https://github.com/ShadCorvino/r36s-performance-lab/archive/refs/tags/v0.6-rc.zip) · [**Installation guide / Guia de instalação**](docs/DOWNLOADS.md)

**Update only for an exact compatible v0.5 RC installation; not a fresh-install package.** The GitHub release verifies the updater SHA-256. See the guide for each tool's purpose, prerequisites and safety limits.

## Corvino Manager v0.6 RC

[Manager source and usage](scripts/manager/README.md) · [Archive features](scripts/manager/ARCHIVES.md) · [Patch/rollback](scripts/manager/PATCH.md) · [Testing](scripts/manager/TESTING.md) · [Languages](scripts/manager/IDIOMAS.md)

- Copy/move supported games and associated saves, trash and restore.
- Color-accented home menu, compact save/settings/search actions, consistent A / ← → filters and Y platform discovery.
- Seven persistent UI languages: Portuguese, English, Spanish, Italian, Russian, French and Vietnamese; Cyrillic keyboard and accent-insensitive filename search.
- Dedicated archive menu: browse folders or list archives across cards.
- Cached filename search, controller keyboard, platform/card/type filters.
- ZIP/TAR/TAR.GZ/TGZ extraction into a new folder or directly into a selected folder, without automatic overwrite. RAR/7z/multipart are detected but not extractable in this build.
- Persistent transaction markers, logs, verification, and conservative interruption protection.

The v0.6 RC passed **101/101 synthetic tests** plus an independent stress matrix. On 2026-12-29 the maintainer opened and tested this candidate on his own R36S V20 clone and reported no errors observed so far. Approved for public distribution as v0.6 RC, not universal compatibility or a stable guarantee. Independent hardware coverage and individual operation logs remain pending. Do not treat fixture timings as handheld benchmarks.

![Simulated v0.6 RC home](docs/images/manager-v06-en-home.png)

[Simulated interface previews](docs/interface-preview.md)

## Project history and engineering results

## Objective

Investigate storage, permissions, memory pressure, launch failures and controller problems on resource-constrained handheld hardware. Preserve the original boot configuration and game saves while improving repeatable performance.

## Hardware and software observed

| Component | Observed configuration |
|---|---|
| Device | R36S V20 clone |
| OS | Factory ArkOS-based Linux 5.10 |
| Usable system memory | 959,336 KiB (~937 MiB), from Linux memory metrics |
| TF1 | Factory 64 GB microSD, operating system and ROM storage |
| TF2 | 32 GB microSD with separate ROM storage |
| Frontend | EmulationStation managed by systemd |
| Swap | zram, 384 MiB configured logical capacity, lzo-rle |

Device-specific limits and firmware variations matter. A result on this unit is not a guarantee for another R36S.

## Engineering results

| Workstream | Status | Evidence |
|---|---|---|
| Dual-SD library and write permissions | Verified | Both libraries mounted after reboot; save and OldBits access confirmed without a manual repair. |
| Persistent zram | Verified | /dev/zram0 active after restart; 393,212 KiB SwapTotal. |
| Manual game focus | Verified on one Battlefront session | Stopping EmulationStation freed about 174 MiB MemAvailable; stable 542-second session; no OOM kills; player exited normally and menu returned. |
| Automatic focus | First-launch regression addressed | N64 and Battlefront launched on first attempt after the update; Battlefront test continued successfully. Broader stability remains unverified. |
| Black | Open | Severe slowdowns after a specific section; port is also still marked early access upstream. |
| Minetest/Luanti | Deferred | Extraction and UI input partially resolved; gameplay failed and the port was removed at the player's request. |
| Nintendo 64 | Open | Majora's Mask plays; audio tuning pending. Isolated Pirry preflight blocked by stock RetroArch lacking Vulkan support. |
| Corvino Manager | Hardware-tested candidate (v0.6 RC) | Bidirectional transfer, copy/move, trash/restore/permanent deletion, save copy and theme/language controls tested; save move and independent log export pending. |

## Design

```mermaid
flowchart TD
    A[EmulationStation] --> B[Launcher]
    B --> C{Focus eligible?}
    C -->|No| D[Original launcher]
    C -->|Yes| E[Independent systemd service]
    E --> F[Stop frontend]
    F --> G[Run original game as normal user]
    G --> H[Cleanup on exit]
    H --> I[Restart frontend]
```

The focus design is intended to free memory without changing the game binary, forcing an overclock, restarting Linux or disabling essential services. The launch regression was addressed and tested on selected titles; neither the manual nor automatic results should be generalized.

## Reproducibility and next steps

1. Preserve the working dual-card mount and save permissions; keep rollback copies.
2. Record a baseline, identify the exact launcher/core, and change one variable at a time.
3. Compare available memory, swap use, OOM events, frame pacing, audio and clean exit.
4. Validate save migration, independent log export and per-game audio latency.
5. Evaluate a separate Vulkan-enabled RetroArch only if its compatibility is established; keep the existing working configuration.
6. Document the tested Corvino Manager candidate, pending cases and reproducible benchmarks.

See the [incident register](docs/incidents.md) for open issues and the [benchmark protocol](docs/test-protocol.md) for what counts as success.

## System tools research candidates

[**Focus, DualSD and zram source and guides**](https://github.com/ShadCorvino/r36s-performance-lab/tree/system-tools-candidates/scripts/system-candidates) · [Source snapshot ZIP](https://github.com/ShadCorvino/r36s-performance-lab/archive/8749a158d8f8334f357d1ab8223b6f3436bcb111.zip)

New independently reconstructed candidates, 56/56 synthetic tests. Read-only CLI; no automatic Focus, mount repair or persistent zram activation. Real device validation and recovery of the exact previous installers are still pending. They are kept on a separate research branch and do not change the Manager release.

## Design principles

Preserve existing files, avoid implicit system changes, verify sources and targets, report failures clearly and keep rollback options. This source release does not install firmware, configure DualSD or activate Focus mode. Do not use real-device mode without confirming the exact environment and backups.

No ROMs, game assets, BIOS, personal logs or third-party game binaries are distributed. Copyright (c) 2026 Shadow (ShadCorvino).

## Support the project

Corvino Manager is open source under MIT. If it helps you, optional donations are welcome via [GitHub Sponsors](https://github.com/sponsors/ShadCorvino). Donations are not required to use the code and do not guarantee support or future features.

This is an AI-assisted engineering case study, documented from real device testing. Third-party projects retain their own licenses. Earlier terminal transfer tools remain in `scripts/transfer/`; consult the incident register before using them.

## Community feedback

[Report a bug or suggest an improvement](https://github.com/ShadCorvino/r36s-performance-lab/issues). Include board/model, firmware, version, reproducible steps and sanitized logs. Development welcomes community feedback and translations, without guaranteeing compatibility, individual support or deadlines.
