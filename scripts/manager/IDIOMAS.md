# Idiomas / Languages — v0.6 RC

| Code | Native name | Language |
|---|---|---|
| pt | Português | Portuguese (Brazil) |
| en | English | English |
| es | Español | Spanish |
| it | Italiano | Italian |
| ru | Русский | Russian |
| fr | Français | French |
| vi | Tiếng Việt | Vietnamese |

**PT-BR:** Configurações → Idioma. A alternância é aplicada na interface imediatamente e salva no perfil do TF2 por escolha explícita. Nomes de arquivo, caminhos, rótulos de emulador e logs técnicos continuam originais. Não são traduzidos os nomes informados por terceiros.

Busca: setas + A digitam; X consulta o índice em memória; B volta; SELECT sai quando seguro. Em russo, o teclado virtual contém o alfabeto cirílico incluindo Ё e Й e permite alternar para ABC (e retornar por АБВ). Em português/espanhol/italiano/francês/vietnamita, o teclado usa letras latinas sem acentos, mas a pesquisa normaliza Unicode, ignora maiúsculas/acentos e trata Đ/đ como D/d. Isso não modifica o nome real do arquivo. Não é teclado de edição de arquivos.

**English:** Settings → Language. Changing the language takes effect immediately and is persisted to the TF2 profile only on explicit choice. File names, paths, emulator names, third-party text and technical logs remain original. Russian includes a full Cyrillic keyboard with a Latin toggle. The query is case- and accent-insensitive, including Vietnamese Đ/đ; type unaccented Latin text to find accented names. This is a search keyboard, not a general file-name editor.

Five new dictionaries cover all base translation keys and structured dynamic caption templates; the bundled original DejaVu bitmap atlas grows to 1024×1024 to include required Cyrillic, Vietnamese and French glyphs. It remains self-contained; no network or translation dependencies. Unknown scripts in user file names may still display replacement glyphs. Locale code selection is not a claim of country popularity or device sales.

Validation: seven locale persistence, key/template/glyph coverage, Russian/Latin keyboard toggle, Vietnamese accent-insensitive search, controller navigation and home colors were verified in synthetic tests. Native SDL dummy screenshots at 640×480 simulate the console. Physical display/controls and all new v0.6 functionality remain to be validated on target hardware.
