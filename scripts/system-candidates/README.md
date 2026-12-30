# Corvino System Tools — research candidates / candidatos de pesquisa

**Do not install as a replacement for the original device-tested scripts.** These independently reconstructed research tools are deliberately read-only at the public entry points. The original automatic Focus, DualSD and persistent zram installers and their rollback counterparts have not been recovered yet. They were tested on the maintainer's R36S V20 clone; these *new* candidates have only synthetic validation.

## Português

| Ferramenta | O que faz nesta revisão | Testes |
|---|---|---|
| [Foco manual](focus/README.md) | Pré-verifica o ambiente e um lançador selecionado. O algoritmo de parar o frontend, iniciar jogo como usuário normal e recuperar menu foi desenvolvido e testado em simulação; execução real e recuperação bloqueadas. | 15/15 |
| [DualSD](dualsd/README.md) | Confere partições físicas, montagens, permissões e serviço. Não monta, repara, formata ou altera boot. | 27/27 |
| [zram e OOM](zram/README.md) | Exibe swap comprimida, RAM, algoritmo e eventos de falta de memória; plano de referência 384 MiB lzo-rle. Aplicação e reversão reais bloqueadas. | 14/14 |

**56/56 testes sintéticos aprovados.** Sem gravação em cartões, alteração de firmware ou uso do console físico. As ferramentas não substituem o ambiente funcional do mantenedor. Cada guia oferece instruções de pré-verificação e requisitos para uma futura validação segura. Não execute componentes internos nem remova as travas.

O [Corvino Manager v0.6 RC](https://github.com/ShadCorvino/r36s-performance-lab/releases/tag/v0.6-rc) permanece separado e não é afetado por esta branch. O [histórico físico](../../docs/dualsd-focus.md) documenta os resultados alcançados com os scripts **anteriores**, não com os novos candidatos. O Foco libera memória do frontend durante o jogo; DualSD mantém duas bibliotecas e permissões após reinicialização; zram comprime memória para swap sem adicionar RAM física.

## English

| Tool | Current scope | Tests |
|---|---|---|
| [Manual Focus](focus/README.md) | Read-only preflight; proposed normal-user launch and frontend restoration algorithm mock-tested. All real execution/recovery flags blocked. | 15/15 |
| [DualSD audit](dualsd/README.md) | Fixed-card identity, mount, ownership and existing service audit. No mount, boot, permission or service changes. | 27/27 |
| [zram / OOM](zram/README.md) | Read-only memory, swap, compression and OOM diagnosis; 384 MiB lzo-rle reference. Apply/undo blocked. | 14/14 |

**56/56 synthetic tests; no hardware validation of these new implementations.** Existing systems are not modified and no installer or persistence is supplied. Recover and compare the exact original hardware-tested scripts, firmware/service fingerprints and rollback before any new device-specific activation. Do not bypass guards. See the bilingual per-tool guides.

[Issues and community feedback](https://github.com/ShadCorvino/r36s-performance-lab/issues) are welcome. Share exact board/firmware versions and sanitized evidence only. Source is MIT; as-is, no warranty or universal compatibility.
