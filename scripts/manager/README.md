# Corvino Manager v0.6 RC for R36S / ArkOS4Clone

Copyright (c) 2026 Shadow (ShadCorvino) • [MIT license](LICENSE).

A compact, native SDL2 interface to manage game files across two microSD cards. It is a source release, not a universal installer. No ROMs, game data, BIOS, third-party emulator binaries, or personal logs are included.

## Português

### Funcionalidades
- Copiar, mover, enviar para lixeira, excluir permanentemente e restaurar jogos.
- Gerenciar saves reconhecidos de associação exclusiva: copiar/mover jogo + saves ou somente saves; saves compartilhados, VMU, BIOS, pastas especiais e Ports não são suportados. Estados de save dependem do mesmo emulador/core.
- Tema ao vivo (Corvino Purple, Cyber Neon, Dark Red, High Contrast); sete idiomas: português, inglês, espanhol, italiano, russo, francês e vietnamita; ordenação por nome, tamanho e data de modificação dos arquivos (não é a última vez jogada).
- Ferramentas do sistema: diagnóstico somente leitura, visualização de logs em texto e exportação explicitamente confirmada para pasta fixa no TF2. Não modifica modo Foco, drivers ou boot.
- **Extrair arquivos:** navegue no TF1 ou TF2 por pasta, veja nome, formato, tamanho e suporte; escolha o destino. ZIP e TAR (incluindo .tar.gz/.tgz) são extraídos; RAR/7z e conjuntos multipart são detectados e mostrados, mas a extração é bloqueada quando não há parser seguro. Nenhuma dependência é instalada automaticamente.
- Inventário sob demanda, barra de progresso real ou indeterminada, prévia, verificações e logs locais. Nenhum temporizador fecha o menu por inatividade.

### Controles
A entra/seleciona/continua; X continua na lista de seleção (não pula a revisão); B volta/cancela; START confirma apenas na última tela; SELECT sai quando seguro. Na lista de jogos, seta direita abre ordenação. Durante gravação crítica, não desligue o console, nem retire o cartão. Lixeira conserva espaço ocupado; exclusão permanente não pode ser desfeita.

### Instalação e uso seguro

Requisitos: Linux, Python 3, SDL2 (libSDL2-2.0.so.0). A interface não depende de pygame ou SDL_ttf. Pillow/DejaVu são necessários apenas para reconstruir assets. Não execute pacotes de terceiros como root. Este repositório distribui fontes; não configura DualSD, não altera partições, não instala boot, e não fornece um instalador universal.

**Demonstração sem cartões:** na pasta dos fontes:

```sh
python3 manager_native.py
```

A demonstração padrão é uma simulação e usa as telas legadas de visualização; não grava cartões. Para visualizar o fluxo integrado sem hardware:

```sh
SDL_VIDEODRIVER=dummy python3 render_fixture.py
```

O modo real é bloqueado por padrão e exige duas flags explícitas, além das verificações de montagem no código. **Não use o modo real em outro console sem validação do ambiente e backup completo.** O guard foi escrito para a configuração Corvino DualSD específica: TF1 /mnt/corvino-tf1, fonte /dev/mmcblk1p3 somente leitura; TF2 /roms, fonte /dev/mmcblk2p1 gravável; serviço corvino-dualsd ativo. Não há fallback por letra de drive ou substituição arbitrária. Não instale em um sistema diferente alterando esses valores sem revisar toda a montagem. O lançamento real deve ser supervisionado pelo responsável pelo dispositivo; evite rodar jogos ou outros utilitários concorrentes. O código contém o opt-in `--real --allow-writes` apenas para a configuração validada; não há instalador automático nesta publicação.

Configurações (idioma/tema) são salvas exclusivamente por escolha explícita em `TF2/ports/Corvino/logs/manager-settings.json`. Nenhuma gravação de configuração ocorre ao abrir o menu. Os logs técnicos ficam nesse diretório; exportações confirmadas ficam em `TF2/ports/Corvino/logs/exports/<id>/`. O visor de logs não interpreta nem executa conteúdo.

