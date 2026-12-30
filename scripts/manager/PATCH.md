# Runtime patch and rollback v0.6 RC / atualização e retorno

**Source candidate only.** No universal or automatically deployable installer is supplied by this source patch. Apply only to the exactly verified v0.5 runtime on the reviewed Corvino DualSD layout. Do not modify the system partition, boot, launcher, ROMs, game data, saves, personal logs or configuration files.

Prior v0.5 RC runtime: 18 entries. v0.6 RC runtime: 19 entries (includes manager_locales.py); the remaining unchanged files must match the prior manifest exactly.

| Runtime file | v0.5 RC SHA-256 | v0.6 RC SHA-256 |
|---|---|---|
| assets/glyphs.json | a63a63fc78911873b3bffe5ab167341d9d773c90840d18d27d592584dbe4f5c1 | 0a83a767476c0dde77a2017160af7f5517924eba4126ea79415b9d8d0806c931 |
| assets/glyphs.rgba.z | 305687703d85c33f87377b61c206df3fd20832a1def2674989844930690be063 | dff19fd767feac2ffbfe8f0520376b1cc51b19e7258975b9a02381cc8854a546 |
| corvino_manager_gui.py | 815cc49e2884a8bf5bff960bda2336e7388031a73daa76d1db5487bb612848b1 | cd344e89875e95e778ea1019b20041fd477b1c5dcd7e6a7f0886bfd49b85f525 |
| manager_i18n.py | 019be4877d1500402f82b099f8087482444485867880b5652949680acbe35a38 | b5b76ff08edc27520741b1f06d93ee6d9daa04bb51ef27e12df9a2b054c69b54 |
| manager_locales.py | New / absent | e8da170fdd779d491ca5ac8323f0405d1f97c4b3a5b3e7ef636cbb6d994c375b |
| manager_native.py | e1ecf278fa374fa6ae5ed9e7a2a45f0925b122613c5b427221f26f8f49731499 | a5b6a71212688fa0b96bce1601f118d5fef1e57c39082615ebab0d677c9b1951 |
| manager_search.py | 4161dc77d21c83b08eb5a358fb8f5cbe8ebeea132f77520b4f5e90eb355b93e6 | 0efa2c107620e6c406db2dfa478fb47ce5e56566f34fafd05d6bc8a0f4576a9f |
| manager_settings.py | 4e46a5cd313c367b3f3bdf1877d758dfff9560885ae35910d367a6704420f77a | 9fe96700537e3771169edb2c458730aa41f0b04d85de4ddd740e61ef4f758bfe |
| manager_themes.py | 889491c4d5ba7023083f5e4a53872422c75c49d9078a8361bc027b8f48cbaecb | a07f097ea8a3757e0d4939af00e16f47e6bc3cd5f4af4fd0c1f790facbbe1850 |

## Safe procedure (requires a separately reviewed, hash-pinned installer)

1. Close Manager; wait for all operations to finish and TF1 to be read-only. Validate TF2 identity and the **complete** current 18-entry runtime manifest; abort on any unknown extra path, missing file, symlink or mismatching hash.
2. Prepare the exact 19-entry runtime in an exclusive new TF2 stage. Compile Python and verify byte hashes, including the glyph atlas (1024×1024) and locale module. Sync before activation. Do not skip components.
3. Create a unique verified backup of the original runtime and durable journal before renaming the original aside. Activate staged runtime only after all hashes match. If an interruption leaves ambiguous data, stop for inspection. Use an installer with tested idempotent recovery; no destructive fallback.
4. Verify the installed files and open via the original launcher. Footer must show v0.6 RC. Confirm home ordering, all themes, seven languages, controller navigation, keyboard input and persistence on the actual device. Test only with noncritical synthetic archives/files.
5. Rollback only to the exact preserved v0.5 runtime manifest using a verified backup and journal; preserve user settings/logs/saves. Be aware that a profile saved with a new locale code may fall back to Portuguese in the previous version; do not delete the profile.

This is a release candidate, not a stable release; the maintainer reported successful opening and no observed errors during initial physical testing on one R36S V20 clone (2026-12-29). Individual operation logs and independent physical validation remain pending. Previous supported archive formats and safety limits remain unchanged. RAR/7z/multipart are listed but not extracted. See [IDIOMAS.md](IDIOMAS.md) and [TESTING.md](TESTING.md).
