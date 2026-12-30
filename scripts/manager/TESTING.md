# Validation / validação

The 53-test selection (35 regression + 18 archive tests) is reproducible with `python3 run_fixture_tests.py`. It creates only synthetic temporary directories and mock game-byte patterns, not ROMs. Real mount/writer calls are rejected by fixtures. The tests do not install, launch or change a physical console.

## Test coverage
- UI/integration (9): immediate startup without scanning, language/theme persistence, name/size/mtime order preserving selection, X continuing without bypassing START, system diagnostic refresh without writes, inert log viewing and explicitly confirmed export, all four save transfer combinations, screen/result behavior after trash, save-view PT/EN.
- Save engine (13): exclusive association, copy/move combined and save-only, matching ROM checks, conflict and sharing protection, cancellation/token checks and source preservation.
- System tools (13): fixed-path diagnostic reads, focus status evidence, whitelist/text sanitation, safe exports/imports backend, cancellation/changed-file checks. Import UI is not exposed.
- Additional test methods and restore fallback tests are included for deeper Linux/SDL/engine review; not counted in the 35 figure.

Windows runner supplies a no-op `os.sync` only when unavailable, for synthetic filesystem fixtures. Linux uses native `os.sync`. The physical UI/runtime, controllers, Linux mount checks and actual storage synchronization are not proven by the synthetic Windows run. The Linux-only SDL renderer may be tested separately with the dummy driver. Never run the real-device entry point in a fixture.

Physical-device observations are not part of these fixture results. No raw device logs are publicly distributed.

## Previous source staging result

35 tests passed in 13.380 seconds (Windows Python 3.10, synthetic fixtures, no-op os.sync only because that platform lacks the Linux function). No real device access.

## Archive candidate v0.4
The test runner also includes 13 archive-backend tests and 5 actual UI navigation tests (ZIP/TAR.GZ into synthetic TF1/TF2, directory discovery and unsupported formats, exact hashes, no overwrite, cancellation, unsafe paths/links, FAT32 large-file bounds, stale/conflict checks, and bilingual rendered calls with original font metrics). No physical R36S or actual game archive was used. The previous hardware-validation observations do not certify v0.4 generic extraction.

### Final v0.4 result
53/53 synthetic tests passed in 24.211 s; the 18 new archive-focused tests also passed separately in 9.096 s. During one earlier run an existing log-export test exceeded its 8-second fixture timeout on a busy Windows machine; it passed independently and the subsequent combined run passed. The timeout/cleanup was increased only in the test harness, with no runtime change. This is not evidence of physical-console validation. Exact runtime changes and rollback constraints are in [PATCH.md](PATCH.md).

## v0.5 RC — 2026-12-29

- Full Linux Python 3.12 fixture run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -v`: 94/94 passed in 1.447 s. Of these, 77 pre-existing tests and 17 new cases. The selected portable runner includes the 17 new cases (one abrupt-process-exit test skips where fork is unavailable).
- New coverage: direct-mode space reservation, source preservation, casefold conflicts, late name conflict, rollback of only newly created files, internal paths, durable journal and real abrupt isolated-process termination (`os._exit`), pending retry guard, malformed ZIP/TAR/GZIP, reserved metadata names, TF1 open-descriptor closure before write guard, read-only index, unknown library discovery and possible port classification, cancellation and bounded partial scan, 5,000-file fixture (0.129s cloud scan, no disk reads during filtering), controls through actual LiveModel, immediate language behavior, keyboard/cache, direct and default extraction.
- 12 PNG captures were rendered with dummy SDL from actual native screens and reviewed at 640×480. This is an interface simulation, not a photograph or physical-device validation. Cloud timings DO NOT predict R36S performance.
- Physical validation of v0.5 RC, direct extraction on actual cards and same-TF1 extraction is pending. These fixture results do not certify hardware operation.
- Known gaps: RAR/7z/multipart are detected but cannot be extracted; unknown game libraries/Ports are searchable but not enabled for transfer/move/deletion. Focus and DualSD install/activate/deactivate are not implemented in Manager; read-only diagnostics only. Log view/export is present; import internal backend is not exposed in UI. No automatic old-script cleanup.

- Selected runner: `python3 run_fixture_tests.py`: 70/70 passing (0.767s). On non-fork systems the abrupt exit test is skipped.
- Independent stress matrix: `python3 stress_fixture.py` (Linux), 4/4 groups: 16 unsafe ZIP path/name combinations, five TAR special/link types, corrupted ZIP CRC in both extraction modes, 20,000-file synthetic dual-card search. Independently observed cloud scan 0.503s, median cached query 9.4ms, maximum 17.4ms, peak approximately 38 MiB RSS; not R36S timings. Nothing on physical cards was accessed.
- Separate local updater verification (outside Manager runtime test count): eight safety groups and one exact-payload fixture, interrupted processes before backup, after backup and after promotion, journal validation, compile failure, wrong source rejection, backup identity and rollback. Actual installation on hardware still requires validation.

## v0.6 RC — UI feedback candidate

- Full Linux Python 3.12 synthetic run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -v`, **101/101 passed** (94 prior + 7 new). Selected fixture runner: **77/77 passed**. Existing backend checks retained, with navigation steps changed to match the new menu and Y platform discovery.
- Seven new cases: home and cross-column controller navigation; A cycles platform without disk reads, Y discovers new libraries; seven-language instant application and persistence; complete translation/template/glyph coverage; Russian/Latin keyboard switching and Cyrillic query; Vietnamese accent and Đ/đ matching; theme-specific action color contrast (≥4.5:1 for primary action titles on normal and selected panels).
- `SDL_VIDEODRIVER=dummy python3 render_feedback.py` rendered 165 saved native 640×480 fixture PNGs across all seven locales and four palettes; measured zero non-raw text overflows in the exercised screens. Previews are simulations, not photographs or handheld benchmarks.
- Maintainer observation, 2026-12-29: v0.6 RC opened on the physical R36S V20 clone; after UI/feature testing, the maintainer reported no errors observed so far and approved public distribution. Individual operation logs and independent physical verification remain pending. No actual card, real mounts, firmware, boot, game assets or personal logs were accessed during the synthetic tests. Existing limitations remain unchanged.