### Como extrair arquivos (v0.6 RC)

No menu inicial, escolha **Extrair arquivos**. Use **Buscar por pastas** ou **Listar arquivos compactados**, em TF1, TF2 ou ambos. Selecione o arquivo; A entra em pastas e abre o arquivo. Escolha o cartão/pasta de destino; X continua usando a pasta atual. Confira tamanho, espaço e conteúdos; A avança para revisão, Continuar + A arma a confirmação, e apenas START inicia a escrita.

No novo menu, escolha **Nova pasta (recomendado)** ou **Extrair aqui**. A nova pasta cria uma pasta `<nome>-extracted` no destino escolhido, sem substituir arquivos. A opção direta não mescla pastas nem sobrescreve arquivos, e precisa de espaço para estágio e publicação simultâneos. A origem permanece intacta. Se ocorrer interrupção, a pasta parcial marcada `.corvino-incomplete` é preservada; na extração direta, o estágio e manifesto persistente permitem inspeção e bloqueiam novas tentativas no destino afetado. Nenhuma exclusão automática após perda de energia. Não ligue jogos nem desconecte o cartão durante o trabalho. ZIP armazenado/deflate, TAR e TAR.GZ/TGZ são suportados pelo Python padrão; arquivos protegidos por senha, links, caminhos inseguros/absolutos, colisões de nomes, formatos não reconhecidos e arquivos acima do limite FAT32 são recusados. RAR, 7z e partes numeradas aparecem com estado de suporte; a versão atual não fornece descompactador para esses formatos e não junta partes automaticamente. Consulte [ARCHIVES.md](ARCHIVES.md).

### Interface e idiomas

