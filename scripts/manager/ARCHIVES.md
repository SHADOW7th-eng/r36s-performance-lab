# Generic archive manager / Gerenciador genérico de arquivos compactados

## Supported formats / formatos
| Formato | Descoberta | Extração |
|---|---|---|
| ZIP armazenado ou deflate | Sim | Sim |
| TAR | Sim | Sim |
| TAR.GZ / TGZ | Sim | Sim |
| RAR | Sim | Descompactador indisponível |
| 7z | Sim | Descompactador indisponível |
| Conjuntos multipart (.001, .partNN.rar, .zNN, .rNN) | Sim | Não; nenhuma junção automática |

Use the home menu to browse folders or list archives on either/both cards. Discovery is name-based and happens only on request; the search index is cached in memory, capped at 120,000 visited entries, 50,000 indexed files and 16 MiB of indexed paths. Protected/ambiguous names and nested mounts are skipped. Partial results may reflect those exclusions. A listed name is not proof of valid archive content; preflight parses and verifies it. RAR and 7z require a future safe decoder, with file types, sizes and paths independently validated before output; this version does not install utilities or invoke an unchecked extractor. Multipart pieces are listed but never joined or assumed to belong to one valid package. No archive member is executed.

## Segurança
- O backend só usa os cartões validados pelo guard existente. Nenhum caminho arbitrário digitado, montagem nova, link simbólico, pasta interna do Manager ou submontagem inesperada.
- Preflight vincula o plano de extração ao arquivo e seu conteúdo, verifica tamanho, tipos e caminhos, colisões (inclusive maiúsculas/minúsculas), proteção por senha, destino existente e limite de tamanho de arquivo FAT32. Limites adicionais de profundidade, número de entradas, tamanho lógico e metadados reduzem risco de arquivos abusivos. Se o tipo de sistema de arquivos não puder ser confirmado com segurança, aplica o limite mais conservador.
- Confirmação explícita START após revisão; antes da gravação B/SELECT podem cancelar. Uma vez iniciada a gravação crítica, não interromper; o guard restaura a proteção de TF1. Progresso medido em bytes/arquivos quando mensurável.
- A pasta `<nome>-extracted` é criada exclusivamente. Todos os arquivos novos são criados sem sobrescrever; hash/readback e sincronização antes de retirar marcador `.corvino-incomplete`. Em falha, originais permanecem e pasta parcial marcada é preservada para inspeção. Não é rollback total de energia abrupta; não é backup.
- Logs locais no TF2, informações técnicas preservadas para diagnóstico. Nunca publicar logs de usuário sem autorização.

## Validation / validação
Use `python3 -m unittest -v test_manager_archive test_manager_archive_ui` (Windows: the test harness stubs only os.sync when absent). These are synthetic archives. The v0.4 source tests were synthetic; one later independent physical ZIP validation is recorded below. No v0.5 hardware test has been completed. Keep the prior tested Manager operational and versioned backup before deploying this candidate.

## Known hardware limitation / Limite conhecido no hardware
TF1 is mounted read-only and the write guard remounts it for destination operations. Extracting from TF1 back onto TF1 may fail safely when the open source prevents that remount. Until the v0.5 fix is physically verified, use TF2 -> TF1, TF1 -> TF2, or TF2 -> TF2. No same-card TF1 hardware support is claimed.
No TF1, a montagem somente leitura precisa ser refeita para gravar. Extrair do TF1 para o proprio TF1 pode falhar sem alterar a origem; use destinos entre os cartoes ou TF2 -> TF2 ate validar/corrigir.

## Direct extraction / extrair aqui (v0.5 RC)

O destino escolhido não será mesclado com arquivos ou diretórios já existentes. A opção exige espaço para duas cópias durante a operação e verifica os nomes novamente antes de publicar. O estágio único (".corvino-archive-stage-<id>") contém marcador ".corvino-incomplete" e, antes de publicar, um manifesto ".corvino-transaction.json" com origem, destino, inventário e SHA-256. A gravação e sincronização do manifesto precedem a publicação. O log do TF2 registra o início e cada etapa. A verificação de saída compara o SHA-256. Só após confirmação e sincronização o estágio é limpo. Em erro capturado, somente entradas criadas pelo processo e com mesma identidade são removidas. Em falta de energia, **não é possível garantir rollback automático**: o estágio/manifesto permanece e a mesma pasta ou uma descendente não aceita nova extração enquanto houver marca pendente. Não remova nem reutilize o estágio automaticamente. Faça backup, consulte logs e compare o manifesto com os arquivos sem escrever; só depois de revisão humana decida como recuperar. O guard não transforma FAT em sistema transacional e não impede corrupção física da mídia.

The direct mode reserves temporary space, forbids merges, uses exclusive publication, and keeps a synced recovery journal before publishing. An abrupt process-exit test verifies the journal and retry blocking in a fixture. It cannot prove hardware-level power failure durability. Unknown archives are never executed.

## Hardware status
v0.4 successfully extracted one synthetic ZIP TF2 → TF1 on the user's console, with independent content hash readback and original unchanged. The v0.5 RC has only synthetic verification so far. A source descriptor is now closed before remounting a TF1 destination; the test verifies this boundary, not actual same-card TF1 hardware behavior.
