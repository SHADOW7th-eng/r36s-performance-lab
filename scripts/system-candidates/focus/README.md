# Corvino Manual Focus — NEW experimental algorithm / NOVO algoritmo experimental

**Source/review only. Read-only CLI. Not the original hardware-tested installer. No automatic mode.** This independent candidate is reconstructed from the public engineering checkpoint, not copied from the original TF2 scripts. The mutation modes are deliberately disabled, even with confirmation, until a reviewed physical reference hardware profile and the recovery sequence are validated. Do not call internal functions against real hardware or remove guards.

## Português

### Proposta

O foco manual pretende parar apenas o frontend EmulationStation enquanto **um único jogo** é executado por um lançador legítimo já existente. O jogo seria executado como usuário normal `ark` (UID/GID 1002), não como root. O algoritmo proposto usa unidade systemd temporária independente, registra a intenção de restauração antes de parar o frontend, exige que o hook `ExecStopPost` esteja registrado, e tenta restaurar o menu após término/erro/interrupção. O limite de teste proposto é 30 minutos. Nenhum serviço permanente, boot, ZRAM, CPU, drivers, ROMs, binários, BIOS, jogos ou saves é alterado por esta publicação. Não há garantia de FPS.

A interface de linha de comando desta revisão só faz pré-verificação de leitura. `--run`, `--recover` e as entradas internas de execução/reversão sempre retornam erro, sem iniciar serviços, gravar estado ou executar jogos. As funções de escrita permanecem no código apenas para revisão e testes simulados; não as invoque manualmente.

### Pré-verificação de leitura

Em terminal independente do EmulationStation:

```sh
python3 focus_candidate.py --launcher '/roms/ports/Nome do Jogo.sh'
```

A chamada não para serviços, não cria arquivos e não inicia jogos. Se a configuração corresponder aos critérios provisórios, mostra identidade/hash do arquivo de unidade e caminho/hash do lançador. Caso informe STOP, não tente contornar verificações. Uma pré-verificação bem-sucedida **não autoriza execução real**.

### Requisitos provisórios, ainda não certificados

- R36S RK3326 e configuração Corvino DualSD já existente: TF1 `/dev/mmcblk1p3` em `/mnt/corvino-tf1` RO; TF2 `/dev/mmcblk2p1` em `/roms` RW; serviço `corvino-dualsd.service` ativo. O identificador completo da placa/device-tree e versão exata do firmware precisam ser verificados.
- O candidato recusa a presença do foco automático anterior em `/usr/local/share/corvino-auto-focus`. Não desinstale aquele foco funcional para experimentar.
- A hipótese de serviço `emulationstation.service` deve ser confirmada fisicamente: processo principal real, UID 1002, cgroup, unidade root-only, dependências, hooks, drop-ins, forma de parada/retorno. O serviço real deste firmware ainda é desconhecido para esta implementação.
- O suporte a Type=exec, ExecStopPost, --collect, acesso gráfico/áudio/input e recuperação de uma unidade transitória precisa de teste controlado. O algoritmo não comprova que esses recursos estão disponíveis no firmware.
- Um único lançador .sh legítimo existente, diretamente em `/roms/ports`, regular, não link, proprietário 1002, SHA confirmado; nada de scripts de manutenção, Hub, caminhos arbitrários ou jogos em execução concorrente.
- Backups independentes verificados, energia estável e acesso de recuperação independente são requisitos para qualquer futura validação física.

### Como os mantenedores validarão antes de habilitar

1. Recuperar o perfil de hardware/firmware completo em modo de leitura, inclusive identidade dos cartões, modelo device-tree, montagens, serviço frontend, PID/cgroup, dependências, hooks e unidade instalados. Preservar hashes e backups, sem publicar logs privados.
2. Revisar e validar a forma de parada do serviço e ExecStopPost em um ambiente de teste isolado. Confirmar que parar o frontend não interrompe serviços essenciais e que falha antes da parada não toca o sistema.
3. Validar uma sessão manual com lançador legítimo selecionado, UID/GID1002, acesso ao display/áudio/input, ausência de processos concorrentes, retorno do menu após saída normal, falha de jogo, interrupção e timeout. Verificar também recuperação após falha de parada e ausência de arquivos/serviços persistentes.
4. Registrar resultados e só então publicar uma revisão separada que habilite execução para o perfil exato, com rollback explícito e documentação individualizada. Sem procedimento de instalação real nesta revisão.

Se o menu não retornar em uma sessão de teste futura, um operador deverá ter acesso independente e um plano de recuperação validado. Não se promete recuperação após bateria acabar, kernel travar ou mídia falhar. Não use kill, rm ou alterações de boot para forçar compatibilidade.

## English

This is a **new, unvalidated manual-focus algorithm, source/review only**, not the recovered original installer. It proposes stopping the verified EmulationStation service for one trusted existing game launcher running as ark UID/GID1002. An independent temporary systemd unit would own the processes, verify ExecStopPost, record restoration intent before stopping the frontend, cap runtime to 30 minutes and attempt recovery on normal exit, error or interruption. These behaviors are mock-tested, not physically proven. No persistent system/boot modifications, game file or binary edits, remounting, driver or clock changes are performed by this release.

**Real execution is intentionally disabled.** All run, recovery and internal execution CLI flags fail closed before preflight or writes. Internal functions are present for source review and synthetic tests only; do not call them against a real device.

The read-only preflight command above can report provisional service/launcher identity and hashes, but does not authorize execution. The exact device-tree board identifier/firmware, existing Corvino DualSD layout, frontend unit and stop dependencies, normal-user identity, systemd transient service features, graphics/audio/input access and restoration under failure must be verified by a maintainer. The candidate refuses an existing earlier auto-focus installation; do not remove it to attempt this prototype. See the Portuguese criteria above. No real install/run recipe is provided.

Before enabling a future reviewed build, maintainers will collect a complete read-only reference profile, independently verify backups, review the exact unit and its dependencies, validate independent recovery in an isolated lab, then test one selected launcher with normal user privileges, normal close, failure/interruption/timeout and menu return. Only after physical confirmation will a separate hardware-specific revision enable manual execution. No automatic installer or persistence is proposed here. No universal compatibility, FPS or power-failure recovery guarantee.

## Tests / Validação

```sh
python3 -m unittest -v test_focus.py
```

15 synthetic tests cover the default read-only route, wrong environment, actual subprocess CLI refusal for all mutation flags, explicit confirmation refusal, success/error/interruption recovery, absent independent hook, frontend failing to stop, stale launcher, changed frontend identity, no restoration without an intent marker, normal-user command construction, transient-unit command construction and recovery failure preserving the marker. Mocks replace actual systemd, cards and game operations; no service was started/stopped or physical card changed. The default CLI on the cloud host also stops on the missing device-tree, with no writes. Historical performance measurements belong to the earlier tested implementation, not this new algorithm.

Automatic focus and original rollback scripts remain unavailable pending source recovery.
