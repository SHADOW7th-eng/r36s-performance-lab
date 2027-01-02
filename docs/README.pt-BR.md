# Laboratório R36S: desempenho e compatibilidade

Projeto de Linux embarcado voltado à gestão de armazenamento em portáteis retrô, diagnóstico reproduzível e alterações reversíveis.

**Código experimental, não é um instalador universal.** Faça backups dos cartões e dos saves antes de qualquer alteração. Variantes de hardware e firmware podem se comportar de maneira diferente. O software é fornecido no estado em que se encontra, conforme a [licença MIT](../LICENSE).

## 🐦‍⬛ Em breve: Corvino Advanced Hub

Um novo frontend offline para o R36S, em desenvolvimento ativo. O protótipo experimental já foi aberto no console do mantenedor, e GTA San Andreas chegou à jogabilidade. A próxima revisão traz:

- Biblioteca unificada do TF1 e TF2, carrossel de capas, categorias por console e busca por nome.
- Aproveitamento de capas e sinopses locais, detecção de arquivos compactados e integração com o Corvino Manager.
- Abertura de jogos por configurações de emuladores validadas e retorno ao jogo selecionado ao fechar.
- Cache descartável, ajustes reversíveis de desempenho, diagnóstico e uma abertura original Corvino.

**Status:** testes privados no hardware; ainda sem pacote público ou data de lançamento. Nem todos os jogos, emuladores e firmwares estão validados. Não serão distribuídos ROMs, BIOS, dados de jogos ou binários proprietários. Feedback da comunidade é bem-vindo!

## ⬇️ Baixe o Corvino Manager v0.6 RC

