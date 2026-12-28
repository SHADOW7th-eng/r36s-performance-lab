# Incident register

Status as of 2026-12-28. Results are scoped to this device. This first revision summarizes prior experiments; original scripts and sanitized evidence will be reviewed before inclusion.

| ID | Symptom | Diagnosis / intervention | Result | State |
|---|---|---|---|---|
| R36-001 | Boot/display/control compatibility on clone | Compared factory image and device-tree/panel variants. Retained factory firmware rather than replacing it with an unverified image. | Working baseline retained. | Verified baseline |
| R36-002 | SD1 and SD2 games did not appear together | Corrected mount selection and generated distinct frontend library entries. | Both libraries visible after reboot. | Closed |
| R36-003 | TF2 writes failed; temporary fix needed | Mount as the regular ArkOS user (UID/GID 1002) instead of root. | In-game saves and OldBits validated after reboot. | Closed |
| R36-004 | Android/MTP renamed files to .trashed-* | Restored normal filenames for recoverable entries without deleting games; checked file sizes. | Library visible after mount fix; individual games may need validation. | Partial |
| R36-005 | Some transferred launcher scripts were empty after eject | Replace exact target, verify size and SHA-256 after physical reconnect; avoid trusting success dialogs alone. | Subsequent selected scripts verified; transport issue not resolved globally. | Mitigation |
| R36-006 | Low memory; N64 sluggish | Added persistent 384 MiB zram with lzo-rle. | Active after reboot; no claim of universal speed improvement. | Closed |
| R36-007 | Battlefront slows drastically / exits | Baseline OOM kill; frontend occupied substantial memory; manual independent systemd service stops frontend during game and restores it at exit. | 542-second stable manual-focus session, no OOM kill, normal exit. | Verified manual |
| R36-008 | Automatic focus inconsistent | Four launcher wrappers added; wait/return regression addressed with updated launch handling. | N64 and Battlefront open first attempt after update; player confirmed Battlefront continued successfully in the tested session. | Mitigated; broader verification pending |
| R36-009 | Black slow after certain gameplay section | Port marked early access upstream; capture launcher execution, memory pressure, clocks and temperature before choosing a fix. | Unresolved. | Open |
| R36-010 | Minetest extraction fails | Switched to available native decompression path. | Game extracted and opened. | Closed |
| R36-011 | Minetest input/cursor nonfunctional | Investigated SDL joystick mapping, storage and startup order. | Partial UI input success; gameplay did not stabilize. Removed at player's request. | Deferred |
| R36-012 | N64 audio and performance defects | Compare per-game emulator/core, PAL/NTSC, renderer, timing and audio under controlled conditions. | Majora's Mask boots and plays; prioritize Star Wars trilogy and verify Vulkan for pirry candidate. | Open |
| R36-013 | Themes froze the menu | Removed two problematic themes, preserved compatible alternatives. | Cyber2077 was selected by the player; minimal theme available for testing. | Mitigated |

| R36-014 | Isolated Pirry test did not create launchers | Corrected TF2 path; early log confirmed ARM64 RetroArch lacks Vulkan driver support. | Preflight aborted safely; current emulator unchanged. | Blocked by installed build |
| R36-015 | Dark Souls beta stalls/ends | Focus active; requested 20 FPS cap was read by launcher but game reported 25. | Kernel OOM killed game after 127 s. Removed at player's request; saves backed up. | Deferred |
| R36-016 | Outbreak local installation | Assembled disk file 4,330,833,920 B exceeds FAT32 maximum file size. Original distribution files copied for Hub test. | Recognition and compatibility remain unverified. | Open |
| R36-017 | Managing ROM storage required a PC | Built a bidirectional graphical manager with verified copies, trash and save operations. | Core file operations validated physically; one save copy verified; log export and save move need further hardware testing. | Hardware-tested candidate |

## Safety constraints

- Keep original TF1 and working dual-SD mount protected; do not reformat.
- Make restore copies for all changes; verify checksum and size after copying.
- Never replace a working core globally before a controlled per-game test.
- No ROMs or proprietary game files in the repository. No unreviewed third-party code.
- Preserve actual game saves. Do not compare save states across incompatible emulator cores without backups.
- Measurements from different workloads are not directly interchangeable.
