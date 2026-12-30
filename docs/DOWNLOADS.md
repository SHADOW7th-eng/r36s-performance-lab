# Downloads, instalação e ferramentas / Downloads, installation and tools

**Português** | [English](#english)

## Português

### Candidatos de pesquisa adicionais / Additional research candidates

[**Foco, DualSD e zram — código e guias PT/EN**](https://github.com/ShadCorvino/r36s-performance-lab/tree/system-tools-candidates/scripts/system-candidates) · [Source snapshot ZIP](https://github.com/ShadCorvino/r36s-performance-lab/archive/8749a158d8f8334f357d1ab8223b6f3436bcb111.zip). 56/56 testes sintéticos; novos candidatos somente leitura, sem instalador/ativação real. Não substituem os scripts anteriores. New read-only candidates, not the original hardware-tested installers. Real hardware activation remains blocked pending review.


[⬇️ Baixar atualizador v0.6 RC](https://github.com/ShadCorvino/r36s-performance-lab/releases/download/v0.6-rc/CORVINO_Manager_Atualizar_v06.sh) · [Release e notas](https://github.com/ShadCorvino/r36s-performance-lab/releases/tag/v0.6-rc) · [Baixar código-fonte ZIP](https://github.com/ShadCorvino/r36s-performance-lab/archive/refs/tags/v0.6-rc.zip)

> **Atenção:** o atualizador é apenas para a instalação Corvino v0.5 RC exata no layout DualSD testado. Não é firmware, não instala o Corvino do zero e não permite adaptar partições automaticamente. Faça backup integral e verificado dos cartões e saves antes de usar. Se você tem outro modelo ou não sabe sua configuração, use somente a prévia simulada.

### Qual ferramenta serve para quê?

| Ferramenta | Para que serve | Disponibilidade |
|---|---|---|
| Corvino Manager v0.6 RC | Gerenciar jogos, saves e arquivos em dois cartões, com interface em sete idiomas | [Atualizador pronto](https://github.com/ShadCorvino/r36s-performance-lab/releases/download/v0.6-rc/CORVINO_Manager_Atualizar_v06.sh) para v0.5 RC compatível; código aberto |
| Busca e extrator | Encontrar arquivos por nome, plataforma e tipo; descompactar ZIP, TAR, TAR.GZ/TGZ | Integrados ao Manager; RAR, 7z e multipart apenas listados |
| Diagnóstico e logs | Ler memória, montagem, espaço e evidências de instalação; visualizar/exportar logs por confirmação | Integrados ao Manager; não altera o sistema |
| Menu nativo Corvino | Reúne atalhos de manutenção no Options do ArkOS | [Código publicado](../scripts/install-native-menu.sh), testado no clone do mantenedor; depende dos scripts anteriores e não é autônomo |
| Corvino Transfer v3 | Implementação anterior de transferência de jogos, preservação e verificação | [Código e testes](../scripts/transfer/README.md); legado, prefira Manager |
| DualSD | Mantém as duas bibliotecas acessíveis, com permissões corretas, após reiniciar | [Resultados verificados](dualsd-focus.md); instalador e reversão em recuperação/revisão |
| Modo Foco | Libera memória ocupada pelo EmulationStation durante jogo elegível; restaura menu ao sair | [Resultados verificados](dualsd-focus.md); instalador e reversão em recuperação/revisão |
| zram | Swap comprimida em RAM, reduz pressão de memória; não adiciona RAM física | [Estado testado](dualsd-focus.md); configuração original em recuperação/revisão |

### Atualizar da v0.5 RC

1. Confirme que a instalação atual é exatamente a Corvino v0.5 RC, com launcher existente, Python 3, SDL2, serviço `corvino-dualsd.service` ativo e permissões já configuradas. TF1 ROMs: `/mnt/corvino-tf1`, `/dev/mmcblk1p3` somente leitura. TF2 ROMs: `/roms`, `/dev/mmcblk2p1` gravável. Se algo for diferente, pare.
2. Faça backup integral dos dois cartões e saves, feche o Manager, desligue normalmente e retire o TF2.
3. Baixe **CORVINO_Manager_Atualizar_v06.sh** (526.243 bytes). Confira o SHA-256:

   ```text
   aa1f592445069fa4d8ab171790fd813bc7cfc1050711794fa5c125d29788f0d9
   ```

   Windows PowerShell, na pasta do download:
   ```powershell
   Get-FileHash .\CORVINO_Manager_Atualizar_v06.sh -Algorithm SHA256
   ```
   Linux:
   ```sh
   sha256sum CORVINO_Manager_Atualizar_v06.sh
   ```

4. Copie o arquivo para a pasta `ports` da partição ROMs do TF2; não para a partição de boot ou do Linux. Ejete/desmonte o cartão com segurança.
5. Recoloque o TF2, ligue o console e em Ports, selecione **CORVINO_Manager_Atualizar_v06**. Aguarde a verificação e abertura do Manager. Não desligue durante gravação.
6. Confira **v0.6 RC** no rodapé. SELECT sai. Reabra pelo menu Configurações (Options) → Corvino → Corvino Manager.
7. Preserve o backup `.manager-before-v06-*` em `ports/Corvino`. O log do atualizador fica em `ports/Corvino/logs/manager-v06-update-*.log`. Erro, arquivo zerado ou ambiente incompatível? Pare. Confira o tamanho/hash, preserve backups e logs, não force montagem, permissões ou instalação. [Procedimento de atualização e retorno](../scripts/manager/PATCH.md).

### Instalação nova / conhecer a interface sem alterar cartões

O instalador inicial e a instalação/reversão do DualSD e Foco ainda não são distribuídos como pacote autônomo. Não execute o atualizador em outro firmware ou layout. Para experimentar o código sem gravar cartões, baixe o [ZIP de fontes](https://github.com/ShadCorvino/r36s-performance-lab/archive/refs/tags/v0.6-rc.zip), extraia no computador Linux com Python 3 e SDL2 e veja a seção **Demonstração sem cartões** do [Manager](../scripts/manager/README.md). O modo de simulação é o padrão. A versão real é protegida por pré-condições explícitas e não deve ser forçada em um dispositivo desconhecido.

### Como usar o Manager

- **Copiar:** mantém o original e verifica a cópia.
- **Mover:** copia, verifica e só então remove a origem em operações suportadas.
- **Excluir:** permite lixeira (não libera espaço) ou exclusão permanente após confirmação; esta não é reversível.
- **Restaurar:** recupera itens reconhecidos da lixeira, sem sobrescrever.
- **Gerenciar saves:** jogos e saves identificados de associação exclusiva; backups recomendados. Saves compartilhados, VMU, BIOS e Ports não suportados. Save states requerem emulador/core compatível.
- **Buscar arquivos:** teclado virtual, nome parcial, filtros por plataforma, tipo e cartão. Busca não concede permissão para alterar arquivos não suportados.
- **Extrair arquivos:** selecione o compactado, destino e modo (pasta nova ou extrair aqui); revise e confirme no START. Sem sobrescrita ou mescla. O original é preservado. RAR/7z/multipart são detectados, mas não extraídos.
- **Configurações:** tema, sete idiomas (PT/EN/ES/IT/RU/FR/VI), informações e diagnóstico. ZRAM é swap comprimida, não RAM física adicional; OOM significa falta de memória, quando o sistema pode encerrar processos. O Manager não modifica zram, OOM, drivers, boot, DualSD ou modo foco. Os relatórios ficam locais; exportação manual confirmada.

**Controles:** A entra/seleciona; B volta/cancela; X continua seleção; START confirma na última etapa; SELECT sai quando seguro. Na busca, A ou setas alternam filtro; Y atualiza descoberta de plataformas.

### Comunidade

Queremos evoluir o projeto a partir de testes reais e sugestões. Envie bugs, ideias, traduções e resultados em [Issues](https://github.com/ShadCorvino/r36s-performance-lab/issues). Informe placa/modelo, firmware, versão, passos para reproduzir, resultado esperado/observado e logs revisados. Remova credenciais, nomes pessoais, caminhos privados, dados de jogos e saves. Não há garantia de suporte individual, prazos ou compatibilidade. [Apoio voluntário](https://github.com/sponsors/ShadCorvino) mantém o projeto aberto.

---

## English

[⬇️ Download v0.6 RC updater](https://github.com/ShadCorvino/r36s-performance-lab/releases/download/v0.6-rc/CORVINO_Manager_Atualizar_v06.sh) · [Release notes](https://github.com/ShadCorvino/r36s-performance-lab/releases/tag/v0.6-rc) · [Source ZIP](https://github.com/ShadCorvino/r36s-performance-lab/archive/refs/tags/v0.6-rc.zip)

**Only for the exact compatible Corvino Manager v0.5 RC installation on the reviewed R36S V20 clone.** This is not a universal installer, firmware or fresh-install package. Back up both cards and saves. Check Python 3/SDL2, existing launcher, active Corvino DualSD service, TF1 ROMs read-only at /mnt/corvino-tf1 from /dev/mmcblk1p3 and TF2 ROMs writable at /roms from /dev/mmcblk2p1. Do not force the updater on a different device.

### What each tool does

| Tool | Purpose and status |
|---|---|
| Manager | Copy, move, trash, permanently delete, restore and manage supported game-specific saves. Download above; exact compatible v0.5 RC only. |
| Find / Extract | Cached filename, card, platform and type filters; safe ZIP/TAR/TAR.GZ/TGZ extraction. RAR/7z/multipart detection only. |
| Diagnostics / logs | Read-only system evidence and explicitly confirmed local export. No system configuration change. |
| Native Options menu | [Reviewed source](../scripts/install-native-menu.sh) creates Corvino shortcuts; requires the existing custom environment and maintenance scripts. Not standalone. |
| Transfer v3 | [Legacy source](../scripts/transfer/README.md) and tests; use Manager for supported operations. |
| DualSD | Keeps both card libraries accessible after reboot; exact original installer/rollback pending review. |
| Focus | Releases frontend memory during eligible games and restores the menu afterward; original scripts pending recovery/review. |
| zram | Compressed RAM swap; not additional physical RAM. OOM means out of memory; the OS may terminate processes. Configuration installer pending. |

[Verified system results and limitations](dualsd-focus.md).

### Update procedure

1. Make complete verified backups; close Manager, shut down normally, remove TF2.
2. Download the attached updater (526,243 bytes); verify SHA-256 above, e.g. Windows `Get-FileHash .\CORVINO_Manager_Atualizar_v06.sh -Algorithm SHA256` or Linux `sha256sum CORVINO_Manager_Atualizar_v06.sh`.
3. Copy to TF2's ROMs partition under ports; safely eject. Insert TF2 and boot.
4. In Ports run CORVINO_Manager_Atualizar_v06; wait for verification. Do not power off or remove cards mid-write.
5. Check the v0.6 RC footer. SELECT exits; reopen via Options → Corvino → Corvino Manager. Preserve the backup and updater log in ports/Corvino. If an error or mismatch occurs, stop; do not alter boot or permissions to force the updater. [Patch and rollback](../scripts/manager/PATCH.md).
6. For a fresh or unknown device, **do not use the updater**. Download the source ZIP and use the simulated preview in the [Manager guide](../scripts/manager/README.md) on compatible Linux with Python 3 and SDL2. A reviewed fresh-install package is not yet available.

A selects; B goes back/cancels; X continues; START confirms at final review; SELECT exits when safe. Trash does not free storage; permanent deletion is irreversible. Archives are never overwritten or automatically deleted. Save-state compatibility depends on emulator/core; shared saves and unsupported Ports are excluded.

### Feedback and support

[Report issues and suggest features](https://github.com/ShadCorvino/r36s-performance-lab/issues) with model/board, firmware, version, reproduction steps and sanitized logs. Contributions and translations welcome. Development will follow community feedback and reproducible evidence, without promising timelines, support or compatibility. [Optional GitHub Sponsors](https://github.com/sponsors/ShadCorvino). MIT, as-is; no game assets, firmware, BIOS, private logs or ROMs included.
