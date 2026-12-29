# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Portuguese/English UI-only translations; technical audit messages unchanged."""
import re, unicodedata
class Raw(str):
    """A title, filename, system name or log name must never be translated."""
WORDS={
'GERENCIAR JOGOS':'MANAGE GAMES','Selecione uma operação':'Choose an action',
'COPIAR':'COPY','MOVER':'MOVE','EXCLUIR':'DELETE','RESTAURAR':'RESTORE',
'Duplicar jogos entre cartões':'Copy games between cards','Transferir e liberar espaço':'Move games and free space',
'Lixeira ou exclusão permanente':'Trash or permanent deletion','Recuperar jogos da lixeira':'Recover games from trash',
'Saves protegidos':'Saves protected','Escolha o que deseja alterar':'Choose a setting',
'Selecione o idioma':'Choose your language','Selecionado':'Selected',
'TESTE ISOLADO':'ISOLATED TEST','MODO REAL':'REAL MODE','EM OPERAÇÃO':'WORKING',
'SOMENTE LEITURA':'READ ONLY','GRAVÁVEL':'WRITABLE','Lendo capacidade...':'Reading free space...',
'ESCOLHER DIREÇÃO':'CHOOSE DIRECTION','ESCOLHER CARTÃO':'CHOOSE CARD',
'Origem dos jogos':'Card containing games','Origem da lixeira':'Card containing trash',
'Você poderá conferir os jogos antes de confirmar.':'You can check the games before confirming.',
'BIBLIOTECAS':'LIBRARIES','Nenhuma biblioteca reconhecida neste cartão.':'No supported library found on this card.',
'CONTINUAR':'CONTINUE','Selecione pelo menos um jogo':'Select at least one game',
'Nenhum jogo disponível para esta ação.':'No games available for this action.',
'MODO DE EXCLUSÃO':'DELETE MODE','LIXEIRA':'TRASH','PERMANENTE':'PERMANENT','CANCELAR':'CANCEL',
'Recuperável; NÃO libera espaço':'Recoverable; does NOT free space','Libera espaço; NÃO pode desfazer':'Frees space; CANNOT be undone',
'Voltar à seleção':'Back to selection','Nenhuma transação recuperável encontrada.':'No recoverable games found.',
'A restauração não sobrescreve arquivos.':'Existing files will not be replaced.',
'ARQUIVOS ESCOLHIDOS':'SELECTED FILES','Lixeira: não libera espaço.':'Trash: does not free space.',
'Restaurar arquivos sem sobrescrever.':'Restore without replacing files.',
'Saves ficam no cartão de origem.':'Saves stay on the original card.',
'Saves e configurações ficam no cartão.':'Saves and settings stay on the card.',
'ÚLTIMA CONFIRMAÇÃO':'FINAL CONFIRMATION','CONFIRMAR OPERAÇÃO?':'CONFIRM ACTION?',
'PERMANENTE: sem desfazer!':'PERMANENT: cannot be undone!',
'Lixeira recuperável: não libera espaço.':'Recoverable trash; no space freed.',
'Os originais só serão removidos quando a cópia estiver correta.':'Originals are removed only after the copy is checked.',
'Os originais ficam no cartão de origem.':'Originals stay on the source card.',
'Arquivos existentes não serão substituídos.':'Existing files will not be replaced.',
'Confira os arquivos antes de continuar.':'Check the files before continuing.',
'START PARA CONFIRMAR':'PRESS START TO CONFIRM','B: voltar sem alterar os jogos.':'B: go back without changing games.',
'VOLTAR':'BACK','CANCELANDO...':'CANCELING...','Não desligue o console':'Do not turn off the console',
'Aguarde um momento':'Please wait','Aguarde um momento.':'Please wait.',
'Aguarde, ainda estamos trabalhando...':'Still working, please wait...',
'Não desligue o console até terminar.':'Do not turn off the console until finished.',
'Cancelando, aguarde um momento.':'Canceling, please wait.','B: cancelar enquanto for possível.':'B: cancel while possible.',
'INTERROMPIDO':'STOPPED','OPERAÇÃO CONCLUÍDA':'ACTION COMPLETE','Veja o que aconteceu.':'See what happened.',
'Confira o espaço livre nos cartões.':'Check the free space on your cards.',
'Confira os jogos antes de tentar novamente.':'Check the games before trying again.',
'Nenhum jogo foi alterado nesta tentativa.':'No games were changed in this attempt.',
'Arquivos conferidos com sucesso.':'Files checked successfully.','Arquivos na lixeira; espaço não liberado.':'Files are in trash; no space freed.',
'Atualize a biblioteca após voltar.':'Refresh your game library after returning.',
'Abrir':'Open','Navegar':'Navigate','Sair':'Exit','Voltar':'Back','Escolher':'Choose',
'Selecionar/avançar':'Select/continue','Revisar':'Review','Arquivos':'Files','Continuar':'Continue','Cancelar':'Cancel',
'Confirmar':'Confirm','Menu':'Menu','Selecionar':'Select','Marcar':'Select',
'Lendo cartões...':'Reading cards...','Procurando jogos...':'Finding games...','Carregando jogos...':'Loading games...',
'Verificando arquivos...':'Checking files...','Conferindo arquivos copiados...':'Checking copied files...',
'Copiando arquivos...':'Copying files...','Salvando alterações...':'Saving changes...',
'Finalizando operação...':'Finishing up...','Preparando cartão...':'Preparing card...',
'Preparando movimentação...':'Preparing move...','Removendo arquivos antigos...':'Removing old files...',
'Conferindo arquivos originais...':'Checking original files...',
'Conferindo arquivos do jogo...':'Checking game files...','Preparando exclusão...':'Preparing deletion...',
'Carregando lixeira...':'Loading trash...','Verificando arquivos da lixeira...':'Checking trash files...',
'Restaurando arquivos...':'Restoring files...','Verificando seleção...':'Checking selection...',
'Conferindo seleção...':'Checking selection...','Organizando arquivos...':'Organizing files...',
'Excluindo arquivos...':'Deleting files...','Preparando operação...':'Preparing action...',
'Salvando idioma...':'Saving language...','Conferindo jogos da lixeira...':'Checking games in trash...',
'Processando...':'Working...','A cópia dos jogos foi conferida.':'The game copy has been checked.',
'Arquivo conferido.':'File checked.','Cartão pronto.':'Card ready.',
'Conferindo os arquivos selecionados.':'Checking selected files.',
'Buscando jogos que podem voltar.':'Looking for recoverable games.',
'Conferindo os jogos selecionados.':'Checking selected games.',
'Não desligue':'Do not turn off',
'Não há espaço suficiente no cartão. Libere espaço e tente novamente.':'The card does not have enough free space. Free some space and try again.',
'Já existe um arquivo com esse nome no outro cartão. Ele não será substituído.':'A file with this name already exists on the other card. It will not be replaced.',
'Os arquivos mudaram. Volte e selecione os jogos novamente.':'Files have changed. Go back and select the games again.',
'Não foi possível acessar o cartão. Confira se ele está conectado corretamente.':'Could not access the card. Check that it is connected correctly.',
'Este jogo tem arquivos que precisam ficar juntos ou protegidos. A ação foi interrompida.':'This game has files that must stay together or protected. The action was stopped.',
'Não foi possível acessar os arquivos. Confira o cartão e tente novamente.':'Could not access the files. Check your card and try again.',
'Não foi possível completar esta operação. Confira os jogos e o cartão.':'Could not complete this action. Check your games and card.',
'Não foi possível salvar o idioma. Confira o cartão.':'Could not save the language. Check your card.',
}
def norm(s):return ''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).casefold()
NORMAL={norm(pt):en for pt,en in WORDS.items()}
WORDS.update({
'GERENCIAR SAVES':'MANAGE SAVES','Progresso dos jogos':'Game progress',
'Escolha o que quer transferir':'Choose what to transfer',
'COPIAR JOGO + SAVES':'COPY GAME + SAVES','MOVER JOGO + SAVES':'MOVE GAME + SAVES',
'COPIAR SOMENTE SAVES':'COPY SAVES ONLY','MOVER SOMENTE SAVES':'MOVE SAVES ONLY',
'Somente saves exclusivos e reconhecidos.':'Only recognized, game-specific saves.',
'Saves com nome exato; pastas especiais não incluídas.':'Exact-name saves only; special folders are excluded.',
'Save states precisam do mesmo emulador/core.':'Save states require the same emulator/core.',
'Saves compartilhados (ex.: VMU) ficam onde estão.':'Shared saves (e.g. VMU) stay where they are.',
'Somente saves: o mesmo jogo deve existir no destino.':'Saves only: the same game must exist on the destination card.',
'Nenhum jogo com save exclusivo encontrado.':'No game with a recognized exclusive save found.',
'O tamanho dos saves aparece na próxima tela.':'Save sizes appear on the next screen.',
'Save':'Save','Jogo':'Game','Já existe igual':'Identical file',
'O jogo fica onde está; somente os saves serão transferidos.':'The game stays; only saves are transferred.',
'O jogo e seus saves exclusivos serão transferidos.':'The game and its exclusive saves will be transferred.',
'Arquivos diferentes no destino não serão substituídos.':'Different files on the destination card will not be replaced.',
'Somente saves exclusivos.':'Game-specific saves only.',
'Jogo + saves exclusivos.':'Game + game-specific saves.',
'Originais serão removidos após conferir o destino.':'Originals are removed after checking the destination.',
'Os originais serão mantidos no cartão de origem.':'Originals stay on the source card.',
'O jogo não será movido.':'The game will not be moved.',
'Saves compartilhados não serão alterados.':'Shared saves will not be modified.',
'Saves transferidos e conferidos.':'Saves transferred and checked.',
'Jogo e saves transferidos e conferidos.':'Game and saves transferred and checked.',
'Verificando o jogo...':'Checking the game...',
'Verificando saves...':'Checking saves...',
'Copiando o jogo...':'Copying the game...',
'Copiando saves...':'Copying saves...',
'O mesmo jogo, sem diferenças, deve estar no cartão de destino.':'The identical game must exist on the destination card.',
'Não foi possível associar o save com segurança. Ele não será alterado.':'Could not safely match the save. It will not be modified.',
})
WORDS.update({
'ESCOLHER TEMA':'CHOOSE THEME','A: aplicar e salvar':'A: apply and save',
'Ativo':'Active','Aplicar':'Apply','Ordenar':'Sort','ORDENAR JOGOS':'SORT GAMES',
'As seleções serão mantidas':'Your selections are kept',
'NOME':'NAME','De A a Z':'A to Z','TAMANHO':'SIZE','Maiores primeiro':'Largest first',
'DATA DO ARQUIVO':'FILE DATE','Mais recentemente modificados':'Most recently modified files',
'Data do arquivo não indica a última vez jogada.':'A file date is not the date last played.',
'Datas desconhecidas ficam no final. Não é histórico de jogo.':'Unknown dates are last. This is not play history.',
'Ordenação':'Sorting','Ordem: nome':'Sorted by name','Ordem: maior tamanho':'Sorted by size',
'Ordem: data do arquivo':'Sorted by file date','Salvando configurações...':'Saving settings...',
'Lendo datas dos arquivos...':'Reading file dates...',
'Não foi possível salvar as configurações. Confira o cartão.':'Could not save settings. Check your card.',
'Tamanho e data referem-se aos arquivos do jogo.':'Size and date refer to the game files.',
'A ordem muda, mas os jogos selecionados permanecem.':'Sorting keeps your game selection.',
})
WORDS.update({
'Ferramentas do sistema':'System tools','Diagnóstico e logs':'Diagnostics and logs',
'FERRAMENTAS DO SISTEMA':'SYSTEM TOOLS','DIAGNÓSTICO':'DIAGNOSTICS','VER LOGS':'VIEW LOGS',
'EXPORTAR LOGS':'EXPORT LOGS','RAM, ZRAM, temperatura e cartões':'RAM, ZRAM, temperature and cards',
'Somente leitura':'Read only','Copiar textos para uma pasta no TF2':'Copy text files to a folder on TF2',
'Nenhuma alteração no sistema ou no modo Foco.':'No changes to the system or Focus mode.',
'Estado observado agora':'Current observations','RAM total':'Total RAM','RAM disponivel':'Available RAM',
'Swap total':'Total swap','Swap livre':'Free swap','ZRAM capacidade':'ZRAM capacity','Inativo':'Inactive',
'Indisponivel':'Unavailable','OOM desde boot':'OOM events since boot','Temperatura':'Temperature',
'TF1 livre':'TF1 free','TF2 livre':'TF2 free','TF1 montagem':'TF1 mount','TF2 montagem':'TF2 mount',
'Modo Foco':'Focus mode','Foco nao confirmado':'Focus not confirmed','Fixture (sem montagem real)':'Fixture (no real mount)',
'Instalado V2 (estado atual nao confirmado)':'V2 installed (current state not confirmed)',
'Instalado V1 (estado atual nao confirmado)':'V1 installed (current state not confirmed)',
'Marcador presente; wrappers nao conferem':'Marker found; wrappers do not match',
'A atualiza; os dados podem mudar com o tempo.':'A refreshes; values may change over time.',
'Atualizar':'Refresh','Carregando logs...':'Loading logs...','Lendo diagnóstico...':'Reading diagnostics...',
'Lendo log...':'Reading log...','Verificando logs...':'Checking logs...','Copiando logs...':'Copying logs...',
'Nenhum log de texto encontrado.':'No text logs found.','Exportar mantém os logs originais.':'Export keeps the original logs.',
'O conteúdo é apenas texto; nada será executado.':'Text only; nothing is executed.',
'LOG DE TEXTO':'TEXT LOG','Trecho final do log':'Last section of log','Linhas':'Lines',
'LOGS ESCOLHIDOS':'SELECTED LOGS','Destino: TF2/ports/Corvino/logs/exports/':'Destination: TF2/ports/Corvino/logs/exports/',
'Os originais serão mantidos; somente texto será copiado.':'Originals stay; only text is copied.',
'CONFIRMAR EXPORTAÇÃO?':'CONFIRM EXPORT?','Os logs originais serão mantidos.':'Original logs are kept.',
'Uma nova pasta será criada para esta exportação.':'A new folder will be created for this export.',
'B: voltar sem exportar.':'B: go back without exporting.',
'EXPORTAÇÃO CONCLUÍDA':'EXPORT COMPLETE','Logs originais preservados':'Original logs preserved',
'Abra esta pasta do TF2 para encontrar as cópias.':'Open this folder on TF2 to find the copies.',
})
NORMAL.update({norm(pt):en for pt,en in WORDS.items()})
WORDS.update({
'EXTRAIR ARQUIVOS':'EXTRACT ARCHIVES','Localizar e extrair arquivos compactados':'Find and extract archives',
'ESCOLHER CARTÃO DE ORIGEM':'CHOOSE SOURCE CARD','ESCOLHER CARTÃO DE DESTINO':'CHOOSE DESTINATION CARD',
'Arquivos compactados':'Archives','Pasta de origem':'Source folder',
'Selecione o cartão e navegue por suas pastas.':'Choose a card and browse its folders.',
'Será criada uma nova pasta; nada será substituído.':'A new folder will be created; nothing is replaced.',
'Pasta':'Folder','Suportado':'Supported','Descompactador indisponível':'Extractor unavailable',
'Arquivo dividido':'Multipart archive','Possível arquivo dividido':'Possible multipart archive','Não suportado':'Unsupported',
'PASTA DE DESTINO':'DESTINATION FOLDER','ARQUIVOS COMPACTADOS':'ARCHIVES','USAR ESTA PASTA':'USE THIS FOLDER',
'Nenhuma subpasta.':'No subfolders.','Nenhuma pasta ou arquivo compactado encontrado.':'No folders or archives found.',
'X: usar esta pasta de destino.':'X: use this destination folder.',
'ZIP/TAR: extração; RAR/7z e partes: confira o suporte.':'ZIP/TAR: extract; RAR/7z and parts: check support.',
'ARQUIVO INDISPONÍVEL':'ARCHIVE UNAVAILABLE','Não será extraído nem modificado.':'It will not be extracted or modified.',
'Use um formato suportado ou descompacte no computador.':'Use a supported format or extract on a computer.',
'CONTEÚDO DO PACOTE':'ARCHIVE CONTENTS','O arquivo original será mantido.':'The original archive will be kept.',
'CONFIRMAR EXTRAÇÃO?':'CONFIRM EXTRACTION?','Não desligue o console durante a gravação.':'Do not turn off the console while writing.',
'B: voltar sem extrair.':'B: go back without extracting.',
'EXTRAÇÃO CONCLUÍDA':'EXTRACTION COMPLETE','Arquivo original preservado':'Original archive preserved',
'Arquivos extraídos e conferidos.':'Files extracted and checked.',
'Extraindo arquivos...':'Extracting files...','Verificando conteúdo...':'Checking contents...',
'Lendo pastas e arquivos...':'Loading folders and archives...','Preparando extração...':'Preparing extraction...',
'Verificando arquivos extraídos...':'Checking extracted files...',
'O arquivo extraído excede o limite de tamanho do FAT32.':'An extracted file exceeds the FAT32 file-size limit.',
'Descompactador indisponível nesta versão.':'The extractor is unavailable in this version.',
'Arquivos divididos não podem ser extraídos automaticamente.':'Multipart archives cannot be extracted automatically.',
'Arquivos protegidos por senha não são suportados.':'Password-protected archives are not supported.',
'O pacote contém caminhos ou nomes inseguros. Nada será extraído.':'The archive contains unsafe paths or names. Nothing will be extracted.',
'Extração parcial pode existir; consulte o log.':'A partial extraction may exist; check the log.',
'Nenhum arquivo original foi alterado.':'No original file was changed.',
})
NORMAL.update({norm(pt):en for pt,en in WORDS.items()})
WORDS.update({'ZIP, TAR e outros compactados': 'ZIP, TAR and other archives', 'BUSCAR ARQUIVOS': 'FIND FILES', 'Jogos, saves e compactados': 'Games, saves and archives', 'BUSCAR POR PASTAS': 'BROWSE FOLDERS', 'Navegar pelo cartão': 'Browse the card', 'LISTAR ARQUIVOS COMPACTADOS': 'LIST ARCHIVES', 'Busca automática nos cartões escolhidos': 'Scan selected cards', 'Escolha como localizar o pacote': 'Choose how to find the archive', 'A busca não altera arquivos.': 'Searching does not change files.', 'Ambos os cartões': 'Both cards', 'Escolha onde buscar': 'Choose where to search', 'B pode cancelar a leitura.': 'B cancels the scan.', 'COMO EXTRAIR?': 'HOW TO EXTRACT?', 'NOVA PASTA (RECOMENDADO)': 'NEW FOLDER (RECOMMENDED)', 'Cria uma pasta com o nome do pacote': 'Create an archive-named folder', 'EXTRAIR AQUI': 'EXTRACT HERE', 'Usa a pasta escolhida; sem substituir arquivos': 'Use the chosen folder; never replace files', 'Extrair aqui exige espaço para duas cópias temporárias.': 'Extract here needs room for two copies during extraction.', 'Se já existir um nome, a operação será bloqueada.': 'If any name already exists, extraction is blocked.', 'Extrair aqui; nada será substituído.': 'Extract here; nothing is replaced.', 'Extrair aqui; original preservado.': 'Extract here; original preserved.', 'Cartão': 'Card', 'Tipo': 'Type', 'Plataforma': 'Platform', 'Todas as plataformas': 'All platforms', 'Outras pastas': 'Other folders', 'Todos os tipos': 'All types', 'Jogos': 'Games', 'Outros arquivos': 'Other files', 'PESQUISAR': 'SEARCH', 'ATUALIZAR ÍNDICE': 'REFRESH INDEX', 'Escolha os filtros e procure pelo nome': 'Choose filters and search by name', '← → alteram filtros; a lista é lida só quando necessário.': '← → change filters; cards are read only when needed.', 'Digite o nome': 'Type a name', 'DIGITE O NOME': 'TYPE A NAME', 'Use as setas e A; X para ver resultados': 'Arrows and A type; X shows results', 'ESPAÇO': 'SPACE', 'APAGAR': 'DEL', 'LIMPAR': 'CLEAR', 'Deixe vazio para listar todos os arquivos filtrados.': 'Leave blank to list all matching files.', 'resultado(s)': 'result(s)', 'RESULTADOS DA BUSCA': 'SEARCH RESULTS', 'Nenhum arquivo encontrado.': 'No files found.', 'Lista parcial: algumas pastas não puderam ser lidas.': 'Partial results: some folders could not be read.', 'Y: detalhes e caminho completo.': 'Y: details and full path.', 'X: mudar a busca.': 'X: edit search.', 'DETALHES DO ARQUIVO': 'FILE DETAILS', 'Caminho muito longo para esta tela.': 'Path is too long for this screen.', 'A: escolher arquivo para extração.': 'A: choose archive to extract.', 'Somente localização. Use o menu para transferir.': 'Location only. Use the menu to transfer.', 'Procurando arquivos...': 'Finding files...', 'Publicando arquivos...': 'Publishing files...', 'Detalhes': 'Details', 'Filtros': 'Filters', 'Digitar': 'Type', 'Buscar': 'Search', 'Já existe um arquivo ou pasta com esse nome. Nada será substituído.': 'A file or folder with this name already exists. Nothing will be replaced.', 'Buscar por pastas': 'Browse folders', 'Listar arquivos compactados': 'List archives'})
NORMAL.update({norm(pt):en for pt,en in WORDS.items()})
WORDS['Arquivos temporários preservados; veja o log.']='Temporary files kept; see the log.'
NORMAL.update({norm(pt):en for pt,en in WORDS.items()})
WORDS.update({'O arquivo compactado está danificado ou incompleto.':'The archive is damaged or incomplete.','Possíveis Ports':'Possible ports','← → filtros; A em Plataforma procura pastas novas.':'← → filters; A on Platform finds new folders.','Extração anterior pendente. Consulte os logs; não apague o estágio.':'Previous extraction pending. Check logs; keep the staging folder.'})
NORMAL.update({norm(pt):en for pt,en in WORDS.items()})
WORDS.update({
    'Apoiar projeto':'Support the project',
    'Busca sem acentos. Vazio: listar todos os arquivos.':'Ignore accents. Blank: list all files.',
    'A ou ← →: filtros. Y: procurar plataformas novas.':'A or ← →: filters. Y: find new platforms.',
    'Plataformas':'Platforms',
    'CONFIGURAÇÕES / SETTINGS':'SETTINGS',
    'IDIOMA / LANGUAGE':'LANGUAGE',
    'Idioma / Language':'Language',
    'Tema / Theme':'Theme',
})
NORMAL.update({norm(pt):en for pt,en in WORDS.items()})
from manager_locales import LOCALES
LOCAL_NORMAL={lang:{norm(k):v for k,v in words.items()} for lang,words in LOCALES.items()}
LOCAL_PATTERNS=[
    (r'^Destino: (.*) livres$','Destino: {0} livres'),
    (r'^(.*) livres$','{0} livres'),
    (r'^(.*) GiB total$','{0} GiB total'),
    (r'^(\d+) sistemas • Ports não habilitados nesta versão\.$','{0} sistemas • Ports não habilitados nesta versão.'),
    (r'^(\d+) selecionado\(s\)$','{0} selecionado(s)'),
    (r'^(\d+) jogos • Esquerda: ir a Continuar$','{0} jogos • Esquerda: ir a Continuar'),
    (r'^(\d+) jogo\(s\)  •  (.*)$','{0} jogo(s)  •  {1}'),
    (r'^TF([12]) • transações recuperáveis$','TF{0} • transações recuperáveis'),
    (r'^Exclusão permanente\. Espaço estimado: (.*)\.$','Exclusão permanente. Espaço estimado: {0}.'),
    (r'^(TF[12] → TF[12])\. O outro cartão precisa ter espaço livre\.$','{0}. O outro cartão precisa ter espaço livre.'),
    (r'^(TF[12] → TF[12]) • (.*) livres no destino$','{0} • {1} livres no destino'),
    (r'^Arquivo (\d+) de (\d+) • A para continuar$','Arquivo {0} de {1} • A para continuar'),
    (r'^(\d+) arquivo\(s\) selecionado\(s\)$','{0} arquivo(s) selecionado(s)'),
    (r'^(\d+) arquivo\(s\) • (.*)$','{0} arquivo(s) • {1}'),
    (r'^(\d+) / (\d+) arquivos$','{0} / {1} arquivos'),
    (r'^(\d+) / (\d+) sistemas$','{0} / {1} sistemas'),
    (r'^(\d+) / (\d+) itens$','{0} / {1} itens'),
    (r'^Espaço livre observado: (.*)$','Espaço livre observado: {0}'),
    (r'^Tamanho final: (.*)$','Tamanho final: {0}'),
    (r'^Livre: (.*)$','Livre: {0}'),
    (r'^Espaço necessário: (.*)$','Espaço necessário: {0}'),
]
def local_tr(lang,s):
    words=LOCALES[lang];normal=LOCAL_NORMAL[lang]
    if s in words:return words[s]
    if norm(s) in normal:
        r=normal[norm(s)];return r.upper() if s.isupper() else r
    suffix='; ultimo log STOP (ES ativo)'
    if s.endswith(suffix):return local_tr(lang,s[:-len(suffix)])+words[suffix]
    for pat,key in LOCAL_PATTERNS:
        m=re.fullmatch(pat,s)
        if m:return words[key].format(*m.groups())
    if '  /  ' in s and s.split('  /  ',1)[1] in words:return s.split('  /  ',1)[0]+'  /  '+words[s.split('  /  ',1)[1]]
    action=r'(Copiar|Mover|Excluir|Restaurar)'
    if re.fullmatch(action+r' jogos',s):
        return words['{0} jogos'].format(local_tr(lang,s.split()[0]))
    if re.match(r'^(TF[12]  /  |TF[12]  •  |'+action+r'   •   )',s):
        s=re.sub(action,lambda m:local_tr(lang,m.group(0)),s)
        for x in (' jogos',' selecionado(s)',' arquivo(s)'):s=s.replace(x,words[x])
        return s
    return s
