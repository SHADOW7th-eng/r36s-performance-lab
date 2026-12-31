# DualSD & Focus — integration status / Estado da integração

**2026-12-31 — Engineering checkpoint, not an installer.** The working changes on the physical R36S V20 clone are not yet distributed as reviewed standalone installation scripts. Do not infer compatibility with another board or firmware variant. The published Manager source cannot install or repair DualSD or enable/disable Focus.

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

- Device-specific DualSD, zram and the four-stage Focus scripts were recovered on the development PC. Their hashes and readbacks were checked; retain the originals privately. Review hardcoded card identities, vendor-derived configuration, privilege boundaries and complete rollback before making a reusable installer. A new implementation is a release candidate until independently validated.
- Add a read-only DualSD status screen and a guarded, explicitly confirmed Focus configuration workflow in Manager only after the reviewed scripts and rollback behavior are available. Keep ordinary library management independent from system installation.
- Revalidate reboot persistence, clean exit, and the no-change failure path in the intended physical-device configuration. No automatic boot edits, reformatting, third-party firmware distribution, or raw private logs.

## Resumo em português

O Manager já verifica os cartões e o serviço DualSD esperados antes de copiar, mover ou excluir; não instala o serviço nem corrige montagens sozinho. O diagnóstico de foco confere os marcadores e hashes dos lançadores instalados, mas não ativa ou desativa o recurso. Os instaladores originais específicos deste console e a sequência de correções do Foco foram recuperados e conferidos. A revisão para distribuição continua; não serão distribuídos como instaladores universais ou substituídos por instaladores improvisados. A integração futura deve identificar o hardware, mostrar o estado e exigir confirmação antes de alterar o sistema. O histórico e as medições estão no [marco de engenharia](checkpoint-2026-12-28.md).

## 2026-12-31 — Device log readback / Releitura de logs do console

- **DualSD:** the original device-specific installer validated a 226-system XML and preserved two verified copies of the original configurations. The zram post-reboot report confirms the DualSD service active and the established TF2 writable by UID/GID 1002. No fresh boot or mount change was performed in this review.
- **ZRAM:** the original installer and device log agree on 384 MiB (402,653,184 bytes), `lzo-rle`, swap priority 100, service enabled and active. The log shows `/dev/zram0` as the only swap device, not a swap file on a card. This is not additional physical RAM or a guaranteed performance gain.
- **Automatic Focus:** the recovered sequence is base install (7,188 bytes), timing update (4,002), telemetry update (4,889), then menu-stop wait correction (2,439). The last device readback contains `ES WAIT + TELEMETRIA OK` and repeated `ES STOP CONFIRMADO` events before launcher returns. A zero launcher exit code does not establish that the child game ran correctly. The wait correction depends on the earlier stages and must not be distributed as a standalone installer.
- **Safety:** the archived installers include fixed card identities and device-specific assumptions; the DualSD original also embeds firmware-derived configuration. Do not distribute these unmodified or rerun them on a working device. A portable installer must derive configuration locally, validate the exact hardware/kernel/partition layout, preserve verified backups and provide tested rollback of every changed component. The public [system-tool candidates](https://github.com/ShadCorvino/r36s-performance-lab/tree/system-tools-candidates/scripts/system-candidates) remain read-only audit/preflight tools, not production installers.

**PT-BR:** Os logs do próprio R36S clone V20 confirmam DualSD ativo, zram automático de 384 MiB com `lzo-rle` e prioridade 100, e o Modo Foco aguardando o fechamento real do EmulationStation antes de iniciar o launcher. Não alteramos o boot nem os cartões nessa revisão. A sequência original do Foco tem quatro estágios dependentes entre si, não um instalador universal. O retorno zero do launcher tampouco garante que todos os jogos funcionem. A publicação de uma implementação reutilizável exige identificação do hardware, proteção de dados e reversão testada. Os candidatos públicos fazem apenas auditoria; não os use para reinstalar um console saudável. Faça backup dos cartões e use por conta e risco. Nenhuma garantia de compatibilidade com outros clones ou firmwares.
