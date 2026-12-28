# R36S Performance & Compatibility Lab

> A practical embedded-Linux troubleshooting project for an R36S V20 clone running its factory ArkOS-based firmware.
>
> [Leia em português](docs/README.pt-BR.md) · [Incident register](docs/incidents.md) · [Test protocol](docs/test-protocol.md) · [Measurements](benchmarks/measurements.csv) · [December 28 engineering checkpoint](docs/checkpoint-2026-12-28.md)

**Status:** active laboratory, not a ready-to-install firmware. No game files or vendor firmware are distributed here.

## Safety notice

> **EXPERIMENTAL SOFTWARE — USE AT YOUR OWN RISK.** These tools can change storage mounts and files. Make and verify complete backups of both cards and saves before use. Device and firmware variants may behave differently. Do not interrupt a transfer. The software is provided as-is, without warranty; the authors and contributors disclaim liability to the extent permitted by applicable law. See the [MIT License](LICENSE).

## Corvino Manager (source release)

See [Corvino Manager v0.4 release candidate](scripts/manager/README.md) for the graphical manager and 53 passing synthetic tests. ZIP/TAR extraction is new; RAR/7z/multipart are listed but not extractable. Physical validation of the new feature is pending. See [archive documentation](scripts/manager/ARCHIVES.md) and [patch/rollback](scripts/manager/PATCH.md). This source release is for review and experimentation, **not a universal installer**. The earlier terminal transfer implementation remains available in `scripts/transfer/`.

### Interface preview

![Corvino Manager menu demonstration](docs/images/manager-menu.png)

[View transfer and deletion previews](docs/interface-preview.md) · [DualSD and Focus integration status](docs/dualsd-focus.md)

These are original simulated interface previews from the earlier v0.1 GUI design (December 27), not photographs of the physical console or screenshots of the current release. The final interface and controls have since evolved.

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
| Corvino Manager | Hardware-tested candidate | Bidirectional transfer, copy/move, trash/restore/permanent deletion, save copy and theme/language controls tested; save move and independent log export pending. |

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

## Project scope and attribution

This is an AI-assisted engineering case study documented from real device testing. Third-party projects retain their own licenses and credits. Only project-authored scripts and sanitized measurements will be added after reviewing the original files and verifying what they do. No ROMs, BIOS images, proprietary game assets, credentials, personal file paths, or raw private logs belong in this repository.

References: [ArkOS emulator documentation](https://github.com/christianhaitian/arkos/wiki/ArkOS-Emulators-and-Ports-information), [PortMaster](https://portmaster.games/), [Mupen64Plus-pirry research candidate](https://github.com/pirrypirrypirry/Mupen64Plus-pirry-release), [Linux zram documentation](https://docs.kernel.org/admin-guide/blockdev/zram.html).

