# Corvino Transfer (experimental)

A joystick-driven, local-only transfer manager for the custom ArkOS dual-SD lab. This is the actual v2 source, not a general-purpose release. It requires the existing Corvino DualSD environment, specific device/mount paths and the verified `play_joystick` input layout. Do not run it on arbitrary devices or with unbacked-up media.

- Presents supported ROM directories, sizes, free space and multi-selection.
- Copies or moves only after confirmation; refuses conflicting destination files, validates SHA-256 and keeps saves/configuration untouched. Source removal happens only after all copies and final rereads verify.
- Temporarily mounts TF1 writable and restores the original read-only mount. The initial device copy returned an I/O error; v2's fresh-mount fix is under hardware validation.
- Minetest static asset relocation is separately guarded; save/world data stays on TF2. Actual bind-mount/gameplay validation remains pending.
- SELECT exits when not transferring. Logs stay local; do not publish raw device logs.

## Test suite

Run `python3 -m unittest -v test_transfer.py test_relocation.py test_mount_lifecycle.py` in this directory. 25 tests passed on a synthetic lab, including simulated mount/probe failures and rollback. Joystick menu visibility and the initial error were observed on hardware; simulations do not establish hardware compatibility. See [issue #6](https://github.com/SHADOW7th-eng/r36s-performance-lab/issues/6).

No ROMs, game data, firmware binaries, or credentials are included. This source is MIT-licensed; the project is AI-assisted and maintained by Shadow.
