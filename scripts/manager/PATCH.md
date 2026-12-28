# Runtime patch and rollback v0.4 / atualização e retorno

**Source candidate.** No universal installer is included. Apply only on an already verified Corvino Manager installation with known mount identities. Do not modify the system partition, boot, launcher, DualSD, game files or any personal log/settings.

The v0.4 runtime consists of the prior 16 runtime files (two updated) and one new module. The 14 unchanged files should match the prior runtime byte-for-byte.

| Runtime file | Previous SHA-256 | v0.4 SHA-256 |
|---|---|---|
| manager_native.py | 2d71879680c230d6fba7d06c85d4973fa6db3d6a55bb47aed2c101926e023e3e | 6a7a49a8ac247ac1e9a603d5c693e48226499f6f4875bab2707e7bc1724d427d |
| manager_i18n.py | 544c552d2486ea41df7fd001d1b9cd35573796112bfd8b5beacae401fccd8d81 | 175cfed3027ec9c9fcaa9e102171e57364f2a04f1cb42034d8f2f110e3f67fd9 |
| manager_archive.py | New / absent | 4f048ca3842940ed7cbca6fa0fa4dd5baeaed42ee8b7132ffad599951548ea2d |

## Safe installation procedure / procedimento seguro

1. Close the Manager and any concurrent file operation; wait for TF1 to return to read-only. Confirm the actual TF1/TF2 source devices and mount modes using the already reviewed guard.
2. Compare the complete installed manager runtime against the previous verified 16-file manifest. Stop on any discrepancy, extra file, symlink or unexpected mount. Do not replace a locally customized build.
3. Prepare the exact 17-file runtime in a new verified stage directory on TF2, compile Python sources, read back each SHA-256 and sync. Do not include tests or documents in the runtime directory.
4. Reserve a unique versioned backup beside the active folder; never overwrite a prior backup. Rename the old runtime to backup and then the verified stage to the active runtime. If the second rename fails with an absent target, restore the backup. If ambiguous, stop and inspect without deleting anything.
5. Verify the installed runtime manifest. Open the Manager via the original reviewed launcher. Check that footer shows v0.4, then browse a synthetic test archive before real use.
6. Rollback: close the Manager; revalidate mount and both manifests; move the v0.4 runtime to a unique diagnostic directory, restore the verified v0.3 backup only to an absent active path. Preserve settings, logs and extracted files. Never remove an incomplete output simply to retry.

No proprietary package-specific extension is included. This release supports generic ZIP/TAR/TAR.GZ/TGZ extraction; RAR/7z/multipart are listed but not extractable in this build. Do not assume the previous hardware observations apply to the new archive feature.
