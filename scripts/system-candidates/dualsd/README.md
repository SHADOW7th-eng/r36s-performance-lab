# Corvino DualSD — read-only audit candidate / diagnóstico somente leitura

**Candidate, not an installer.** © 2026 Shadow (ShadCorvino) · Corvino Lab · MIT.

## Português

O instalador original que modificou o boot do aparelho não foi recuperado. Esta é uma implementação nova e independente do diagnóstico, baseada no perfil comprovado do clone R36S V20 com ArkOS4Clone. Ela não substitui o serviço original nem corrige permissões, monta cartões ou edita o boot.

| Papel | Partição de ROMs | Ponto de montagem | Sistema esperado | Estado |
|---|---|---|---|---|
| TF1 | /dev/mmcblk1p3 | /mnt/corvino-tf1 | exFAT (nativo ou FUSE) | ro |
| TF2 | /dev/mmcblk2p1 | /roms | FAT32 (vfat) | rw |

O proprietário esperado em ambos os pontos é UID/GID 1002. O TF2 deve expor uid/gid nas opções da montagem. No TF1 via FUSE a identificação do dispositivo virtual não prova o dispositivo físico subjacente; o programa compara a fonte declarada com a partição física e relata esta limitação. O serviço corvino-dualsd.service precisa estar ativo. Montagens alternativas, sobrepostas ou aninhadas provocam STOP. Um STOP pode ser esperado durante operações protegidas (ex.: TF1 temporariamente gravável ou bind mounts); aguarde o retorno ao estado normal, não desmonte nada por causa desse diagnóstico.

Execute no console por terminal, com Python 3:

    python3 -B dualsd_audit.py --lang pt
    python3 -B dualsd_audit.py --json

Não é necessário instalar este script no sistema: execute a partir de uma cópia em local conhecido. A opção JSON imprime evidências técnicas na saída padrão (alguns diagnósticos técnicos permanecem em inglês). Não cria logs automaticamente, arquivos de teste, backups ou qualquer outro arquivo. Não há acesso a dados de jogos/saves. Execute com o Manager fechado e nenhuma transferência em andamento.

* Código 0 / PROFILE_MATCH: estado compatível com o perfil inspecionado. Não significa que jogos, saves, gravação ou persistência após reboot foram testados.
* Código 2 / STOP: não há evidência suficiente do perfil; não aplique mudanças. Nenhum reparo automático é oferecido.
* Capturas não são atômicas; outra operação simultânea pode alterar o estado. Este diagnóstico não substitui as guardas de escrita do Manager.

### Plano condicionado de recuperação — não executável

1. Antes de qualquer alteração futura, obtenha imagem de backup integral dos cartões com verificação e cópia separada da configuração original de boot, início de sessão, arquivo de serviço e seus scripts. Preserve as partições e saves; não sobrescreva backups.
2. Compare modelo/DTB/firmware e partições reais com o aparelho de referência; verifique serviço e dependências. Se qualquer parte divergir, interrompa. Não derive nomes de dispositivo pela posição de um slot, capacidade ou letra do Windows.
3. Revise os arquivos originais de serviço/boot e seus pontos de integração no EmulationStation. Sem eles **não há instalação persistente segura**. Não adicione um serviço reconstruído às cegas e não altere fstab, boot ou sistema de arquivos.
4. Somente após revisão humana, confirmação explícita e rollback verificável, teste uma candidata separada em mídia de teste compatível (não a única cópia). Valide as duas bibliotecas, propriedade, criação/remoção controlada de um arquivo de teste, saves e reboot. Qualquer falha: interrompa e restaure a configuração/imagem original validada, fora desta ferramenta.
5. No aparelho já funcionando, não execute uma reinstalação: o Manager continua usando as guardas existentes para manter TF1 somente leitura fora das operações protegidas.

## English

The original boot-modifying installer has not been recovered. This independently written diagnostic is based on the documented profile of one R36S V20 ArkOS4Clone test unit. It does not install or repair DualSD, change permissions, mount/unmount devices, write probes, alter boot, or install a service. Run with the Manager closed and no transfer in progress:

    python3 -B dualsd_audit.py --lang en
    python3 -B dualsd_audit.py --json

It checks the fixed partition names and sysfs partition identities, exact mountpoints/root mount, filesystem type, VFS and superblock modes, effective mount-root uid/gid 1002:1002, explicit TF2 uid/gid options, alternate/nested mounts, and active corvino-dualsd.service. Native filesystem device numbers must match the block partition; for FUSE the reported virtual device number differs from the physical partition and a notice reports the limitation. No write permission, application behavior, or reboot persistence is tested. Output goes to stdout without writing logs or files. Exit 0 PROFILE_MATCH means the observed snapshot matches the expected profile; exit 2 STOP means unknown, mismatched, or unavailable evidence. A temporary guarded write or nested bind may yield STOP; do not unmount anything in response. Snapshots are not atomic. This does not replace ongoing Manager operation guards.

### Guarded recovery plan (documentation only)

Before a future repair, obtain verified full card images and recover exact original firmware boot/session/service files and scripts. Verify hardware, DTB, partition layout and dependencies; stop on differences. Review integration and recovery steps before any edits. Without original boot/service files, do not improvise persistent installation or edit fstab/boot. Only after explicit confirmation, review and verified rollback, test on compatible spare media; validate both libraries, ownership, a controlled write probe, saves and reboot. Stop on failure and restore the verified original image/configuration outside this tool. Do not reinstall on a working device.

## Validation / Validação

Run the synthetic unit tests:

    python3 -B -m unittest -v test_dualsd_audit

No test mounts or devices are created. The mock suite checks expected layout, FUSE limitation, wrong sources/partitions, permissions, modes, alternate/nested/stacked mounts, failed service, malformed inputs and rejection of unsupported repair arguments. The actual command-line entry point has been exercised on an unrelated Linux cloud machine: it safely reported STOP. Real-device behavior, exact original service code, and reboot persistence remain unverified for this new candidate.

Source basis: repository documentation docs/dualsd-focus.md and previously reviewed scripts/transfer/corvino_transfer.py and scripts/manager/manager_backend.py. Those describe the already-working layout, not an installation procedure. Use at your own risk; provided AS IS with no warranty (see LICENSE).
