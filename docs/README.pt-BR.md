# Laboratório R36S: desempenho e compatibilidade

Projeto de diagnóstico de Linux embarcado em um R36S clone V20, com foco em estabilidade, medições reais, documentação e correções reversíveis. O console utiliza firmware ArkOS de fábrica, dois cartões microSD (64 GB e 32 GB) e aproximadamente 937 MiB de RAM utilizável segundo o Linux.

## Aviso importante

> **SOFTWARE EXPERIMENTAL — USE POR SUA CONTA E RISCO.** Estas ferramentas podem modificar montagens dos cartões e arquivos. Faça backups completos e verificados dos dois cartões e dos saves antes de usar. As variantes de hardware e firmware podem apresentar resultados diferentes. Não interrompa uma transferência. O software é fornecido no estado em que se encontra, sem garantia; autores e colaboradores não assumem responsabilidade por danos, perdas ou falhas na medida permitida pela legislação aplicável. Consulte a [licença MIT](../LICENSE).

## Código-fonte do Corvino Manager

[Corvino Manager v0.4 candidato](../scripts/manager/README.md): interface gráfica, 53 testes sintéticos aprovados. Extração ZIP/TAR; RAR/7z/multipart identificados, não extraídos. Validação física da nova função pendente. Consulte [arquivos compactados](../scripts/manager/ARCHIVES.md) e [patch e rollback](../scripts/manager/PATCH.md). Esta publicação é de código-fonte, não um instalador universal.

### Prévia da interface

![Demonstração do menu Corvino Manager](images/manager-menu.png)

[Ver prévias de transferência e exclusão](interface-preview.md) · [Estado da integração do DualSD e modo foco](dualsd-focus.md)

Imagens da demonstração gráfica v0.1 de 27/12, com operações simuladas. Não são fotografias do console nem capturas da versão atual; a interface e os comandos evoluíram desde então.

## Resultados confirmados

- **Dual-SD permanente:** as bibliotecas dos dois cartões aparecem após reiniciar. O TF2 passou a ser montado com permissões adequadas ao usuário do sistema, e a gravação de saves e o OldBits funcionaram sem reparo manual.
- **zram persistente:** dispositivo de swap comprimida de 384 MiB, confirmado ativo após reiniciar. O tamanho lógico da swap não equivale a 384 MiB de RAM física extra.
- **Foco manual:** em uma sessão de Star Wars: Battlefront, interromper somente o frontend EmulationStation aumentou a memória disponível em cerca de 174 MiB. O jogo permaneceu jogável durante 542 segundos, sem OOM kill, e retornou ao menu quando o jogador encerrou a sessão.

- **Foco automático:** após corrigir a regressão de primeira execução, o usuário confirmou abertura de primeira no N64 e Battlefront. Ainda não é garantia de desempenho universal.
- **Corvino Manager:** cópia/movimentação nos dois sentidos, lixeira, restauração, exclusão definitiva, interface com idiomas/temas e uma cópia de save foram testados. Exportação de logs e movimentação de saves precisam de validação física independente.

## Pendências

1. **Foco automático:** verificar estabilidade em sessões mais longas e em outros títulos, sem generalizar o resultado de Battlefront.
2. **Black:** lentidão forte em uma parte do jogo. Verificar modo foco, RAM, áudio, GPU e temperatura; o port está em acesso antecipado e pode ter limitações próprias.
3. **Minetest/Luanti:** retirado após testes de gameplay malsucedidos; uma alternativa mais leve poderá ser investigada.
4. **N64:** corrigir desempenho, áudio e compatibilidade por jogo nos dois cartões, priorizando Rogue Squadron, Battle for Naboo, Shadows of the Empire e preservando Majora's Mask. O teste isolado do Pirry foi interrompido porque RetroArch ARM64 instalado não oferece suporte a Vulkan.

O objetivo não é prometer compatibilidade total. É registrar o que foi medido, preservar as configurações que funcionam e validar cada alteração antes de publicar uma versão estável.

[Marco de engenharia de 28/12](checkpoint-2026-12-28.md) · [Registro técnico de incidentes](incidents.md) · [Protocolo de testes](test-protocol.md)
