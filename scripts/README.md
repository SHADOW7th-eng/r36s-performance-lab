# Scripts

The source files are recovered from the actual device test workflow, reviewed for privacy, and checked against backups before publication. These are device-specific prototypes, not a universal firmware installer.

## Native Options folder

[`install-native-menu.sh`](install-native-menu.sh) creates a Corvino folder in ArkOS Options, modeled on Advanced/Tools. The installed folder was confirmed visible after reboot on the test clone on 2026-12-27. Transfer integrity was verified after physical reconnection. It validates the Options system path and existing directories, creates independent launchers, and does not edit the boot configuration or stock menu entries.

**Not standalone:** it expects the already-installed custom DualSD/focus environment and related maintenance scripts on TF2. Do not run on an unverified model or firmware. Existing folders are not overwritten. The hardware diagnostic writes local logs; do not publish raw logs without review.

Remaining original scripts are pending recovery and validation: dual-SD mount, persistent zram, manual focus, automatic focus and rollback, logging/diagnostics, Minetest input adapter.

## Corvino Transfer (experimental)

[Source and reproducible tests](transfer/README.md) are now published under the [MIT license](../LICENSE). 25 tests passed in the simulated lab. Hardware validation is ongoing; no stable release is claimed.