ACTION={'Copiar':'Copy','Mover':'Move','Excluir':'Delete','Restaurar':'Restore'}
def tr(lang, value):
    if isinstance(value,Raw) or lang=='pt':return str(value)
    if lang in LOCALES:return local_tr(lang,str(value))
    if lang!='en':return str(value)
    s=str(value)
    if s in WORDS:return WORDS[s]
    suffix='; ultimo log STOP (ES ativo)'
    if s.endswith(suffix):return tr(lang,s[:-len(suffix)])+'; last log STOP (ES active)'
    if norm(s) in NORMAL:
        en=NORMAL[norm(s)];return en.upper() if s.isupper() else en
    # Progress titles are displayed in uppercase on the native screen.
    if s.isupper():
        match=next((en for pt,en in WORDS.items() if pt.upper()==s),None)
        if match:return match.upper()
    if '  /  ' in s and s.split('  /  ',1)[1] in WORDS:return s.split('  /  ',1)[0]+'  /  '+WORDS[s.split('  /  ',1)[1]]
    def act(m):return ACTION[m.group(0)]
    # Only known, structured UI captions use substitutions; raw filenames bypass.
    if re.match(r'^(Copiar|Mover|Excluir|Restaurar) jogos$',s):return re.sub(r'^(Copiar|Mover|Excluir|Restaurar)',act,s).replace(' jogos',' games')
    if re.match(r'^(TF[12]  /  |TF[12]  •  |(Copiar|Mover|Excluir|Restaurar)   •   )',s):
        s=re.sub(r'\b(Copiar|Mover|Excluir|Restaurar)\b',act,s)
        s=s.replace(' jogos',' games').replace(' selecionado(s)',' selected').replace(' arquivo(s)',' file(s)')
        s=re.sub(r'(\d+) selecionado\(s\)',r'\1 selected',s)
        return s
    if s.startswith('Tamanho final: '):return 'Final size: '+s[len('Tamanho final: '):]
    if s.startswith('Livre: '):return 'Free: '+s[len('Livre: '):]
    if s.startswith('Espaço necessário: '):return 'Required space: '+s[len('Espaço necessário: '):]
    patterns=[
        (r'^(.*) livres$',r'\1 free'),
        (r'^Destino: (.*) free$',r'Destination: \1 free'),
        (r'^(\d+) sistemas • Ports não habilitados nesta versão\.$',r'\1 systems • Ports not supported in this version.'),
        (r'^(\d+) selecionado\(s\)$',r'\1 selected'),
        (r'^(\d+) jogos • Esquerda: ir a Continuar$',r'\1 games • Left: go to Continue'),
        (r'^(\d+) jogo\(s\)  •  (.*)$',r'\1 game(s)  •  \2'),
        (r'^TF([12]) • transações recuperáveis$',r'TF\1 • recoverable games'),
        (r'^Exclusão permanente\. Espaço estimado: (.*)\.$',r'Permanent deletion. Estimated space: \1.'),
        (r'^(TF[12] → TF[12])\. O outro cartão precisa ter espaço livre\.$',r'\1. The other card needs free space.'),
        (r'^(TF[12] → TF[12]) • (.*) livres no destino$',r'\1 • \2 free at destination'),
        (r'^Arquivo (\d+) de (\d+) • A para continuar$',r'File \1 of \2 • A to continue'),
        (r'^(\d+) arquivo\(s\) selecionado\(s\)$',r'\1 file(s) selected'),
        (r'^(\d+) arquivo\(s\) • (.*)$',r'\1 file(s) • \2'),
        (r'^(\d+) / (\d+) arquivos$',r'\1 / \2 files'),
        (r'^(\d+) / (\d+) sistemas$',r'\1 / \2 systems'),
        (r'^(\d+) / (\d+) itens$',r'\1 / \2 items'),
        (r'^Espaço livre observado: (.*)$',r'Free space change: \1'),
    ]
    if s.startswith('Destino: ') and s.endswith(' livres'):return 'Destination: '+s[9:-7]+' free'
    for pat,repl in patterns:
        if re.fullmatch(pat,s):return re.sub(pat,repl,s)
    return s
