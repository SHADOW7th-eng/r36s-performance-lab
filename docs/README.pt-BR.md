# Laboratório R36S: desempenho e compatibilidade

Projeto de Linux embarcado voltado à gestão de armazenamento em portáteis retrô, diagnóstico reproduzível e alterações reversíveis.

**Código experimental, não é um instalador universal.** Faça backups dos cartões e dos saves antes de qualquer alteração. Variantes de hardware e firmware podem se comportar de maneira diferente. O software é fornecido no estado em que se encontra, conforme a [licença MIT](../LICENSE).

## Corvino Manager v0.6 RC

[Código-fonte e instruções](../scripts/manager/README.md) · [Extrator](../scripts/manager/ARCHIVES.md) · [Patch e rollback](../scripts/manager/PATCH.md) · [Validação](../scripts/manager/TESTING.md) · [Idiomas](../scripts/manager/IDIOMAS.md)

- Copiar/mover jogos e saves compatíveis, lixeira e restauração.
- Menu inicial reorganizado com cores por ação; ações compactas de saves/configurações/busca, A / ← → alterna filtros e Y procura plataformas.
- Sete idiomas persistentes: português, inglês, espanhol, italiano, russo, francês e vietnamita; teclado cirílico e busca sem acentos.
- Menu de extração próprio, navegação por pastas ou listagem automática.
- Busca por nome, teclado virtual e filtros de cartão, plataforma e tipo.
- ZIP/TAR/TAR.GZ/TGZ: extrair em pasta nova ou diretamente no destino, sem sobrescrita automática. RAR/7z/multipart são identificados, mas não extraídos nesta versão.
- Logs, verificação, marcadores persistentes e proteção conservadora contra interrupções.

**101/101 testes sintéticos aprovados**, além de uma matriz independente de stress. A validação física do v0.6 RC permanece pendente. Resultados de simulação não garantem desempenho no console.

![Menu inicial simulado v0.6 RC](images/manager-v06-pt-home.png)

[Prévias simuladas](interface-preview.md)

A publicação contém código, testes e documentação. Não distribui ROMs, dados de jogos, BIOS ou logs pessoais; não instala firmware, configura DualSD nem ativa o modo Foco. Preserve os backups e valide seu ambiente antes de usar o modo real.

Copyright (c) 2026 Shadow (ShadCorvino).
