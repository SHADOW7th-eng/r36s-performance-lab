# R36S Performance & Compatibility Lab

> A practical embedded-Linux troubleshooting project for an R36S V20 clone running its factory ArkOS-based firmware.
>
> [Leia em português](docs/README.pt-BR.md) · [Incident register](docs/incidents.md) · [Test protocol](docs/test-protocol.md) · [Measurements](benchmarks/measurements.csv)

**Status:** active laboratory, not a ready-to-install firmware. No game files or vendor firmware are distributed here.

## Safety notice

> **EXPERIMENTAL SOFTWARE — USE AT YOUR OWN RISK.** These tools can change storage mounts and files. Make and verify complete backups of both cards and saves before use. Device and firmware variants may behave differently. Do not interrupt a transfer. The software is provided as-is, without warranty; the authors and contributors disclaim liability to the extent permitted by applicable law. See the [MIT License](LICENSE).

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
| Automatic focus | Regression under investigation | First launch of some N64 games can return to menu; later Battlefront self-closes. Not certified. |
| Black | Open | Severe slowdowns after a specific section; port is also still marked early access upstream. |
| Minetest/Luanti | Open | Initial extraction failure resolved; input mapping remains unverified. |
| Nintendo 64 | Open | Per-game performance and audio problems on both cards; Majora's Mask launches and is a useful baseline. |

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

The focus design is intended to free memory without changing the game binary, forcing an overclock, restarting Linux or disabling essential services. The automatic variant is still under test; the manual result should not be generalized.

## Reproducibility and next steps

1. Preserve the working dual-card mount and save permissions; keep rollback copies.
2. Record a baseline, identify the exact launcher/core, and change one variable at a time.
3. Compare available memory, swap use, OOM events, frame pacing, audio and clean exit.
4. Test the automatic focus path against the previously confirmed manual baseline.
5. Evaluate the new Mupen64Plus-pirry 1.5.1 core only after checking Vulkan and avoiding replacement of existing working configurations.
6. Validate Minetest input devices and controller events independently of game rendering.

See the [incident register](docs/incidents.md) for open issues and the [benchmark protocol](docs/test-protocol.md) for what counts as success.

## Project scope and attribution

This is an AI-assisted engineering case study documented from real device testing. Third-party projects retain their own licenses and credits. Only project-authored scripts and sanitized measurements will be added after reviewing the original files and verifying what they do. No ROMs, BIOS images, proprietary game assets, credentials, personal file paths, or raw private logs belong in this repository.

References: [ArkOS emulator documentation](https://github.com/christianhaitian/arkos/wiki/ArkOS-Emulators-and-Ports-information), [PortMaster](https://portmaster.games/), [Mupen64Plus-pirry research candidate](https://github.com/pirrypirrypirry/Mupen64Plus-pirry-release), [Linux zram documentation](https://docs.kernel.org/admin-guide/blockdev/zram.html).

