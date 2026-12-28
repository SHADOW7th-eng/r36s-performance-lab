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

Discovery is based on names in the selected directory, not a startup scan. A listed name is not proof of valid archive content; preflight parses and verifies it. RAR and 7z require a future safe decoder, with file types, sizes and paths independently validated before output; this version does not install utilities or invoke an unchecked extractor. Multipart pieces are listed but never joined or assumed to belong to one valid package. No archive member is executed.

## Segurança
- O backend só usa os cartões validados pelo guard existente. Nenhum caminho arbitrário digitado, montagem nova, link simbólico, pasta interna do Manager ou submontagem inesperada.
- Preflight vincula o plano de extração ao arquivo e seu conteúdo, verifica tamanho, tipos e caminhos, colisões (inclusive maiúsculas/minúsculas), proteção por senha, destino existente e limite de tamanho de arquivo FAT32. Limites adicionais de profundidade, número de entradas, tamanho lógico e metadados reduzem risco de arquivos abusivos. Se o tipo de sistema de arquivos não puder ser confirmado com segurança, aplica o limite mais conservador.
- Confirmação explícita START após revisão; antes da gravação B/SELECT podem cancelar. Uma vez iniciada a gravação crítica, não interromper; o guard restaura a proteção de TF1. Progresso medido em bytes/arquivos quando mensurável.
- A pasta `<nome>-extracted` é criada exclusivamente. Todos os arquivos novos são criados sem sobrescrever; hash/readback e sincronização antes de retirar marcador `.corvino-incomplete`. Em falha, originais permanecem e pasta parcial marcada é preservada para inspeção. Não é rollback total de energia abrupta; não é backup.
- Logs locais no TF2, informações técnicas preservadas para diagnóstico. Nunca publicar logs de usuário sem autorização.

## Validation / validação
Use `python3 -m unittest -v test_manager_archive test_manager_archive_ui` (Windows: the test harness stubs only os.sync when absent). These are synthetic archives. No actual console filesystem, hardware-specific SDL rendering, physical input, card write or game package has been validated with v0.4. Keep the prior tested Manager operational and versioned backup before deploying this candidate.

## Known hardware limitation / Limite conhecido no hardware
TF1 is mounted read-only and the write guard remounts it for destination operations. Extracting from TF1 back onto TF1 may fail safely when the open source prevents that remount. Until verified/fixed, use TF2 -> TF1, TF1 -> TF2, or TF2 -> TF2. No same-card TF1 hardware support is claimed.
No TF1, a montagem somente leitura precisa ser refeita para gravar. Extrair do TF1 para o proprio TF1 pode falhar sem alterar a origem; use destinos entre os cartoes ou TF2 -> TF2 ate validar/corrigir.
