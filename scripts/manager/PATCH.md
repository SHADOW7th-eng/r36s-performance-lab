# Runtime patch and rollback v0.5 RC / atualização e retorno

**Source candidate.** No universal installer is included. Apply only on an already verified Corvino Manager installation with known mount identities. Do not modify the system partition, boot, launcher, DualSD, game files or any personal log/settings.

The v0.5 RC runtime consists of the prior 17 runtime files (four updated) and one new module. The 13 unchanged files should match the prior runtime byte-for-byte.

| Runtime file | Previous SHA-256 | v0.5 RC SHA-256 |
|---|---|---|
| corvino_manager_gui.py | 9645ba22e2cc12b7db6fff3c5fe15b0d6eb3f0ef410b222c79507345010f62e4 | 815cc49e2884a8bf5bff960bda2336e7388031a73daa76d1db5487bb612848b1 |
| manager_archive.py | 4f048ca3842940ed7cbca6fa0fa4dd5baeaed42ee8b7132ffad599951548ea2d | aeab9046ccfdd1002789ecdd249db830b8fbd6b0351dd84e954836885c7415c2 |
| manager_i18n.py | 175cfed3027ec9c9fcaa9e102171e57364f2a04f1cb42034d8f2f110e3f67fd9 | 019be4877d1500402f82b099f8087482444485867880b5652949680acbe35a38 |
| manager_native.py | 6a7a49a8ac247ac1e9a603d5c693e48226499f6f4875bab2707e7bc1724d427d | e1ecf278fa374fa6ae5ed9e7a2a45f0925b122613c5b427221f26f8f49731499 |
| manager_search.py | New / absent | 4161dc77d21c83b08eb5a358fb8f5cbe8ebeea132f77520b4f5e90eb355b93e6 |

## Safe installation procedure / procedimento seguro

1. Close the Manager and any concurrent file operation; wait for TF1 to return to read-only. Confirm the actual TF1/TF2 source devices and mount modes using the already reviewed guard.
2. Compare the complete installed manager runtime against the previous verified 17-file manifest. Stop on any discrepancy, extra file, symlink or unexpected mount. Do not replace a locally customized build.
3. Prepare the exact 18-file runtime in a new verified stage directory on TF2, compile Python sources, read back each SHA-256 and sync. Do not include tests or documents in the runtime directory.
4. Reserve a unique versioned backup beside the active folder; never overwrite a prior backup. Rename the old runtime to backup and then the verified stage to the active runtime. If the second rename fails with an absent target, restore the backup. If ambiguous, stop and inspect without deleting anything.
5. Verify the installed runtime manifest. Open the Manager via the original reviewed launcher. Check that footer shows v0.5 RC, then browse a synthetic test archive before real use.
6. Rollback: close the Manager; revalidate mount and both manifests; move the v0.5 RC runtime to a unique diagnostic directory, restore the verified v0.4 backup only to an absent active path. Preserve settings, logs and extracted files. Never remove an incomplete output simply to retry.

No proprietary package-specific extension is included. This release supports generic ZIP/TAR/TAR.GZ/TGZ extraction; RAR/7z/multipart are listed but not extractable in this build. Do not assume the previous hardware observations apply to the new archive feature.


Do not deploy as stable: v0.5 RC remains awaiting physical tests. For a local updater, ensure persistent recovery journal before the first rename and verified rollback after interruption; do not install from a partially matching manifest. The runtime ZIP is not a universal installer. Keep archived originals, saves and personal logs separate.