Menu esquerdo: Copiar, Mover, Excluir (vermelho), Restaurar, Extrair arquivos. À direita: Gerenciar saves, Configurações e Buscar arquivos. Cores por tema, destaque do foco e atribuição textual ao projeto. Apoio voluntário pelo [GitHub Sponsors](https://github.com/sponsors/ShadCorvino); sem integração de pagamentos no aplicativo.

Idiomas: Português (pt), English (en), Español (es), Italiano (it), Русский (ru), Français (fr), Tiếng Việt (vi). Alteração imediata e persistente por escolha explícita. Teclado russo cirílico/latino; busca insensível a maiúsculas e acentos, inclusive Đ/đ. Consulte [IDIOMAS.md](IDIOMAS.md).

### Busca por arquivos

No menu inicial, escolha Buscar arquivos. Filtre cartão, tipo (jogo, save, compactado, outros, possíveis ports) e plataforma com ←/→; A e ←/→ alternam filtros; Y procura novas plataformas. Pesquisar abre o teclado virtual; setas e A digitam, X aplica, B volta. Nome parcial, acentos ignorados; deixe em branco para listar itens filtrados. A abre detalhes/caminho e, para compactados, abre o extrator. Atualizar índice relê os cartões; o cache não lê disco a cada tecla. A busca por nome não identifica dependências nem habilita mover bibliotecas/Ports desconhecidos. A mensagem lista parcial pode indicar limites, pastas protegidas ou erro de leitura; não certifica integridade do cartão.

### Validação e limitações

101/101 testes sintéticos aprovados: 94 anteriores e 7 novos. **Em 29/12/2026, o mantenedor abriu e testou o v0.6 RC no próprio R36S clone V20 e relatou não ter observado erros até então, autorizando a publicação. Ainda exige validação física independente e evidência por operação, inclusive extração direta, movimentação de saves e exportação de logs.** Não se declara suporte universal. Uma simulação bem-sucedida não garante proteção contra perda abrupta de energia, falhas de mídia ou alterações concorrentes. Consulte [TESTING.md](TESTING.md).

O autor não fornece garantia de funcionamento em outros consoles. Faça backups, leia todos os avisos e use por sua conta e risco, nos limites da licença MIT e de direitos legais aplicáveis. O programa não contém nem concede direitos sobre jogos.

## English

### Features and controls
Copy, move, trash, permanently delete and restore supported game groups. Manage recognized game-specific saves (game + saves, or saves only); shared memory cards/VMU, BIOS, special folders and Ports are excluded. Save-state compatibility depends on the emulator/core. Four live themes, seven languages, sorting by name, size or on-disk modification dates (not play history). Read-only diagnostics, inert text log viewer and explicitly confirmed export. No boot, driver or Focus-mode changes. **Archive browser:** dedicated home menu, browse folders or scan selected cards; filename, format, size and support status. Choose a new folder or direct extraction (no merge/overwrite, extra staging space). **Find files:** on-demand cached filename search, card/type/platform filters, controller keyboard, discovery of unknown library folders (generic files only), possible Ports launchers. No automatic transfer support for unknown libraries. ZIP/TAR/TAR.GZ/TGZ use the Python standard library. RAR/7z/multipart sets are detected, but extraction is unavailable in the current build; no dependencies are installed or fetched automatically.

A enters/selects/continues; X quickly continues the marked selection, without bypassing review; B goes back/cancels; START confirms only at the final screen; SELECT exits when safe. Right arrow opens sorting. Trash does not free space. Permanent deletion cannot be undone. In the home menu → Extract archives, choose Browse folders or List archives, then source, archive, destination card and folder. The old Settings shortcut remains available for new-folder extraction. X selects the current destination folder; review contents and free space, then final START. A new `<name>-extracted` folder is reserved exclusively; archives are never overwritten or deleted. Partial output has a `.corvino-incomplete` marker. Direct extraction also keeps a durable manifest before publication and blocks overlapping retries; no automatic deletion after unexpected shutdown. See [ARCHIVES.md](ARCHIVES.md).

### Localization and feedback

See [IDIOMAS.md](IDIOMAS.md) for seven locale codes, native names, keyboard layouts and accent-insensitive search. Five color-accented actions on the left and compact save/settings/search on the right. A / left-right cycle search filters; Y explicitly scans for new platforms. Project attribution is text only; optional support via [GitHub Sponsors](https://github.com/sponsors/ShadCorvino), with no in-app donation payment integration.

### Safe setup
Linux, Python 3 and SDL2 are required at runtime; Pillow/DejaVu are build-only. Run `python3 manager_native.py` for the safe simulated preview (legacy demonstration screens). For the integrated synthetic test renderer: `SDL_VIDEODRIVER=dummy python3 render_fixture.py`.

The real mode is opt-in and guarded by both `--real --allow-writes`. It is intended exclusively for the reviewed Corvino DualSD layout on the tested clone: read-only TF1 at /mnt/corvino-tf1, device /dev/mmcblk1p3; writable TF2 at /roms, device /dev/mmcblk2p1; active corvino-dualsd service. Do not enable it on an unverified device or before making backups. This source release intentionally has no automatic universal installer; it does not repartition cards, edit boot, install drivers or configure DualSD.

Settings are written only after explicit selection to `TF2/ports/Corvino/logs/manager-settings.json`. Logs remain local; confirmed exports are copied to `TF2/ports/Corvino/logs/exports/<id>/`, preserving originals. No log content is executed. Do not remove a card or power off during critical writes.

### Verified scope
101/101 synthetic tests passed: 94 prior tests and 7 new cases. **On 2026-12-29 the maintainer opened and tested v0.6 RC on his own R36S V20 clone and reported no errors observed so far, approving publication. Independent physical validation and operation-specific evidence remain pending.** See [TESTING.md](TESTING.md). Power failures, unstable storage and concurrent changes remain risks.

Original raven emblem and project code: MIT. The pre-rendered glyph atlas is derived from DejaVu under its separate license ([assets/FONT-LICENSE.txt](assets/FONT-LICENSE.txt)). No games, BIOS, proprietary assets, third-party executable binaries or raw device logs are distributed.
