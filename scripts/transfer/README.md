# Corvino Transfer (experimental)

A joystick-driven, local-only transfer manager for the custom ArkOS dual-SD lab. This is the actual v3 source, not a general-purpose release. It requires the existing Corvino DualSD environment, specific device/mount paths and the verified `play_joystick` input layout. Do not run it on arbitrary devices or with unbacked-up media.

- Supports transfer in either direction (TF2 → TF1 or TF1 → TF2). Reverse copy leaves TF1 read-only; reverse move temporarily mounts it writable only after destination verification. Reverse hardware tests remain pending.
- Presents supported ROM directories, sizes, free space and multi-selection.
- Copies or moves only after confirmation; refuses conflicting destination files, validates SHA-256 and keeps saves/configuration untouched. Source removal happens only after all copies and final rereads verify.
- Temporarily mounts TF1 writable and restores the original read-only mount. The initial device copy returned an I/O error; v2's fresh-mount fix successfully copied a 16 MiB N64 game on the test unit, with matching SHA-256 and the original intact. Broader hardware validation remains pending.
- Minetest static asset relocation is separately guarded; save/world data stays on TF2. Actual bind-mount/gameplay validation remains pending.
- SELECT exits when not transferring. Logs stay local; do not publish raw device logs.

## Safety notice

> **Experimental — use at your own risk.** Back up and verify both microSD cards and saves before running this tool. It can modify mount states and move files; do not interrupt an operation. Compatibility outside the tested hardware is not established. Provided as-is, without warranty; liability is disclaimed to the extent permitted by applicable law. See the [MIT License](../../LICENSE).

## Test suite

Run `python3 -m unittest -v test_transfer.py test_relocation.py test_mount_lifecycle.py test_bidirectional.py` in this directory. 33 tests passed on a synthetic lab, including simulated mount/probe failures and rollback. Joystick menu visibility, initial error, corrective copy, read-only restoration and launch from the destination were observed on hardware; simulations do not establish hardware compatibility. See [issue #6](https://github.com/ShadCorvino/r36s-performance-lab/issues/6).

No ROMs, game data, firmware binaries, or credentials are included. This source is MIT-licensed; the project is AI-assisted and maintained by Shadow.
