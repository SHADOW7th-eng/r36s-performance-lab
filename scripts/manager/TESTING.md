# Validation / validação

The 53-test selection (35 regression + 18 archive tests) is reproducible with `python3 run_fixture_tests.py`. It creates only synthetic temporary directories and mock game-byte patterns, not ROMs. Real mount/writer calls are rejected by fixtures. The tests do not install, launch or change a physical console.

## Test coverage
- UI/integration (9): immediate startup without scanning, language/theme persistence, name/size/mtime order preserving selection, X continuing without bypassing START, system diagnostic refresh without writes, inert log viewing and explicitly confirmed export, all four save transfer combinations, screen/result behavior after trash, save-view PT/EN.
- Save engine (13): exclusive association, copy/move combined and save-only, matching ROM checks, conflict and sharing protection, cancellation/token checks and source preservation.
- System tools (13): fixed-path diagnostic reads, focus status evidence, whitelist/text sanitation, safe exports/imports backend, cancellation/changed-file checks. Import UI is not exposed.
- Additional test methods and restore fallback tests are included for deeper Linux/SDL/engine review; not counted in the 35 figure.

Windows runner supplies a no-op `os.sync` only when unavailable, for synthetic filesystem fixtures. Linux uses native `os.sync`. The physical UI/runtime, controllers, Linux mount checks and actual storage synchronization are not proven by the synthetic Windows run. The Linux-only SDL renderer may be tested separately with the dummy driver. Never run the real-device entry point in a fixture.

Physical observations on one Corvino DualSD R36S/ArkOS4Clone: copy/move, recoverable trash, restoration and permanent deletion worked; save copy and language/theme persistence observed. Save move and log export are not independently verified on physical hardware. No raw device logs are publicly distributed.

## Previous source staging result

35 tests passed in 13.380 seconds (Windows Python 3.10, synthetic fixtures, no-op os.sync only because that platform lacks the Linux function). No real device access.

## Archive candidate v0.4
The test runner also includes 13 archive-backend tests and 5 actual UI navigation tests (ZIP/TAR.GZ into synthetic TF1/TF2, directory discovery and unsupported formats, exact hashes, no overwrite, cancellation, unsafe paths/links, FAT32 large-file bounds, stale/conflict checks, and bilingual rendered calls with original font metrics). No physical R36S or actual game archive was used. The previous hardware-validation observations do not certify v0.4 generic extraction.

### Final v0.4 result
53/53 synthetic tests passed in 24.211 s; the 18 new archive-focused tests also passed separately in 9.096 s. During one earlier run an existing log-export test exceeded its 8-second fixture timeout on a busy Windows machine; it passed independently and the subsequent combined run passed. The timeout/cleanup was increased only in the test harness, with no runtime change. This is not evidence of physical-console validation. Exact runtime changes and rollback constraints are in [PATCH.md](PATCH.md).
