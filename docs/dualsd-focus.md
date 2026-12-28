# DualSD & Focus — integration status / Estado da integração

**2026-12-28 — Engineering checkpoint, not an installer.** The working changes on the physical R36S V20 clone are not yet distributed as reviewed standalone installation scripts. Do not infer compatibility with another board or firmware variant. The published Manager source cannot install or repair DualSD or enable/disable Focus.

## DualSD

The factory-firmware experiment restored both libraries and write access after reboot, without manual permission repair. On the investigated device, the verified layout is:

| Role | Source | Mount | Expected |
| --- | --- | --- | --- |
| TF1 ROM partition | `/dev/mmcblk1p3` | `/mnt/corvino-tf1` | read-only outside explicitly guarded writes |
| TF2 ROM partition | `/dev/mmcblk2p1` | `/roms` | writable, user/group 1002 |

The existing Manager validates these fixed identities, mount options, the active `corvino-dualsd.service`, and the absence of unexpected alternate mounts before operating. See [DeviceGuard](../scripts/manager/manager_backend.py) and [mount validation](../scripts/manager/corvino_transfer.py). These are checks for the known layout, **not a universal hardware detector or mount installer**. A missing or unexpected mount must stop operations, not trigger repartitioning or a write to the Linux partition.

## Focus

On the test unit, manual Focus stopped EmulationStation while a heavy game ran, freeing about 174 MiB of available memory in the measured Battlefront session. Automatic Focus was then corrected to avoid the first-launch regression. N64 and Battlefront opened on their first launch in the subsequent hardware checks. The menu returned after the game closed. The game launcher must wait for the frontend to stop, run the game as its normal user, and restore the menu on exit. The Linux operating system remains running. The experiment uses persistent 384 MiB zram separately. This is not a guarantee of improved FPS or compatibility across all games.

The [published Manager diagnostics](../scripts/manager/manager_system.py) checks the existing Focus launcher markers, installed wrapper manifest and hashes without executing or changing those scripts. It reports evidence of installation, not a guarantee of current activity. An activation/deactivation/installation menu action is **not included** in the published build.

## Next source release / Próxima publicação

- Recover the exact hardware-tested DualSD and Focus scripts and their rollback counterparts from the development PC; review dependencies, hardcoded paths, privileges, mount identities, and restore behavior before publishing them. No substitute untested installer is provided here.
- Add a read-only DualSD status screen and a guarded, explicitly confirmed Focus configuration workflow in Manager only after the reviewed scripts and rollback behavior are available. Keep ordinary library management independent from system installation.
- Revalidate reboot persistence, clean exit, and the no-change failure path in the intended physical-device configuration. No automatic boot edits, reformatting, third-party firmware distribution, or raw private logs.

## Resumo em português

O Manager já verifica os cartões e o serviço DualSD esperados antes de copiar, mover ou excluir; não instala o serviço nem corrige montagens sozinho. O diagnóstico de foco confere os marcadores e hashes dos lançadores instalados, mas não ativa ou desativa o recurso. Os scripts originais de instalação e reversão do console estão pendentes de recuperação e revisão; não serão substituídos por instaladores improvisados. A integração futura deve identificar o hardware, mostrar o estado e exigir confirmação antes de alterar o sistema. O histórico e as medições estão no [marco de engenharia](checkpoint-2026-12-28.md).