[**Baixar atualizador (.sh)**](https://github.com/ShadCorvino/r36s-performance-lab/releases/download/v0.6-rc/CORVINO_Manager_Atualizar_v06.sh) · [Notas da versão](https://github.com/ShadCorvino/r36s-performance-lab/releases/tag/v0.6-rc) · [Código-fonte ZIP](https://github.com/ShadCorvino/r36s-performance-lab/archive/refs/tags/v0.6-rc.zip) · [**Tutorial de instalação e funções**](DOWNLOADS.md)

**Apenas atualização de uma instalação v0.5 RC exata e compatível.** Não é uma instalação do zero. Confira o SHA-256 na release e os requisitos no tutorial.

## Corvino Manager v0.6 RC

[Código-fonte e instruções](../scripts/manager/README.md) · [Extrator](../scripts/manager/ARCHIVES.md) · [Patch e rollback](../scripts/manager/PATCH.md) · [Validação](../scripts/manager/TESTING.md) · [Idiomas](../scripts/manager/IDIOMAS.md)

- Copiar/mover jogos e saves compatíveis, lixeira e restauração.
- Menu inicial reorganizado com cores por ação; ações compactas de saves/configurações/busca, A / ← → alterna filtros e Y procura plataformas.
- Sete idiomas persistentes: português, inglês, espanhol, italiano, russo, francês e vietnamita; teclado cirílico e busca sem acentos.
- Menu de extração próprio, navegação por pastas ou listagem automática.
- Busca por nome, teclado virtual e filtros de cartão, plataforma e tipo.
- ZIP/TAR/TAR.GZ/TGZ: extrair em pasta nova ou diretamente no destino, sem sobrescrita automática. RAR/7z/multipart são identificados, mas não extraídos nesta versão.
- Logs, verificação, marcadores persistentes e proteção conservadora contra interrupções.

**101/101 testes sintéticos aprovados**, além de uma matriz independente de stress. Em 29/12/2026, o mantenedor abriu e testou o candidato no próprio R36S clone V20 e relatou não ter observado erros até então. A publicação do v0.6 RC foi autorizada; a validação independente em outros aparelhos e a confirmação individual de operações por logs continuam pendentes. Resultados de simulação não garantem desempenho no console.

![Menu inicial simulado v0.6 RC](images/manager-v06-pt-home.png)

[Prévias simuladas](interface-preview.md)

A publicação contém código, testes e documentação. Não distribui ROMs, dados de jogos, BIOS ou logs pessoais; não instala firmware, configura DualSD nem ativa o modo Foco. Preserve os backups e valide seu ambiente antes de usar o modo real.

Copyright (c) 2026 Shadow (ShadCorvino).

## Resultados confirmados

- **Dual-SD permanente:** as bibliotecas dos dois cartões aparecem após reiniciar. O TF2 passou a ser montado com permissões adequadas ao usuário do sistema, e a gravação de saves e o OldBits funcionaram sem reparo manual.
- **zram persistente:** dispositivo de swap comprimida de 384 MiB, confirmado ativo após reiniciar. O tamanho lógico da swap não equivale a 384 MiB de RAM física extra.
- **Foco manual:** em uma sessão de Star Wars: Battlefront, interromper somente o frontend EmulationStation aumentou a memória disponível em cerca de 174 MiB. O jogo permaneceu jogável durante 542 segundos, sem OOM kill, e retornou ao menu quando o jogador encerrou a sessão.

- **Foco automático:** após corrigir a regressão de primeira execução, o usuário confirmou abertura de primeira no N64 e Battlefront. Ainda não é garantia de desempenho universal.
- **Corvino Manager:** cópia/movimentação nos dois sentidos, lixeira, restauração, exclusão definitiva, interface com idiomas/temas e uma cópia de save foram testados. Exportação de logs e movimentação de saves ainda precisam de comprovação independente por logs.

## Pendências

1. **Foco automático:** verificar estabilidade em sessões mais longas e em outros títulos, sem generalizar o resultado de Battlefront.
2. **Black:** lentidão forte em uma parte do jogo. Verificar modo foco, RAM, áudio, GPU e temperatura; o port está em acesso antecipado e pode ter limitações próprias.
3. **Minetest/Luanti:** retirado após testes de gameplay malsucedidos; uma alternativa mais leve poderá ser investigada.
4. **N64:** corrigir desempenho, áudio e compatibilidade por jogo nos dois cartões, priorizando Rogue Squadron, Battle for Naboo, Shadows of the Empire e preservando Majora's Mask. O teste isolado do Pirry foi interrompido porque RetroArch ARM64 instalado não oferece suporte a Vulkan.

O objetivo não é prometer compatibilidade total. É registrar o que foi medido, preservar as configurações que funcionam e validar cada alteração antes de publicar uma versão estável.

[Marco de engenharia de 28/12](checkpoint-2026-12-28.md) · [Registro técnico de incidentes](incidents.md) · [Protocolo de testes](test-protocol.md)

## Candidatos de ferramentas do sistema

[**Foco, DualSD e zram: fontes e guias**](https://github.com/ShadCorvino/r36s-performance-lab/tree/system-tools-candidates/scripts/system-candidates) · [Baixar ZIP dos fontes](https://github.com/ShadCorvino/r36s-performance-lab/archive/8749a158d8f8334f357d1ab8223b6f3436bcb111.zip)

Reconstruções novas, com 56/56 testes sintéticos aprovados. Entradas públicas somente leitura; não são os instaladores originais e não ativam automaticamente Foco, DualSD ou zram. Validação física e recuperação dos scripts anteriores ainda pendentes. Mantidos em uma branch separada, sem alterar o Manager.

## Apoie o projeto

O código continua aberto e gratuito sob a licença MIT. Se quiser apoiar o desenvolvimento, [GitHub Sponsors](https://github.com/sponsors/ShadCorvino) aceita apoio voluntário. Não há cobrança obrigatória pelo software nem promessa de suporte individual.

Projeto de engenharia assistido por IA com testes reais e registros reproduzíveis. Consulte também o [estado do DualSD e modo foco](dualsd-focus.md).

## Feedback da comunidade

[Envie sugestões, erros e resultados de testes](https://github.com/ShadCorvino/r36s-performance-lab/issues). Informe placa/modelo, firmware, versão e passos para reproduzir. Revise logs para remover dados pessoais e credenciais. A comunidade pode ajudar a definir as próximas melhorias sem promessa de prazo ou compatibilidade.
