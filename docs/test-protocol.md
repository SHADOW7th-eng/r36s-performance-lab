# Reproducible test protocol

## Test record
Record exact device/firmware, game and region, core or port version, resolution/renderer, CPU/GPU governor, test duration, battery/power state, mode focus enabled/disabled, and any change since last run. Retain a sanitized log.

## Procedure
1. Restart the console normally. Check both cards and an in-game save on a known working title.
2. Record free space, Linux MemAvailable, swap use, OOM counters and frontend memory.
3. Run the same scene or save point under the baseline and modified launcher, changing one variable only.
4. Measure frame timing or emulator speed, audio continuity, temperature and memory pressure during gameplay. Count game frames/s separately from displayed refreshes (N64 games often have lower native frame rates).
5. Test at least the problematic section and a normal game exit. Check for OOM kills, clean return to frontend, and save persistence after a normal restart.
6. Record result as PASS, PARTIAL, FAIL or UNTESTED. A launch alone is not a PASS. Document rollback, then repeat to verify reproducibility.

## Current evidence
The single manual-focus Battlefront run is a promising result, not a general benchmark across all games. An earlier automated run was not stable; after the launch regression fix, N64 and Battlefront launched on first attempt in physical tests. Keep all outcomes visible.

The [manager fixture suite](../scripts/manager/TESTING.md) has 35 passing synthetic tests. These do not access physical cards and do not establish general device compatibility. Real device tests must remain separate from simulated tests, and validate save loading as well as copy verification.

## Publishing checklist
- Review scripts and logs; remove credentials, serial numbers, full local paths, unique storage identifiers, IP addresses and unrelated app data.
- Include only original code or licensed third-party source with required attributions.
- Omit game dumps, BIOS, firmware images, patches containing proprietary assets and personal saves.
- Record source hashes or commit references where appropriate without exposing private files.
- Validate scripts syntactically and test through actual EmulationStation launch before labeling a release stable.
