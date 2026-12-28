# Engineering checkpoint / Marco de engenharia — 2026-12-28

This is a reproducible case study, not a firmware distribution or a certification for all R36S variants.

## Português

### Do diagnóstico à ferramenta

1. **Base funcional:** preservamos o firmware de fábrica do R36S V20 clone e identificamos o comportamento real dos dois cartões. A montagem do TF2 com o usuário normal resolveu a necessidade de reparo manual de gravação. O DualSD voltou a carregar as duas bibliotecas e saves após reinicialização.
2. **Memória:** o console apresenta cerca de 937 MiB utilizáveis. A zram persistente de 384 MiB é swap comprimida em RAM, não capacidade física adicional. O Linux reportou 393.212 KiB de swap. O foco manual liberou aproximadamente 174 MiB em uma sessão de referência; o jogador encerrou Battlefront normalmente após 542 s, sem OOM.
3. **Modo foco automático:** as primeiras tentativas mostraram uma regressão: abrir o jogo duas vezes e demora na volta ao frontend. Ajustamos a espera e o ciclo de lançamento/retorno do menu. O jogador confirmou N64 e Battlefront abrindo na primeira tentativa após a atualização, e Battlefront funcionou no teste seguinte. Não é garantia de estabilidade em todos os títulos. PS1 leve não precisa ser sacrificado para otimizar plataformas mais pesadas.
4. **Corvino Manager:** começamos com seleção de jogos por plataforma, transferência unidirecional, verificação SHA-256 e confirmação de integridade. Evoluímos para duas direções, cópia/movimentação, lixeira/restauração/exclusão definitiva, seleção múltipla, saves, interface dedicada, PT/EN, temas, progresso e configurações. A leitura de bibliotecas passou a ser feita por plataforma e com cache, para evitar varrer todos os arquivos a cada navegação.
5. **Segurança:** a interface distingue copiar e mover; os originais só podem ser removidos depois da verificação dos destinos. A lixeira não libera espaço até exclusão definitiva. O sistema não deve ser reformatado, nem a partição Linux usada como armazenamento de jogos. A ação destrutiva exige confirmação, e backups são indispensáveis. SHA-256 detecta diferenças de bytes, não certifica que um jogo seja compatível, legítimo ou livre de malware.
6. **Validação física:** operações de cópia, movimentação, lixeira, restauração e exclusão definitiva foram testadas pelo jogador no console. Uma cópia de save TF1→TF2 produziu evidência de cópia verificada e operação concluída. Idioma e tema foram alterados e a configuração de tema persistiu; o usuário confirmou que o aplicativo abriu e a interface funcionou. A movimentação de saves e exportação de logs ainda precisam de verificação física independente; o carregamento do save no emulador também não foi comprovado.
7. **Experimentos e limites:** Minetest foi retirado a pedido após dificuldades de controle, criação de mundo e encerramento. Uma tentativa isolada de Pirry foi bloqueada antes de instalar o núcleo: o RetroArch ARM64 de fábrica reportou `Vulkan - Video driver: no`; nenhuma configuração original foi substituída. Dark Souls, port em beta, recebeu a variável de limite de 20 FPS, mas o motor reportou 25 FPS. Um teste de 127 s terminou em OOM; o port foi removido do cartão e os saves preservados. O arquivo único de disco do Outbreak mede 4.330.833.920 bytes, superior ao limite FAT32 de 4.294.967.295 bytes. O pacote distribuído em partes foi colocado no diretório local do Hub; o reconhecimento e a instalação permanecem em investigação. Não há garantia de compatibilidade.

### O que as configurações significam

- **ZRAM:** troca páginas de memória pouco utilizadas por versões comprimidas na própria RAM; ajuda sob pressão, mas aumenta trabalho de CPU e não substitui RAM física.
- **OOM (Out of Memory):** quando o kernel não consegue satisfazer uma alocação de memória, pode encerrar um processo. Contagem de OOM por si só não mede FPS; compare início e fim da sessão.
- **Modo foco:** interrompe o frontend durante lançamentos elegíveis para disponibilizar memória ao jogo; restaura o menu ao sair. Não reinicia Linux e não deve desativar serviços essenciais.
- **Diagnóstico:** exibe RAM, swap, temperatura, OOM e espaço nos cartões. Informações instantâneas são diferentes de um benchmark de gameplay.
- **Logs:** detalham as etapas e falhas; exportação permite análise, importação de texto não executa arquivos. Remova informações privadas antes de compartilhar.
- **Tema / Idioma:** alteram a apresentação e a linguagem, não a configuração de montagem e desempenho.
- **Transferir saves:** operação separada e explicitamente selecionada; backups e compatibilidade entre emuladores continuam necessários.

### Próximos passos

Medir áudio do N64 com alteração de latência por jogo; avaliar RetroArch ARM64 com Vulkan em ambiente isolado, sem substituir o atual; validar save move e exportação de logs; finalizar documentação de instalação e capturas reais do Manager sem informações pessoais. A preparação do Minecraft PE não equivale a gameplay validado. A sensibilidade do analógico permanece em aberto. Não serão incluídos ROMs, BIOS, firmware, APKs, binários de ports ou dados proprietários.

## English

The project progressed from a non-working dual-card configuration to a working factory-firmware baseline, persistent compressed swap, a selective game focus mechanism, and a graphical library manager. The automatic focus first-launch regression was addressed and the player subsequently confirmed first-launch success for N64 and Battlefront. Stability outside the tested sessions remains unproven.

The manager supports bidirectional copy/move, multi-selection, SHA-256 verification, trash/restore/permanent removal, independent save operations, progress indicators, language and themes, and read-only diagnostics/log functions. Physical test evidence covers core file operations and one TF1→TF2 save copy; save move, loading the transferred save in an emulator, and independent log export validation remain pending. A completed copy does not establish game compatibility. Make verified backups before any destructive operation.

Pirry's isolated test stopped correctly when stock ARM64 RetroArch reported no Vulkan video driver support. Dark Souls' beta port ignored the requested 20 FPS cap and a later run ended with a kernel OOM kill. The title was removed from the card at the player's request; saves were backed up. Outbreak's single expected disk file exceeds FAT32's maximum file size even when overall free space is sufficient; the original multipart installation method is still under investigation. Minetest was removed after unsuccessful gameplay tests. Minecraft PE gameplay is unverified.

See [incident register](incidents.md), [test protocol](test-protocol.md), and [measurements](../benchmarks/measurements.csv) for test scope and caveats. Corvino Lab is an AI-assisted engineering portfolio by Shadow (ShadCorvino). MIT license applies to original project code only. Third-party projects retain their respective licenses, and no copyrighted game data or private logs are distributed.
