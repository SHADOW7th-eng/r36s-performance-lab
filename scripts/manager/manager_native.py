#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Corvino Manager integration candidate. Demo is the safe default.

REAL MODE IS LIMITED TO THE REVIEWED CORVINO DUALSD LAYOUT.
The native GUI is intentionally separated from the verified TTY scripts.
"""
import argparse,os,signal,sys,time,re,stat
import corvino_manager_gui as cg
import manager_themes as themes
from pathlib import Path,PurePosixPath
from corvino_manager_gui import SDL,View,Model,W,H,BG,PANEL,PANEL2,BORDER,WHITE,MUTED,PURPLE,LILAC,GOLD,GREEN,RED,DIM
import manager_backend as mb
import manager_settings as settings
from manager_i18n import tr,Raw
import corvino_transfer as ct
import corvino_delete as cd
import manager_search as search

def default_archive_factory(backend):
    from manager_archive import ArchiveBackend
    return ArchiveBackend(backend)

def default_system_factory(backend):
    from manager_system import SystemTools
    return SystemTools(backend)

def default_save_factory(backend):
    from manager_saves import SaveBackend
    return SaveBackend(backend)

ACTIONS=[('COPIAR','Duplicar jogos entre cartões','copy'),
         ('MOVER','Transferir e liberar espaço','move'),
         ('EXCLUIR','Lixeira ou exclusão permanente','delete'),
         ('RESTAURAR','Recuperar jogos da lixeira','restore'),
         ('GERENCIAR SAVES','Progresso dos jogos','saves'),
         ('CONFIGURAÇÕES / SETTINGS','Idioma / Language','settings'),
         ('EXTRAIR ARQUIVOS','ZIP, TAR e outros compactados','archive'),
         ('BUSCAR ARQUIVOS','Jogos, saves e compactados','search')]
SAVE_ACTIONS=(('COPIAR JOGO + SAVES','copy','game+saves'),('MOVER JOGO + SAVES','move','game+saves'),
              ('COPIAR SOMENTE SAVES','copy','saves'),('MOVER SOMENTE SAVES','move','saves'))
LABELS={x[2]:x[0].title() for x in ACTIONS}
HOME_INDEX={x[2]:i for i,x in enumerate(ACTIONS)}
HOME_LEFT=(0,1,2,3,6);HOME_RIGHT=(4,5,7);HOME_ORDER=HOME_LEFT+HOME_RIGHT
LANG_NAMES={'pt':'Português','en':'English','es':'Español','it':'Italiano','ru':'Русский','fr':'Français','vi':'Tiếng Việt'}
RU_KEYS=tuple('АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ0123456789')+('SPACE','-','DEL','CLEAR','LATIN')
CARD_CHOICES=(('TF1','TF2'),('TF1',),('TF2',))
CARD_LABELS=('Ambos os cartões','TF1','TF2')
SEARCH_CATEGORIES=('all','game','save','archive','file','port')
SEARCH_CATEGORY_LABELS=('Todos os tipos','Jogos','Saves','Arquivos compactados','Outros arquivos','Possíveis Ports')
SEARCH_PLATFORMS=('all',*ct.SYSTEMS,'ports','other')
KEYS=tuple('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')+('SPACE','-','DEL','CLEAR')

class LiveModel:
    """UI state; no filesystem operations on SDL's main thread.

    Plan cancellation mutates only an in-memory token map when no worker runs.
    All inventory, mount validation, copying, hashing and deletion run in a
    single non-daemon Task. A task seals cancellation before writing.
    """
    def __init__(self,backend=None,fixture=False,backend_factory=None,save_factory=default_save_factory,system_factory=default_system_factory,archive_factory=default_archive_factory):
        self.backend=backend;self.fixture=fixture;self.screen='loading';self.cursor=0
        self.source=0;self.kind=None;self.action='copy';self.systems=();self.games=()
        self.marked=set();self.plan=None;self.mode='trash';self.cards=()
        self.done=False;self.task=None;self.status=None;self.cancel_to='home'
        self.after=None;self.job='';self.cancel_notice=False;self.outcome=None
        self.detail='';self.failed_critical=False;self.game_cursor=0;self.transactions=()
        self.save_factory=save_factory;self.save_backend=None;self.save_scope=None;self.save_menu_index=0
        self.theme='purple';self.previous_theme='purple';self.sort_mode='name';self.sort_origin=0;self.sort_times={}
        self.archive_factory=archive_factory;self.archive_backend=None;self.archive_plan=None;self.archive_result=None
        self.archive_entries=();self.archive_card='TF2';self.archive_dir='';self.archive_role='source';self.archive_origin=0
        self.archive_selected=None;self.archive_src_card=None;self.archive_source_dir='';self.archive_hidden=None;self.archive_dst_card=None
        self.archive_new=False;self.archive_return='archive_browse';self.archive_mode='folder';self.archive_results=();self.archive_scan_card=0;self.archive_listing=None
        self.index_cache={};self.search_card=0;self.search_category=0;self.search_platform=0;self.search_platforms=SEARCH_PLATFORMS;self.search_index=None
        self.search_query='';self.search_edit='';self.keyboard_layout='latin';self.search_results=();self.search_detail=None;self.search_detail_origin=0;self.search_detail_page=0;self.search_detail_back='search_results';self.keyboard_back='search_menu';self.keyboard_origin=3
        self.system_factory=system_factory;self.system_backend=None;self.system_report=None;self.system_logs=();self.system_view=None
        self.log_mode='view';self.log_marked=set();self.log_origin=0;self.log_col=0;self.system_plan=None;self.system_outcome=None
        self.system_cache={};self.game_cache={};self.queued_action=None;self.language='pt';self.previous_language='pt'
        if backend_factory is not None:
            def boot(task):
                task.status('Lendo cartões...');b=backend_factory()
                return b,b.capacity(task),settings.load_profile(b)
            self.start('bootstrap',boot,'Lendo cartões...','home','home')
        else:
            self.start('capacity',lambda task:(backend.capacity(task),settings.load_profile(backend)),'Lendo cartões...','home','home')
        self.goto('home')  # main menu visible immediately; no inventory at launch
    @property
    def src(self):return 'TF1' if self.source==0 else 'TF2'
    @property
    def dst(self):return 'TF2' if self.source==0 else 'TF1'
    @property
    def selected(self):return tuple(self.games[i] for i in sorted(self.marked))
    @property
    def size(self):return sum(g.size for g in self.selected)
    @property
    def action_label(self):return LABELS[self.action]
    @property
    def booting(self):return self.task is not None and self.job in ('capacity','bootstrap')
    def saves(self):
        if self.save_backend is None:self.save_backend=self.save_factory(self.backend)
        return self.save_backend
    @property
    def save_title(self):return SAVE_ACTIONS[self.save_menu_index][0]
    def open_home_action(self,action):
        self.action=action;self.save_scope=None
        if action=='archive':
            self.archive_new=True;self.goto('archive_entry')
        elif action=='search':self.goto('search_menu')
        else:self.goto('settings' if action=='settings' else 'saves' if action=='saves' else 'direction')
    def archives(self):
        if self.archive_backend is None:self.archive_backend=self.archive_factory(self.backend)
        return self.archive_backend
    def forget_archive_plan(self):
        if self.archive_plan is not None:self.archives().cancel(self.archive_plan);self.archive_plan=None
    def archive_load(self,card,relative,role,back):
        def browse(t):return card,relative,role,self.archives().browse(card,relative,t)
        self.start('archive_browse',browse,'Lendo pastas e arquivos...','archive_browse',back)
    def archive_parent(self):
        screen='archive_browse' if self.archive_role=='source' else 'archive_dest_browse'
        if not self.archive_dir:
            self.goto('archive_source' if self.archive_role=='source' else 'archive_dest',0 if self.archive_card=='TF1' else 1)
        else:
            parent=str(PurePosixPath(self.archive_dir).parent)
            self.archive_load(self.archive_card,'' if parent=='.' else parent,self.archive_role,screen)
    def load_index(self,cards,purpose,refresh=False):
        if refresh:self.index_cache.clear()
        cached=self.index_cache.get(cards)
        if cached is None and len(cards)==1:
            both=self.index_cache.get(('TF1','TF2'))
            if both is not None:cached=search.Index(cards,tuple(h for h in both.hits if h.card in cards),both.visited,both.skipped,both.limited)
        if cached is not None:self.index_loaded(cached,purpose,False);return
        self.start('index_'+purpose,lambda t:search.index_cards(self.backend,cards,t),'Procurando arquivos...',
                   'archive_results' if purpose=='archive' else 'search_menu' if purpose=='platform' else 'search_keyboard',
                   'archive_scan_card' if purpose=='archive' else 'search_menu')
    def index_loaded(self,index,purpose,cache=True):
        if cache:self.index_cache.clear();self.index_cache[index.cards]=index
        if purpose=='archive':
            self.archive_listing=index;self.archive_results=index.filter(category='archive');self.goto('archive_results')
        else:
            self.search_index=index
            prev=self.search_platforms[self.search_platform]
            self.search_platforms=SEARCH_PLATFORMS+tuple(p for p in index.platforms if p not in SEARCH_PLATFORMS)
            self.search_platform=self.search_platforms.index(prev) if prev in self.search_platforms else 0
            if purpose=='platform':self.goto('search_menu',2)
            else:self.open_keyboard('search_menu')
    def open_keyboard(self,back):
        self.search_edit=self.search_query;self.keyboard_layout='ru' if self.language=='ru' else 'latin';self.keyboard_back=back;self.keyboard_origin=self.cursor if back=='search_results' else 3;self.goto('search_keyboard')
    def apply_keyboard(self):
        self.search_query=self.search_edit
        self.search_results=self.search_index.filter(self.search_query,SEARCH_CATEGORIES[self.search_category],
                                                     self.search_platforms[self.search_platform])
        self.goto('search_results')
    def keys(self):
        return RU_KEYS if self.keyboard_layout=='ru' else KEYS+('CYRILLIC',) if self.language=='ru' else KEYS
    def key_keyboard(self,key):
        keys=self.keys();rows=(len(keys)+7)//8;row,col=divmod(self.cursor,8)
        if key in ('UP','DOWN'):
            target=(row+(-1 if key=='UP' else 1))%rows;self.cursor=min(target*8+col,len(keys)-1)
        elif key in ('LEFT','RIGHT'):
            width=min(8,len(keys)-row*8);self.cursor=row*8+(col+(-1 if key=='LEFT' else 1))%width
        elif key=='B':self.goto(self.keyboard_back,self.keyboard_origin)
        elif key=='X':self.apply_keyboard()
        elif key=='A':
            k=keys[self.cursor]
            if k in ('LATIN','CYRILLIC'):self.keyboard_layout='latin' if k=='LATIN' else 'ru';self.cursor=0
            elif k=='DEL':self.search_edit=self.search_edit[:-1]
            elif k=='CLEAR':self.search_edit=''
            elif len(self.search_edit)<48:self.search_edit+=' ' if k=='SPACE' else k
    def choose_archive(self,entry,card,back,origin,src_dir=''):
        self.archive_selected=entry;self.archive_src_card=card;self.archive_source_dir=src_dir
        self.archive_origin=origin;self.archive_return=back;self.archive_mode='folder'
        if entry.supported:self.goto('archive_dest',0 if card=='TF2' else 1)
        else:self.goto('archive_info')
    def leave_archive_selection(self):
        if self.archive_return=='archive_browse':
            self.archive_load(self.archive_src_card,self.archive_source_dir,'source','archive_source')
        else:self.goto(self.archive_return,self.archive_origin)
    def archive_preview(self):
        entry=self.archive_selected
        src=self.archive_src_card;dst=self.archive_card;relative=self.archive_dir
        mode=self.archive_mode
        fn=(lambda t:self.archives().preview(src,entry.relative,dst,relative,t,mode=mode)) if mode=='direct' else (lambda t:self.archives().preview(src,entry.relative,dst,relative,t))
        self.start('archive_preview',fn,'Verificando conteúdo...','archive_review','archive_extract_mode' if self.archive_new else 'archive_dest_browse')
    def system_tools(self):
        if self.system_backend is None:self.system_backend=self.system_factory(self.backend)
        return self.system_backend
    def forget_system_plan(self):
        if self.system_plan is not None:self.system_tools().cancel(self.system_plan);self.system_plan=None
    def load_logs(self):
        self.start('system_logs',lambda t:self.system_tools().logs(t),'Carregando logs...','system_logs','system')
    def load_diagnostics(self):
        self.start('system_diag',lambda t:self.system_tools().diagnostics(t),'Lendo diagnóstico...','system_diag','system')
    def sorted_games(self,mode,dates=None):
        selected={self.games[i].files for i in self.marked}
        focused=self.games[self.sort_origin].files if self.sort_origin<len(self.games) else None
        if mode=='name':key=lambda g:(g.name.casefold(),g.files)
        elif mode=='size':key=lambda g:(-g.size,g.name.casefold(),g.files)
        else:key=lambda g:(-(dates or {}).get(g.files,0),g.name.casefold(),g.files)
        self.games=tuple(sorted(self.games,key=key));self.marked={i for i,g in enumerate(self.games) if g.files in selected}
        self.sort_mode=mode;self.sort_times=dates or {}
        cursor=next((i for i,g in enumerate(self.games) if g.files==focused),len(self.games) if focused is None else 0)
        self.goto('games',cursor)
    def open_games(self,games):
        self.games=tuple(sorted(games,key=lambda g:(g.name.casefold(),g.files)));self.marked=set();self.sort_mode='name';self.sort_times={};self.goto('games')
    def read_modified(self,task,card,kind,games):
        folder=self.backend._folder(card,kind,False);dates={};limit=int((time.time()+86400)*1e9)
        # On-disk file modification, not play history. Unreliable dates sort last.
        for i,g in enumerate(games):
            task.status('Lendo datas dos arquivos...','',i,len(games),'itens');timestamps=[]
            for name in g.files:
                if not ct.safe_name(name):continue
                try:st=(folder/name).lstat()
                except OSError:continue
                if stat.S_ISREG(st.st_mode) and 315532800*10**9<=st.st_mtime_ns<=limit:timestamps.append(st.st_mtime_ns)
            dates[g.files]=max(timestamps) if timestamps and len(timestamps)==len(g.files) else 0
        return dates
    def clear_cache(self):
        self.system_cache.clear();self.game_cache.clear();self.index_cache.clear();self.search_index=None;self.archive_listing=None
    @property
    def critical(self):return bool(self.task and self.task.critical)
    def goto(self,s,cursor=0):
        self.screen=s;self.cursor=cursor
    def start(self,job,fn,title,after,cancel_to):
        if self.task is not None:raise RuntimeError('Operação concorrente bloqueada')
        self.job=job;self.status=mb.Status(title);self.after=after;self.cancel_to=cancel_to
        self.cancel_notice=False;self.goto('busy');self.task=mb.Task(fn)
    def forget_plan(self):
        if self.task is not None:raise RuntimeError('Não cancelar tokens com worker em execução')
        self.forget_system_plan();self.forget_archive_plan()
        if self.plan is not None:
            if self.save_scope is not None:self.saves().cancel(self.plan)
            else:self.backend.cancel_plan(self.plan)
            self.plan=None
    def cancel(self,exit=False):
        if self.task is None:return
        if self.task.cancel():
            self.cancel_notice=True
            if exit:self.cancel_to='exit'
    def home_shift(self,key):
        if key=='LEFT' and self.cursor in HOME_RIGHT:self.cursor=HOME_LEFT[HOME_RIGHT.index(self.cursor)]
        elif key=='RIGHT' and self.cursor in HOME_LEFT:self.cursor=HOME_RIGHT[min(HOME_LEFT.index(self.cursor),len(HOME_RIGHT)-1)]
        elif key in ('UP','DOWN'):
            i=HOME_ORDER.index(self.cursor);self.cursor=HOME_ORDER[(i+(-1 if key=='UP' else 1))%len(HOME_ORDER)]
    def shift(self,key,n):
        if n<=0:return
        old=self.cursor
        if key=='UP':self.cursor=(old-1)%n
        elif key=='DOWN':self.cursor=(old+1)%n
        elif key=='LEFT':self.cursor=max(0,old-6)
        elif key=='RIGHT':self.cursor=min(n-1,old+6)
    def tick(self):
        if self.task is None:return
        last=self.task.drain()
        if last is not None:self.status=last
        result=self.task.poll()
        if result is None:return
        was_critical=self.task.critical
        cancelled=self.task.cancel_requested and not was_critical
        self.task=None
        if result.cancelled or cancelled:
            if self.job=='archive_preview' and result.value is not None:self.archives().cancel(result.value)
            elif self.job=='system_preview' and result.value is not None:self.system_tools().cancel(result.value)
            elif self.job=='save_preview' and result.value is not None:self.saves().cancel(result.value)
            elif isinstance(result.value,(mb.TransferPlan,cd.Plan,cd.RestorePlan)):
                self.backend.cancel_plan(result.value)
            self.forget_plan();self.queued_action=None
            if self.job=='save_language':self.language=self.previous_language
            if self.job=='save_theme':self.theme=self.previous_theme
            if self.job=='execute':self.clear_cache()
            if self.cancel_to=='exit':self.done=True
            else:self.goto(self.cancel_to)
            return
        if result.error:
            self.detail=result.error;self.failed_critical=was_critical
            if self.job=='save_language':self.language=self.previous_language
            if self.job=='save_theme':self.theme=self.previous_theme
            print('CORVINO_MANAGER_ERROR '+result.error.replace('\n',' '),file=sys.stderr,flush=True)
            self.clear_cache();self.queued_action=None;self.forget_plan();self.goto('error');return
        value=result.value
        if self.job in ('capacity','bootstrap'):
            if self.job=='bootstrap':self.backend,self.cards,profile=value
            else:self.cards,profile=value
            self.language=profile['language'];self.theme=profile['theme']
            if self.queued_action is not None:
                action=self.queued_action;self.queued_action=None;self.open_home_action(action)
            elif self.screen!='home':self.goto('home')
        elif self.job=='save_language':self.language=value;self.goto('settings')
        elif self.job=='save_theme':self.theme=value['theme'];self.goto('settings',1)
        elif self.job=='sort_modified':self.sorted_games('modified',value)
        elif self.job in ('index_archive','index_search','index_platform'):self.index_loaded(value,self.job[6:])
        elif self.job=='archive_browse':
            self.archive_card,self.archive_dir,self.archive_role,entries=value
            self.source=0 if self.archive_card=='TF1' else 1
            self.archive_entries=tuple(e for e in entries if self.archive_role=='source' or e.kind=='directory')
            self.goto('archive_browse' if self.archive_role=='source' else 'archive_dest_browse')
        elif self.job=='archive_preview':self.archive_plan=value;self.goto('archive_review')
        elif self.job=='archive_execute':
            self.archive_result=value;self.cards=value['capacity'];self.archive_plan=None;self.clear_cache();self.goto('archive_result')
        elif self.job=='system_diag':self.system_report=value;self.goto('system_diag')
        elif self.job=='system_logs':self.system_logs=value;self.log_marked=set();self.goto('system_logs')
        elif self.job=='system_view':self.system_view=value;self.log_col=0;self.goto('system_view',max(0,len(value.lines)-10))
        elif self.job=='system_preview':self.system_plan=value;self.goto('system_review')
        elif self.job=='system_export':
            self.system_outcome,self.cards=value;self.system_plan=None;self.log_marked=set();self.goto('system_result')
        elif self.job=='scan':
            self.systems=value;self.system_cache[self.src]=value;self.goto('systems')
        elif self.job=='inventory':
            self.game_cache[(self.src,self.kind,self.action,self.save_scope)]=value;self.open_games(value)
        elif self.job in ('preview','restore_preview','save_preview'):
            self.plan=value;self.goto('review')
        elif self.job=='trash':
            self.transactions=value;self.goto('trash')
        elif self.job=='execute':
            self.outcome=value;self.cards=value['capacity'];self.plan=None;self.marked=set();self.clear_cache();self.goto('result')
        else:raise RuntimeError('Resultado desconhecido')
    def _review(self):
        selected=tuple(self.selected);card=self.src;kind=self.kind;mode=self.mode;action=self.action
        if self.save_scope is not None:
            scope=self.save_scope
            self.start('save_preview',lambda t:self.saves().preview(card,kind,action,selected,scope,t),
                       'Verificando arquivos...','review','games')
        elif action=='delete':
            self.start('preview',lambda t:self.backend.preview_delete(card,kind,selected,mode,t),
                       'Verificando arquivos...','review','games')
        else:
            self.start('preview',lambda t:self.backend.preview_transfer(card,kind,action,selected,t),
                       'Verificando seleção...','review','games')
    def _execute(self):
        p=self.plan
        if self.save_scope is not None:
            def save_run(t):
                result=dict(self.saves().execute(p,p.token,t))
                result.setdefault('action',p.action);result.setdefault('scope',p.scope)
                result.setdefault('bytes',p.logical_bytes);result.setdefault('files',len(p.entries))
                if 'capacity' not in result:result['capacity']=self.backend.capacity()
                return result
            self.start('execute',save_run,'Preparando operação...','result','home');return
        fn=(lambda t:self.backend.execute_delete(p,t)) if isinstance(p,cd.Plan) else (
            (lambda t:self.backend.execute_restore(p,t)) if isinstance(p,cd.RestorePlan) else
            (lambda t:self.backend.execute_transfer(p,t)))
        self.start('execute',fn,'Preparando operação...','result','home')
    def key(self,key):
        s=self.screen
        if self.booting:
            if key in ('EXIT','WINDOW_CLOSE'):self.cancel(exit=True)
            elif key=='B' and s=='busy':
                self.queued_action=None;self.goto('home')
            elif s=='home':
                self.home_shift(key)
                if key=='A':
                    self.queued_action=ACTIONS[self.cursor][2];self.goto('busy')
            return
        if s=='busy':
            if key in ('B','EXIT','WINDOW_CLOSE'):self.cancel(exit=key!='B')
            return
        if key in ('EXIT','WINDOW_CLOSE'):
            self.forget_plan();self.done=True;return
        if s=='home':
            self.home_shift(key)
            if key=='A':self.open_home_action(ACTIONS[self.cursor][2])
        elif s=='saves':
            self.shift(key,len(SAVE_ACTIONS))
            if key=='B':self.goto('home',4)
            elif key=='A':
                self.save_menu_index=self.cursor;_,self.action,self.save_scope=SAVE_ACTIONS[self.cursor]
                self.goto('direction')
        elif s=='settings':
            self.shift(key,3)
            if key=='B':self.goto('home',HOME_INDEX['settings'])
            elif key=='A':
                if self.cursor==0:self.goto('language',settings.LANGUAGES.index(self.language))
                elif self.cursor==1:self.goto('theme',settings.THEMES.index(self.theme))
                else:self.goto('system')
        elif s=='system':
            self.shift(key,4)
            if key=='B':self.goto('settings',2)
            elif key=='A':
                if self.cursor==0:self.load_diagnostics()
                elif self.cursor==3:self.archive_new=False;self.goto('archive_source',1)
                else:self.log_mode='view' if self.cursor==1 else 'export';self.load_logs()
        elif s=='archive_entry':
            self.shift(key,2)
            if key=='B':self.goto('home',HOME_INDEX['archive'])
            elif key=='A':
                if self.cursor==0:self.goto('archive_source',1)
                else:self.goto('archive_scan_card')
        elif s=='archive_scan_card':
            self.shift(key,3)
            if key=='B':self.goto('archive_entry',1)
            elif key=='A':
                self.archive_scan_card=self.cursor;self.load_index(CARD_CHOICES[self.cursor],'archive')
        elif s=='archive_results':
            self.shift(key,len(self.archive_results))
            if key=='B':self.goto('archive_scan_card',self.archive_scan_card)
            elif key=='X':self.load_index(CARD_CHOICES[self.archive_scan_card],'archive',True)
            elif key=='Y' and self.archive_results:
                self.search_detail=self.archive_results[self.cursor];self.search_detail_origin=self.cursor
                self.search_detail_back='archive_results';self.search_detail_page=0;self.goto('search_detail')
            elif key=='A' and self.archive_results:
                hit=self.archive_results[self.cursor]
                self.choose_archive(hit.archive_entry(),hit.card,'archive_results',self.cursor)
        elif s=='archive_source':
            self.shift(key,2)
            if key=='B':self.goto('archive_entry') if self.archive_new else self.goto('system',3)
            elif key=='A':self.archive_load(('TF1','TF2')[self.cursor],'','source','archive_source')
        elif s=='archive_browse':
            self.shift(key,len(self.archive_entries))
            if key=='B':self.archive_parent()
            elif key=='A' and self.archive_entries:
                e=self.archive_entries[self.cursor]
                if e.kind=='directory':self.archive_load(self.archive_card,e.relative,'source','archive_browse')
                else:self.choose_archive(e,self.archive_card,'archive_browse',self.cursor,self.archive_dir)
        elif s=='archive_info':
            if key in ('A','B'):self.goto(self.archive_return,self.archive_origin)
        elif s=='archive_dest':
            self.shift(key,2)
            if key=='B':self.leave_archive_selection()
            elif key=='A':
                card=('TF1','TF2')[self.cursor];self.archive_dst_card=card
                self.archive_load(card,'','destination','archive_dest')
        elif s=='archive_dest_browse':
            self.shift(key,len(self.archive_entries)+1)
            if key=='B':self.archive_parent()
            elif key=='X' or (key=='A' and self.cursor==0):
                if self.archive_new:self.goto('archive_extract_mode')
                else:self.archive_mode='folder';self.archive_preview()
            elif key=='A':
                self.archive_load(self.archive_card,self.archive_entries[self.cursor-1].relative,'destination','archive_dest_browse')
        elif s=='archive_extract_mode':
            self.shift(key,2)
            if key=='B':self.goto('archive_dest_browse')
            elif key=='A':
                self.archive_mode=('folder','direct')[self.cursor];self.archive_preview()
        elif s=='archive_review':
            self.shift(key,len(self.archive_plan.members))
            if key=='B':
                self.forget_archive_plan();self.goto('archive_extract_mode' if self.archive_new else 'archive_dest_browse',1 if self.archive_new and self.archive_mode=='direct' else 0)
            elif key=='A':self.goto('archive_confirm')
        elif s=='archive_confirm':
            self.shift(key,2)
            if key=='B' or (key=='A' and self.cursor==0):self.goto('archive_review')
            elif key=='A':self.goto('archive_armed')
        elif s=='archive_armed':
            if key=='B':self.goto('archive_confirm')
            elif key=='START':
                plan=self.archive_plan;self.start('archive_execute',lambda t:self.archives().execute(plan,plan.token,t),'Preparando extração...','archive_result','archive_dest_browse')
        elif s=='archive_result':
            if key in ('A','B'):
                if self.archive_new:self.goto('home',HOME_INDEX['archive'])
                else:self.goto('system',3)
        elif s=='search_menu':
            if key=='Y':self.load_index(CARD_CHOICES[self.search_card],'platform',True)
            elif key in ('UP','DOWN'):self.shift(key,5)
            elif key=='B':self.goto('home',HOME_INDEX['search'])
            elif key in ('LEFT','RIGHT','A'):
                delta=-1 if key=='LEFT' else 1
                if self.cursor==0:
                    self.search_card=(self.search_card+delta)%len(CARD_CHOICES)
                    self.search_platforms=SEARCH_PLATFORMS;self.search_platform=0
                elif self.cursor==1:self.search_category=(self.search_category+delta)%len(SEARCH_CATEGORIES)
                elif self.cursor==2:
                    self.search_platform=(self.search_platform+delta)%len(self.search_platforms)
                elif key=='A':self.load_index(CARD_CHOICES[self.search_card],'search',self.cursor==4)
        elif s=='search_keyboard':self.key_keyboard(key)
        elif s=='search_results':
            self.shift(key,len(self.search_results))
            if key=='B':self.goto('search_menu',3)
            elif key=='X':self.open_keyboard('search_results')
            elif key=='A' and self.search_results:
                self.search_detail=self.search_results[self.cursor];self.search_detail_origin=self.cursor
                self.search_detail_back='search_results';self.search_detail_page=0;self.goto('search_detail')
        elif s=='search_detail':
            if key=='B':self.goto(self.search_detail_back,self.search_detail_origin)
            elif key=='UP':self.search_detail_page=max(0,self.search_detail_page-1)
            elif key=='DOWN':self.search_detail_page=min(40,self.search_detail_page+1)
            elif key=='A' and 'archive' in self.search_detail.categories:
                self.archive_new=True
                self.choose_archive(self.search_detail.archive_entry(),self.search_detail.card,self.search_detail_back,self.search_detail_origin)
        elif s=='system_diag':
            self.shift(key,len(self.system_report.rows))
            if key=='B':self.goto('system',0)
            elif key=='A':self.load_diagnostics()
        elif s=='system_logs':
            n=len(self.system_logs);export=self.log_mode=='export'
            if key=='X' and export:
                if not self.log_marked:return
                self.cursor=n;key='A'
            self.shift(key,n+(1 if export else 0))
            if key=='B':self.goto('system',2 if export else 1)
            elif key=='A' and export and self.cursor==n and self.log_marked:
                infos=tuple(self.system_logs[i] for i in sorted(self.log_marked))
                self.start('system_preview',lambda t:self.system_tools().preview_export(infos,t),'Verificando logs...','system_review','system_logs')
            elif key=='A' and self.cursor<n:
                if export:
                    if self.cursor in self.log_marked:self.log_marked.remove(self.cursor)
                    else:self.log_marked.add(self.cursor)
                else:
                    self.log_origin=self.cursor;i=self.system_logs[self.cursor]
                    self.start('system_view',lambda t:self.system_tools().read_log(i,t),'Lendo log...','system_view','system_logs')
        elif s=='system_view':
            if key=='B':self.goto('system_logs',self.log_origin)
            elif key=='UP':self.cursor=max(0,self.cursor-1)
            elif key=='DOWN':self.cursor=min(max(0,len(self.system_view.lines)-1),self.cursor+1)
            elif key=='LEFT':self.log_col=max(0,self.log_col-30)
            elif key=='RIGHT':self.log_col=min(510,self.log_col+30)
        elif s=='system_review':
            self.shift(key,len(self.system_plan.entries))
            if key=='B':self.forget_system_plan();self.goto('system_logs')
            elif key=='A':self.goto('system_confirm')
        elif s=='system_confirm':
            self.shift(key,2)
            if key=='B' or (key=='A' and self.cursor==0):self.goto('system_review')
            elif key=='A':self.goto('system_armed')
        elif s=='system_armed':
            if key=='B':self.goto('system_confirm')
            elif key=='START':
                plan=self.system_plan
                def export_run(t):
                    r=self.system_tools().export(plan,plan.token,t)
                    return r,self.backend.capacity()
                self.start('system_export',export_run,'Copiando logs...','system_result','system')
        elif s=='system_result':
            if key in ('A','B'):self.goto('system',2)
        elif s=='theme':
            self.shift(key,len(settings.THEMES))
            if key=='B':self.goto('settings',1)
            elif key=='A':
                chosen=settings.THEMES[self.cursor]
                if chosen==self.theme:self.goto('settings',1)
                else:
                    self.previous_theme=self.theme;self.theme=chosen
                    self.start('save_theme',lambda t:settings.save_profile(self.backend,{'theme':chosen},t),'Salvando configurações...','settings','settings')
        elif s=='language':
            self.shift(key,len(settings.LANGUAGES))
            if key=='B':self.goto('settings')
            elif key=='A':
                chosen=settings.LANGUAGES[self.cursor]
                if chosen==self.language:self.goto('settings')
                else:
                    self.previous_language=self.language;self.language=chosen
                    self.start('save_language',lambda t:settings.save(self.backend,chosen,t),
                               'Salvando idioma...','settings','settings')
        elif s=='direction':
            self.shift(key,2)
            if key=='B':self.goto('saves',self.save_menu_index) if self.save_scope is not None else self.goto('home')
            elif key=='A':
                self.source=self.cursor;card=self.src
                if self.action=='restore':
                    self.start('trash',lambda t:self.backend.trash(card,t),'Procurando lixeira...','trash','direction')
                elif card in self.system_cache:
                    self.systems=self.system_cache[card];self.goto('systems')
                else:
                    self.start('scan',lambda t:self.backend.platforms(card,t),'Procurando jogos...','systems','direction')
        elif s=='systems':
            self.shift(key,len(self.systems))
            if key=='B':self.goto('direction',self.source)
            elif key=='A' and self.systems:
                self.kind=self.systems[self.cursor]
                card=self.src;kind=self.kind;action=self.action
                cached=self.game_cache.get((card,kind,action,self.save_scope))
                if cached is not None:
                    self.open_games(cached)
                else:
                    self.start('inventory',lambda t:self.saves().inventory(card,kind,t) if self.save_scope is not None else self.backend.inventory(card,kind,action,t),
                               'Carregando jogos...','games','systems')
        elif s=='games':
            # Continue is always visible, and LEFT jumps to it quickly.
            n=len(self.games)
            if key=='RIGHT':
                self.sort_origin=self.cursor;self.goto('sort',('name','size','modified').index(self.sort_mode));return
            if key=='X':
                if not self.marked:return
                self.cursor=n;key='A'
            if key=='LEFT':self.cursor=n
            else:self.shift(key,n+1)
            if key=='B':self.goto('systems',self.systems.index(self.kind))
            elif key=='A' and self.cursor==n and self.marked:
                self.game_cursor=min(self.marked)
                if self.action=='delete':self.goto('mode')
                else:self._review()
            elif key=='A' and self.cursor<n:
                if self.cursor in self.marked:self.marked.remove(self.cursor)
                else:self.marked.add(self.cursor)
        elif s=='sort':
            self.shift(key,3)
            if key=='B':self.goto('games',self.sort_origin)
            elif key=='A':
                mode=('name','size','modified')[self.cursor]
                if mode=='modified':
                    card=self.src;kind=self.kind;games=self.games
                    self.start('sort_modified',lambda t:self.read_modified(t,card,kind,games),'Lendo datas dos arquivos...','games','games')
                else:self.sorted_games(mode)
        elif s=='mode':
            self.shift(key,3)
            if key=='B' or (key=='A' and self.cursor==2):self.goto('games',self.game_cursor)
            elif key=='A':
                self.mode=('trash','permanent')[self.cursor];self._review()
        elif s=='trash':
            self.shift(key,len(self.transactions))
            if key=='B':self.goto('direction',self.source)
            elif key=='A' and self.transactions:
                card=self.src;ident,_,_=self.transactions[self.cursor]
                self.start('restore_preview',lambda t:self.backend.preview_restore(card,ident,t),
                           'Conferindo jogos da lixeira...','review','trash')
        elif s=='review':
            self.shift(key,len(self.plan.entries))
            if key=='B':
                self.forget_plan();self.goto('trash' if self.action=='restore' else 'games',self.game_cursor)
            elif key=='A':self.goto('confirm')
        elif s=='confirm':
            self.shift(key,2)
            if key=='B' or (key=='A' and self.cursor==0):
                self.goto('review')
            elif key=='A' and self.cursor==1:self.goto('armed')
            # Only the final armed screen accepts START; A never executes.
        elif s=='armed':
            if key=='B':self.goto('confirm')
            elif key=='START':self._execute()
        elif s in ('result','error'):
            if key in ('A','B'):self.forget_plan();self.goto('home')

def friendly_progress(st):
    phase=st.phase
    mapping={
        'Analisando biblioteca...':'Procurando jogos...',
        'Lendo jogos...':'Carregando jogos...',
        'Gerando prévia segura':'Verificando arquivos...',
        'Gerando SHA-256':'Verificando arquivos...',
        'Verificando destino':'Conferindo arquivos copiados...',
        'Transferindo jogos':'Copiando arquivos...',
        'Sincronizando dados':'Salvando alterações...',
        'Sincronizando e restaurando proteção':'Finalizando operação...',
        'Preparando gravação':'Preparando cartão...',
        'Preparando remoção':'Preparando movimentação...',
        'Removendo originais verificados':'Removendo arquivos antigos...',
        'Validando originais antes de remover':'Conferindo arquivos originais...',
        'Confirmando proteção':'Finalizando operação...',
        'Verificando dependências':'Conferindo arquivos do jogo...',
        'Validando transação confirmada':'Preparando exclusão...',
        'Verificando integridade':'Verificando arquivos...',
        'Procurando lixeira':'Carregando lixeira...',
        'Verificando manifesto':'Verificando arquivos da lixeira...',
        'Restaurando lixeira':'Restaurando arquivos...',
        'Revisando seleção':'Verificando seleção...',
        'Confirmando seleção':'Conferindo seleção...',
        'Preparando arquivos':'Organizando arquivos...',
        'Excluindo arquivos':'Excluindo arquivos...',
        'Verificando ROM':'Verificando o jogo...',
        'Verificando SAVE':'Verificando saves...',
        'Copiando ROM':'Copiando o jogo...',
        'Copiando SAVE':'Copiando saves...',
        'Verificando texto':'Verificando logs...',
        'Copiando log':'Copiando logs...',
        'Extraindo arquivos...':'Extraindo arquivos...',
        'Verificando conteúdo...':'Verificando conteúdo...',
        'Lendo arquivos do pacote...':'Verificando conteúdo...',
        'Lendo pastas e arquivos...':'Lendo pastas e arquivos...',
        'Preparando extração...':'Preparando extração...',
        'Verificando arquivos extraídos...':'Verificando arquivos extraídos...',
        'Procurando arquivos...':'Procurando arquivos...','Publicando arquivos...':'Publicando arquivos...',
    }
    detail=st.detail
    generic={
        'Controles bloqueados':'Aguarde um momento.',
        'Originais já verificados no destino':'A cópia dos jogos foi conferida.',
        'SHA-256 confere':'Arquivo conferido.',
        'Capacidade e origem verificadas':'Cartão pronto.',
        'Aguarde os hashes dos arquivos':'Conferindo os arquivos selecionados.',
        'Sem total mensurável nesta etapa':'Aguarde um momento.',
        'Verificando estado final':'Aguarde um momento.',
        'Lendo transações recuperáveis':'Buscando jogos que podem voltar.',
        'Conferindo arquivos e conflitos':'Conferindo os jogos selecionados.',
    }
    detail=generic.get(detail,detail)
    for prefix in ('Releitura SHA-256: ','SOURCE_REMOVED ','Verificando ','Lendo '):
        if detail.startswith(prefix):detail=detail[len(prefix):];break
    # Technical messages remain in audit logs, not on the screen.
    known = {'Lendo cartoes...','Procurando jogos...','Carregando jogos...','Verificando arquivos...',
             'Verificando seleção...','Preparando operação...','Conferindo jogos da lixeira...','Salvando idioma...','Salvando configurações...','Lendo datas dos arquivos...','Carregando logs...','Lendo diagnóstico...','Lendo log...','Verificando logs...','Copiando logs...','Extraindo arquivos...','Verificando conteúdo...','Lendo pastas e arquivos...','Preparando extração...','Verificando arquivos extraídos...'}
    phase = mapping.get(phase,phase)
    if phase not in mapping.values() and phase not in known:
        phase = 'Excluindo arquivos...' if 'exclu' in phase.lower() or 'remov' in phase.lower() else 'Verificando arquivos...'
    if detail not in generic.values() and phase!='Procurando arquivos...':detail='Aguarde um momento.'
    return phase,detail

def friendly_error(raw):
    import unicodedata
    s=''.join(c for c in unicodedata.normalize('NFD',raw.casefold()) if not unicodedata.combining(c))
    if 'extracao anterior pendente' in s:return 'Extração anterior pendente. Consulte os logs; não apague o estágio.'
    if any(k in s for k in ('badzipfile','readerror','badgzipfile','invalid header','zip invalido','tar comprimido truncado','bad crc','crc-32','eoferror')):return 'O arquivo compactado está danificado ou incompleto.'
    if any(k in s for k in ('rom identica','rom identico','jogo identico','rom ausente','jogo ausente','jogo correspondente','rom no destino')):return 'O mesmo jogo, sem diferenças, deve estar no cartão de destino.'
    if any(k in s for k in ('save ambigu','save nao regular','save compartilhado','associacoes ambiguas')):return 'Não foi possível associar o save com segurança. Ele não será alterado.'
    if any(k in s for k in ('fat32','4 gib','4gb','4 gb')):return 'O arquivo extraído excede o limite de tamanho do FAT32.'
    if any(k in s for k in ('descompactador','unsupported_parser','formato nao suportado')):return 'Descompactador indisponível nesta versão.'
    if any(k in s for k in ('multipart','multivolume','partes divididas')):return 'Arquivos divididos não podem ser extraídos automaticamente.'
    if any(k in s for k in ('criptograf','encript','encrypted','senha')):return 'Arquivos protegidos por senha não são suportados.'
    if any(k in s for k in ('traversal','caminho inseguro','caminho absoluto','caminho do arquivo nao permitido','entrada insegura','nome ambiguo','nome de arquivo ambiguo','nome duplicado','nomes repetidos','conflito de nome','nome reservado')):return 'O pacote contém caminhos ou nomes inseguros. Nada será extraído.'
    if 'arquivo ou pasta de destino ja existe' in s:return 'Já existe um arquivo ou pasta com esse nome. Nada será substituído.'
    if 'espaco insuficiente' in s:return 'Não há espaço suficiente no cartão. Libere espaço e tente novamente.'
    if any(k in s for k in ('ja existe','conflito','destino mudou','sobrescrever')):return 'Já existe um arquivo com esse nome no outro cartão. Ele não será substituído.'
    if any(k in s for k in ('mudou','desatualizada','revisao ausente','hash mudou')):return 'Os arquivos mudaram. Volte e selecione os jogos novamente.'
    if any(k in s for k in ('montagem','montagens','gravavel','cartao nao','mount','findmnt','mmcblk','so leitura')):return 'Não foi possível acessar o cartão. Confira se ele está conectado corretamente.'
    if any(k in s for k in ('protegido','referencia externa','descritor','link','biblioteca fora','agrupamento')):return 'Este jogo tem arquivos que precisam ficar juntos ou protegidos. A ação foi interrompida.'
    if any(k in s for k in ('permission','permissao','errno 13','acesso negado')):return 'Não foi possível acessar os arquivos. Confira o cartão e tente novamente.'
    return 'Não foi possível completar esta operação. Confira os jogos e o cartão.'

class LiveView(View):
    """Main-thread-only renderer; backend Status events are truthful counters."""
    language='pt'
    def text(self,x,y,value,*args,**kwargs):
        return super().text(x,y,tr(self.language,value),*args,**kwargs)
    def draw(self,m,now=0):
        self.language=m.language
        colors=themes.palette(m.theme)
        globals().update(colors)
        for key,value in colors.items():setattr(cg,key,value)
        s=self.s;s.clear()
        for y in range(0,H,4):
            q=int(6*(1-y/H));s.fill(0,y,W,4,tuple(min(255,c+q) for c in BG))
        s.emblem(12,6,64);self.text(76,11,'CORVINO','title',WHITE)
        self.text(76,41,'M A N A G E R   /   R36S','small',LILAC)
        self.pill(480,16,142,'TESTE ISOLADO' if m.fixture else 'MODO REAL',GOLD if m.fixture else RED)
        s.line(16,72,624,72,BORDER)
        for i in range(2):
            self.live_card(16+i*310,80,m,i)
        if m.screen=='home':self.home(m)
        elif m.screen=='settings':self.settings(m)
        elif m.screen=='theme':self.theme_menu(m)
        elif m.screen=='sort':self.sort_menu(m)
        elif m.screen=='system':self.system_menu(m)
        elif m.screen=='archive_entry':self.archive_entry_view(m)
        elif m.screen=='archive_scan_card':self.archive_scan_card_view(m)
        elif m.screen=='archive_results':self.index_results(m,True)
        elif m.screen=='archive_extract_mode':self.archive_extract_mode_view(m)
        elif m.screen=='search_menu':self.search_menu_view(m)
        elif m.screen=='search_keyboard':self.keyboard_view(m)
        elif m.screen=='search_results':self.index_results(m,False)
        elif m.screen=='search_detail':self.search_detail_view(m)
        elif m.screen in ('archive_source','archive_dest'):self.archive_cards(m)
        elif m.screen in ('archive_browse','archive_dest_browse'):self.archive_browser(m)
        elif m.screen=='archive_info':self.archive_info(m)
        elif m.screen=='archive_review':self.archive_review(m)
        elif m.screen in ('archive_confirm','archive_armed'):self.archive_confirm(m)
        elif m.screen=='archive_result':self.archive_result_view(m)
        elif m.screen=='system_diag':self.system_diagnostics(m)
        elif m.screen=='system_logs':self.system_log_list(m)
        elif m.screen=='system_view':self.system_log_view(m)
        elif m.screen=='system_review':self.system_review(m)
        elif m.screen in ('system_confirm','system_armed'):self.system_confirm(m)
        elif m.screen=='system_result':self.system_result(m)
        elif m.screen=='saves':self.save_menu(m)
        elif m.screen=='language':self.language_menu(m)
        elif m.screen=='direction':self.direction(m)
        elif m.screen=='systems':self.systems(m)
        elif m.screen=='games':self.games(m)
        elif m.screen=='mode':self.mode(m)
        elif m.screen=='trash':self.trash(m)
        elif m.screen=='review':self.review(m)
        elif m.screen in ('confirm','armed'):self.confirm(m)
        elif m.screen=='busy':self.busy(m,now)
        elif m.screen in ('result','error'):self.result(m)
        self.footer(m)
    def live_card(self,x,y,m,i):
        s=self.s;active=i==m.source and m.screen not in ('home','result','error')
        s.panel(x,y,298,73,PANEL2 if active else PANEL,LILAC if active else BORDER)
        label='TF1' if i==0 else 'TF2'
        self.text(x+10,y+5,label,'heading')
        state='EM OPERAÇÃO' if m.critical else ('SOMENTE LEITURA' if i==0 else 'GRAVÁVEL')
        self.text(x+287,y+8,state,'small',GOLD if m.critical else GREEN if i==0 else MUTED,align='right')
        if i<len(m.cards):
            c=m.cards[i]
            self.text(x+10,y+32,mb.human_bytes(c.free)+' livres','bodybold',GREEN,maxw=190)
            self.text(x+287,y+34,f'{c.total/(1024**3):.1f} GiB total','small',MUTED,align='right')
            s.fill(x+11,y+57,276,7,DIM)
            used=round(276*(c.total-c.free)/max(1,c.total))
            s.fill(x+11,y+57,used,7,PURPLE);s.fill(x+11+used,y+57,276-used,7,GREEN)
        else:self.text(x+10,y+36,'Lendo capacidade...','small',MUTED)
    def home(self,m):
        self.section('GERENCIAR JOGOS','Selecione uma operação')
        accents=themes.action_colors(m.theme)
        for pos,i in enumerate(HOME_LEFT):
            name,desc,kind=ACTIONS[i]
            self.home_tile(16,210+pos*42,314,39,name,desc,m.cursor==i,accents[kind])
        self.s.emblem(350,208,48)
        self.text(406,214,'CORVINO LAB','bodybold',GOLD)
        self.text(406,236,'Apoiar projeto','small',MUTED)
        for pos,i in enumerate(HOME_RIGHT):
            name,desc,kind=ACTIONS[i]
            self.home_tile(340,264+pos*46,284,43,name,desc,m.cursor==i,accents[kind])
        self.text(482,405,Raw('github.com/ShadCorvino/r36s-performance-lab'),'small',MUTED,align='center',maxw=280)
    def home_tile(self,x,y,w,h,name,subtitle,selected,accent):
        self.s.panel(x,y,w,h,PANEL2 if selected else PANEL,WHITE if selected else BORDER)
        self.s.fill(x,y,5 if selected else 3,h,accent)
        self.text(x+13,y+1,name,'bodybold',accent,maxw=w-24)
        self.text(x+13,y+20,subtitle,'small',MUTED,maxw=w-24)
    def save_menu(self,m):
        self.section('GERENCIAR SAVES','Escolha o que quer transferir')
        for i,(label,action,scope) in enumerate(SAVE_ACTIONS):
            self.row(16,211+i*38,608,35,label,None,m.cursor==i,kind=action)
        self.text(20,369,'Saves com nome exato; pastas especiais não incluídas.', 'small',GREEN)
        self.text(20,389,'Saves compartilhados (ex.: VMU) ficam onde estão.', 'small',GREEN)
        self.text(20,409,'Save states precisam do mesmo emulador/core.', 'small',GOLD)
    def settings(self,m):
        self.section('CONFIGURAÇÕES / SETTINGS','Escolha o que deseja alterar')
        self.row(16,213,608,56,'Idioma / Language',Raw(LANG_NAMES[m.language]),m.cursor==0)
        self.row(16,278,608,56,'Tema / Theme',themes.NAMES[m.theme],m.cursor==1)
        self.row(16,343,608,56,'Ferramentas do sistema','Diagnóstico e logs',m.cursor==2)
    def system_menu(self,m):
        self.section('FERRAMENTAS DO SISTEMA','Diagnóstico e logs')
        rows=(('DIAGNÓSTICO','RAM, ZRAM, temperatura e cartões'),('VER LOGS','Somente leitura'),('EXPORTAR LOGS','Copiar textos para uma pasta no TF2'),('EXTRAIR ARQUIVOS','Localizar e extrair arquivos compactados'))
        for i,(name,sub) in enumerate(rows):self.row(16,211+i*46,608,43,name,sub,m.cursor==i)
        self.text(20,402,'Nenhuma alteração no sistema ou no modo Foco.','small',GREEN,maxw=607)
    def archive_entry_view(self,m):
        self.section('EXTRAIR ARQUIVOS','Escolha como localizar o pacote')
        self.row(16,215,608,69,'BUSCAR POR PASTAS','Navegar pelo cartão',m.cursor==0)
        self.row(16,295,608,69,'LISTAR ARQUIVOS COMPACTADOS','Busca automática nos cartões escolhidos',m.cursor==1)
        self.text(20,396,'A busca não altera arquivos.','small',GREEN)
    def archive_scan_card_view(self,m):
        self.section('ARQUIVOS COMPACTADOS','Escolha onde buscar')
        for i,label in enumerate(CARD_LABELS):self.row(16,216+i*52,608,46,label,None,m.cursor==i)
        self.text(20,393,'B pode cancelar a leitura.','small',GREEN)
    def archive_extract_mode_view(self,m):
        self.section('COMO EXTRAIR?',Raw(m.archive_card+':/'+m.archive_dir))
        self.row(16,216,608,59,'NOVA PASTA (RECOMENDADO)','Cria uma pasta com o nome do pacote',m.cursor==0)
        self.row(16,287,608,59,'EXTRAIR AQUI','Usa a pasta escolhida; sem substituir arquivos',m.cursor==1)
        self.text(20,370,'Extrair aqui exige espaço para duas cópias temporárias.','small',GREEN,maxw=607)
        self.text(20,393,'Se já existir um nome, a operação será bloqueada.','small',GREEN,maxw=607)
    def search_menu_view(self,m):
        self.section('BUSCAR ARQUIVOS','Escolha os filtros e procure pelo nome')
        platform=m.search_platforms[m.search_platform]
        pname='Todas as plataformas' if platform=='all' else 'Outras pastas' if platform=='other' else 'Ports' if platform=='ports' else ct.SYSTEMS[platform][0] if platform in ct.SYSTEMS else Raw(platform[7:])
        rows=(('Cartão',CARD_LABELS[m.search_card]),('Tipo',SEARCH_CATEGORY_LABELS[m.search_category]),
              ('Plataforma',pname),('PESQUISAR',None),('ATUALIZAR ÍNDICE',None))
        for i,(label,sub) in enumerate(rows):
            y=208+i*39
            self.row(16,y,608,37,label,None,m.cursor==i)
            if sub:self.text(606,y+8,sub,'small',GREEN,align='right',maxw=390)
        self.text(20,409,'A ou ← →: filtros. Y: procurar plataformas novas.','small',GREEN,maxw=607)
    def keyboard_view(self,m):
        self.section('DIGITE O NOME','Use as setas e A; X para ver resultados')
        self.s.panel(16,211,608,37,PANEL2,BORDER)
        self.text(27,220,Raw(m.search_edit or '_'),'bodybold',WHITE,maxw=580)
        for i,k in enumerate(m.keys()):
            row,col=divmod(i,8);x=16+col*76;y=252+row*24
            self.s.panel(x,y,72,23,PANEL2 if m.cursor==i else PANEL,PURPLE if m.cursor==i else BORDER)
            label={'SPACE':'ESPAÇO','DEL':'APAGAR','CLEAR':'LIMPAR','LATIN':'ABC','CYRILLIC':'АБВ'}.get(k,k)
            self.text(x+36,y+2,label,'small',WHITE,align='center',maxw=68)
        self.text(20,405,'Busca sem acentos. Vazio: listar todos os arquivos.','small',GREEN,maxw=607)
    def index_results(self,m,is_archive):
        index=m.archive_listing if is_archive else m.search_index
        hits=m.archive_results if is_archive else m.search_results
        subtitle=(str(len(hits))+' '+tr(m.language,'resultado(s)'))+(' • '+m.search_query if not is_archive and m.search_query else '')
        self.section('ARQUIVOS COMPACTADOS' if is_archive else 'RESULTADOS DA BUSCA',Raw(subtitle))
        for row,i in enumerate(self.visible(m.cursor,hits,4)):
            h=hits[i];extra=(h.format+' • '+tr(m.language,self.archive_reason(h.archive_entry()))) if is_archive else '/'.join(tr(m.language,SEARCH_CATEGORY_LABELS[SEARCH_CATEGORIES.index(k)]) for k in h.categories)
            parent=h.relative.rpartition('/')[0]
            self.row(16,211+row*42,608,40,Raw(h.name),Raw(h.card+' • '+mb.human_bytes(h.size)+' • '+extra+' • /'+parent),m.cursor==i)
        if not hits:self.text(20,245,'Nenhum arquivo encontrado.','small',MUTED)
        if hits and is_archive:
            h=hits[m.cursor]
            self.text(20,384,Raw(h.format+' • '+mb.human_bytes(h.size)+' • '+tr(m.language,self.archive_reason(h.archive_entry()))),'small',GREEN,maxw=605)
        if index and (index.limited or index.skipped):
            self.text(20,405,'Lista parcial: algumas pastas não puderam ser lidas.','small',GOLD,maxw=605)
        else:self.text(20,405,'Y: detalhes e caminho completo.' if is_archive else 'X: mudar a busca.','small',GREEN,maxw=605)
    def search_detail_view(self,m):
        h=m.search_detail
        self.section('DETALHES DO ARQUIVO',Raw(h.name))
        self.s.panel(16,213,608,189,PANEL,BORDER)
        self.text(28,225,Raw(h.card+' • '+mb.human_bytes(h.size)),'bodybold',WHITE)
        path=h.card+':/'+h.relative;lines=[]
        while path:
            n=1
            while n<len(path) and self.s.measure(path[:n+1],'small')<=578:n+=1
            lines.append(path[:n]);path=path[n:]
        start=min(m.search_detail_page,max(0,len(lines)-6))
        for i,line in enumerate(lines[start:start+6]):self.text(28,255+i*17,Raw(line),'small',WHITE,maxw=578)
        if len(lines)>6:self.text(28,357,Raw(f'{start+1}–{min(start+6,len(lines))}/{len(lines)} ↑↓'),'small',GOLD,maxw=578)
        self.text(28,375,'A: escolher arquivo para extração.' if 'archive' in h.categories else 'Somente localização. Use o menu para transferir.','small',GREEN,maxw=578)
    def archive_cards(self,m):
        source=m.screen=='archive_source'
        self.section('ESCOLHER CARTÃO DE ORIGEM' if source else 'ESCOLHER CARTÃO DE DESTINO','Arquivos compactados' if source else Raw(m.archive_selected.name))
        for i,card in enumerate(('TF1','TF2')):
            sub='Pasta de origem' if source else (mb.human_bytes(m.cards[i].free)+' livres' if i<len(m.cards) else 'Lendo capacidade...')
            self.row(16,219+i*75,608,63,card,sub,m.cursor==i)
        self.text(20,390,'Selecione o cartão e navegue por suas pastas.' if source else 'Arquivos existentes não serão substituídos.','small',GREEN,maxw=607)
    def archive_reason(self,e):
        if e.kind=='directory':return 'Pasta'
        return {'supported':'Suportado','unsupported_parser':'Descompactador indisponível','multipart':'Possível arquivo dividido','folder':'Pasta'}.get(e.reason,'Não suportado')
    def archive_browser(self,m):
        dest=m.screen=='archive_dest_browse';path=m.archive_card+':/'+m.archive_dir
        self.section('PASTA DE DESTINO' if dest else 'ARQUIVOS COMPACTADOS',Raw(path))
        entries=m.archive_entries
        if dest:
            self.row(16,211,608,32,'USAR ESTA PASTA',None,m.cursor==0)
            focus=max(0,m.cursor-1);start=246;count=3
        else:focus=m.cursor;start=211;count=4
        for row,i in enumerate(self.visible(focus,entries,count)):
            e=entries[i];selected=m.cursor==i+(1 if dest else 0)
            desc='Pasta' if e.kind=='directory' else Raw(str(e.format)+' • '+mb.human_bytes(e.size)+' • '+tr(m.language,self.archive_reason(e)))
            self.row(16,start+row*44,608,42,Raw(e.name),desc,selected)
        if not entries:self.text(20,start+35,'Nenhuma subpasta.' if dest else 'Nenhuma pasta ou arquivo compactado encontrado.','small',MUTED,maxw=605)
        self.text(20,403,'X: usar esta pasta de destino.' if dest else 'ZIP/TAR: extração; RAR/7z e partes: confira o suporte.','small',GREEN,maxw=607)
    def archive_info(self,m):
        e=m.archive_selected;self.section('ARQUIVO INDISPONÍVEL',Raw(e.name))
        self.s.panel(16,213,608,177,PANEL,BORDER)
        self.text(28,228,Raw(str(e.format)+' • '+mb.human_bytes(e.size)),'bodybold',WHITE)
        self.text(28,266,self.archive_reason(e),'bodybold',GOLD,maxw=578)
        self.text(28,304,'Não será extraído nem modificado.','body',GREEN,maxw=580)
        self.text(28,345,'Use um formato suportado ou descompacte no computador.','small',GREEN,maxw=578)
    def archive_review(self,m):
        p=m.archive_plan;self.section('CONTEÚDO DO PACOTE',Raw(m.archive_selected.name))
        for row,i in enumerate(self.visible(m.cursor,p.members,4)):
            e=p.members[i];self.row(16,210+row*31,608,29,Raw(e.name),None,m.cursor==i,tag=mb.human_bytes(e.size) if e.kind!='directory' else 'Pasta')
        self.text(20,342,'Tamanho final: '+mb.human_bytes(p.logical_bytes),'small',GREEN)
        self.text(20,361,Raw(tr(m.language,'Espaço necessário: ' + mb.human_bytes(p.required_bytes))+' • '+tr(m.language,'Livre: '+mb.human_bytes(p.free))),'small',GREEN,maxw=607)
        self.text(20,380,Raw(p.dst_card+':/'+('/'.join(x for x in (p.dst_relative,p.output_name) if x))),'small',WHITE,maxw=607)
        self.text(20,404,'Extrair aqui; original preservado.' if p.mode=='direct' else 'O arquivo original será mantido.','small',GREEN)
    def archive_confirm(self,m):
        armed=m.screen=='archive_armed';p=m.archive_plan
        self.section('ÚLTIMA CONFIRMAÇÃO' if armed else 'CONFIRMAR EXTRAÇÃO?',mb.human_bytes(p.logical_bytes))
        self.s.panel(16,213,608,160,PANEL,BORDER)
        self.text(28,225,Raw(p.src_card+' → '+p.dst_card),'bodybold',WHITE)
        self.text(28,252,Raw('/'.join(x for x in (p.dst_relative,p.output_name) if x)),'small',GREEN,maxw=578)
        self.text(28,282,'Extrair aqui; nada será substituído.' if p.mode=='direct' else 'Será criada uma nova pasta; nada será substituído.','small',GREEN,maxw=578)
        self.text(28,306,'O arquivo original será mantido.','small',GREEN,maxw=578)
        self.text(28,330,'Não desligue o console durante a gravação.','small',GOLD,maxw=578)
        if armed:
            self.text(320,382,'START PARA CONFIRMAR','heading',GOLD,align='center')
            self.text(320,410,'B: voltar sem extrair.','small',MUTED,align='center')
        else:
            for i,label in enumerate(('VOLTAR','CONTINUAR')):
                x=16+i*308;self.s.panel(x,382,300,40,PANEL2 if m.cursor==i else PANEL,PURPLE if m.cursor==i else BORDER)
                self.text(x+150,389,label,'bodybold',WHITE,align='center')
    def archive_result_view(self,m):
        p=m.archive_result;self.section('EXTRAÇÃO CONCLUÍDA','Arquivo original preservado')
        self.s.panel(16,213,608,197,PANEL,GREEN)
        self.text(28,229,f'{p["files"]} arquivo(s) • {mb.human_bytes(p["bytes"])}','bodybold',GREEN)
        path=str(p['path']);lines=[]
        while path:
            i=1
            while i<len(path) and self.s.measure(path[:i+1],'small')<=578:i+=1
            lines.append(path[:i]);path=path[i:]
        for i,line in enumerate(lines[:3]):self.text(28,258+i*17,Raw(line),'small',WHITE,maxw=578)
        self.text(28,315,'Arquivos extraídos e conferidos.','body',GREEN)
        if p.get('stage_cleanup_pending'):self.text(28,332,'Arquivos temporários preservados; veja o log.','small',GOLD,maxw=578)
        self.text(28,360,Raw(Path(p['log']).name),'small',MUTED,maxw=578)
    def system_diagnostics(self,m):
        self.section('DIAGNÓSTICO','Estado observado agora')
        for row,i in enumerate(self.visible(m.cursor,m.system_report.rows,5)):
            label,value=m.system_report.rows[i]
            self.s.panel(16,213+row*29,608,27,PANEL2 if i==m.cursor else PANEL,BORDER)
            self.text(27,217+row*29,label,'small',WHITE,maxw=185)
            self.text(218,217+row*29,Raw(tr(m.language,value)),'small',GREEN,maxw=399)
        if m.system_report.rows:
            label,value=m.system_report.rows[m.cursor]
            words=tr(m.language,value).split();line='';lines=[]
            for word in words:
                candidate=(line+' '+word).strip()
                if self.s.measure(candidate,'small')>590 and line:lines.append(line);line=word
                else:line=candidate
            if line:lines.append(line)
            for i,line in enumerate(lines[:2]):self.text(20,374+i*17,Raw(line),'small',GREEN,maxw=606)
        self.text(20,410,'A atualiza; os dados podem mudar com o tempo.','small',MUTED,maxw=606)
    def system_log_list(self,m):
        export=m.log_mode=='export';self.section('EXPORTAR LOGS' if export else 'VER LOGS','TF2: ports/Corvino/logs/')
        n=len(m.system_logs);start=246 if export else 212
        if export:self.row(16,212,608,30,'CONTINUAR',None,m.cursor==n,tag=f'{len(m.log_marked)} selecionado(s)')
        for row,i in enumerate(self.visible(min(m.cursor,max(0,n-1)),m.system_logs,5 if export else 6)):
            obj=m.system_logs[i];self.row(16,start+row*30,608,28,Raw(obj.name),None,m.cursor==i,mark=('yes' if i in m.log_marked else 'no') if export else False,tag=mb.human_bytes(obj.size))
        if not n:self.text(20,start+30,'Nenhum log de texto encontrado.','body',MUTED,maxw=607)
        self.text(20,403,'Exportar mantém os logs originais.' if export else 'O conteúdo é apenas texto; nada será executado.','small',GREEN,maxw=607)
    def system_log_view(self,m):
        v=m.system_view;self.section('LOG DE TEXTO',Raw(v.name))
        self.s.panel(16,212,608,185,PANEL,BORDER)
        for j,line in enumerate(v.lines[m.cursor:m.cursor+10]):
            self.text(24,219+j*17,Raw(line[m.log_col:]),'small',WHITE,maxw=585)
        n=len(v.lines);prefix='Trecho final do log' if v.truncated else 'Linhas'
        self.text(20,402,Raw(tr(m.language,prefix)+f' {min(m.cursor+1,n)}-{min(m.cursor+10,n)}/{n}'), 'small',GREEN)
    def system_review(self,m):
        p=m.system_plan;self.section('LOGS ESCOLHIDOS',mb.human_bytes(p.logical_bytes))
        for row,i in enumerate(self.visible(m.cursor,p.entries,5)):
            self.row(16,212+row*30,608,28,Raw(p.entries[i].name),None,m.cursor==i,tag=mb.human_bytes(p.entries[i].size))
        self.text(20,373,'Destino: TF2/ports/Corvino/logs/exports/','small',GREEN,maxw=608)
        self.text(20,395,'Os originais serão mantidos; somente texto será copiado.','small',GREEN,maxw=608)
    def system_confirm(self,m):
        armed=m.screen=='system_armed';p=m.system_plan
        self.section('ÚLTIMA CONFIRMAÇÃO' if armed else 'CONFIRMAR EXPORTAÇÃO?',f'{len(p.entries)} arquivo(s) • {mb.human_bytes(p.logical_bytes)}')
        self.s.panel(16,213,608,160,PANEL,BORDER)
        self.text(28,228,'TF2: ports/Corvino/logs/exports/','bodybold',GREEN)
        self.text(28,266,'Os logs originais serão mantidos.','body',GREEN)
        self.text(28,302,'Uma nova pasta será criada para esta exportação.','small',GREEN,maxw=578)
        if armed:
            self.text(320,382,'START PARA CONFIRMAR','heading',GOLD,align='center')
            self.text(320,410,'B: voltar sem exportar.','small',MUTED,align='center')
        else:
            for i,label in enumerate(('VOLTAR','CONTINUAR')):
                x=16+i*308;self.s.panel(x,382,300,40,PANEL2 if m.cursor==i else PANEL,PURPLE if m.cursor==i else BORDER)
                self.text(x+150,389,label,'bodybold',WHITE,align='center')
    def system_result(self,m):
        self.section('EXPORTAÇÃO CONCLUÍDA','Logs originais preservados')
        p=m.system_outcome;self.s.panel(16,213,608,197,PANEL,GREEN)
        self.text(28,228,'TF2: ports/Corvino/logs/exports/','bodybold',GREEN)
        self.text(28,264,Raw(Path(p['path']).name),'body',WHITE,maxw=574)
        self.text(28,307,f'{p["files"]} arquivo(s) • {mb.human_bytes(p["bytes"])}','small',GREEN)
        self.text(28,349,'Abra esta pasta do TF2 para encontrar as cópias.','small',GREEN,maxw=576)
    def theme_menu(self,m):
        self.section('ESCOLHER TEMA','A: aplicar e salvar')
        for i,theme in enumerate(settings.THEMES):
            colors=themes.palette(theme)
            self.row(16,212+i*48,608,43,themes.NAMES[theme],None,m.cursor==i)
            for j,key in enumerate(('BG','PURPLE','GREEN','GOLD')):self.s.fill(455+34*j,222+i*48,26,22,colors[key])
            if theme==m.theme:self.text(445,225+i*48,'Ativo','small',GREEN,align='right')
    def language_menu(self,m):
        self.section('IDIOMA / LANGUAGE','Selecione o idioma')
        for i,lang in enumerate(settings.LANGUAGES):
            self.row(16,211+i*30,608,28,Raw(LANG_NAMES[lang]),None,m.cursor==i,tag='✓' if m.language==lang else None)
    def direction(self,m):
        transfer=m.action in ('copy','move')
        self.section('ESCOLHER DIREÇÃO' if transfer else 'ESCOLHER CARTÃO',m.save_title if m.save_scope else m.action_label+' jogos')
        for i in range(2):
            src='TF1' if i==0 else 'TF2';dst='TF2' if i==0 else 'TF1'
            label=src+'  →  '+dst if transfer else src
            sub=('Destino: '+mb.human_bytes(m.cards[1-i].free)+' livres' if transfer and len(m.cards)==2
                 else 'Origem dos jogos' if m.action=='delete' else 'Origem da lixeira')
            self.row(16,217+i*78,608,64,label,sub,m.cursor==i,kind='move' if m.action=='restore' else m.action)
        self.text(20,387,'Somente saves: o mesmo jogo deve existir no destino.' if m.save_scope=='saves' else 'Você poderá conferir os jogos antes de confirmar.','small',GREEN,maxw=607)
    @staticmethod
    def visible(cursor,items,n=6):
        top=min(max(0,cursor-n//2),max(0,len(items)-n))
        return range(top,min(top+n,len(items)))
    def systems(self,m):
        self.section('BIBLIOTECAS',m.src+'  /  '+m.save_title if m.save_scope else f'{m.src}  /  {m.action_label} jogos')
        for row,i in enumerate(self.visible(m.cursor,m.systems)):
            k=m.systems[i]
            self.row(16,213+row*32,608,29,ct.SYSTEMS[k][0],None,m.cursor==i)
        if not m.systems:self.text(24,230,'Nenhuma biblioteca reconhecida neste cartão.','body',MUTED)
        self.text(20,409,f'{len(m.systems)} sistemas • Ports não habilitados nesta versão.','small',MUTED,maxw=607)
    def games(self,m):
        self.section(ct.SYSTEMS[m.kind][0].upper(),f'{len(m.marked)} selecionado(s)' if m.save_scope else f'{m.src}  /  {m.action_label}  •  {len(m.marked)} selecionado(s)  •  {mb.human_bytes(m.size)}')
        n=len(m.games)
        self.row(16,212,608,30,'CONTINUAR',None,m.cursor==n,tag=f'{len(m.marked)} selecionado(s)')
        if not m.marked:self.text(180,218,'Selecione pelo menos um jogo','small',MUTED,maxw=270)
        focus=min(m.cursor,max(0,n-1))
        for row,i in enumerate(self.visible(focus,m.games,5)):
            g=m.games[i]
            self.row(16,248+row*30,608,28,Raw(g.name),None,m.cursor==i,mark='yes' if i in m.marked else 'no',tag=None if m.save_scope else mb.human_bytes(g.size))
        if not m.games:self.text(24,260,'Nenhum jogo com save exclusivo encontrado.' if m.save_scope else 'Nenhum jogo disponível para esta ação.','body',MUTED)
        self.text(20,403,{'name':'Ordem: nome','size':'Ordem: maior tamanho','modified':'Ordem: data do arquivo'}[m.sort_mode],'small',GREEN,maxw=607)
        if m.sort_mode=='modified' and not m.save_scope:self.text(20,385,'Datas desconhecidas ficam no final. Não é histórico de jogo.','small',MUTED,maxw=607)
        if m.save_scope:self.text(20,385,'O tamanho dos saves aparece na próxima tela.','small',GREEN,maxw=607)
    def sort_menu(self,m):
        self.section('ORDENAR JOGOS','As seleções serão mantidas')
        labels=(('NOME','De A a Z'),('TAMANHO','Maiores primeiro'),('DATA DO ARQUIVO','Mais recentemente modificados'))
        for i,(name,sub) in enumerate(labels):self.row(16,214+i*57,608,52,name,sub,m.cursor==i)
        self.text(20,385,'Tamanho e data referem-se aos arquivos do jogo.' if m.save_scope else 'A ordem muda, mas os jogos selecionados permanecem.','small',GREEN,maxw=607)
        self.text(20,405,'Data do arquivo não indica a última vez jogada.','small',GREEN,maxw=607)
    def mode(self,m):
        self.section('MODO DE EXCLUSÃO',f'{len(m.marked)} jogo(s)  •  {mb.human_bytes(m.size)}')
        rows=[('LIXEIRA','Recuperável; NÃO libera espaço'),('PERMANENTE','Libera espaço; NÃO pode desfazer'),('CANCELAR','Voltar à seleção')]
        for i,(label,sub) in enumerate(rows):
            self.row(16,214+i*60,608,53,label,sub,i==m.cursor,kind='delete' if i==1 else None)
        self.text(20,405,'Lixeira: não libera espaço.','small',GREEN,maxw=607)
    def trash(self,m):
        self.section('LIXEIRA',f'{m.src} • transações recuperáveis')
        for row,i in enumerate(self.visible(m.cursor,m.transactions)):
            ident,kind,size=m.transactions[i]
            self.row(16,213+row*32,608,29,ct.SYSTEMS[kind][0]+' / '+ident[:8],None,m.cursor==i,tag=mb.human_bytes(size))
        if not m.transactions:self.text(24,230,'Nenhuma transação recuperável encontrada.','body',MUTED)
        self.text(20,409,'A restauração não sobrescreve arquivos.','small',GREEN)
    def review(self,m):
        p=m.plan;size=sum(e.size for e in p.entries)
        if m.save_scope:
            self.save_review(m,p);return
        self.section('ARQUIVOS ESCOLHIDOS',f'{m.src}  •  {m.action_label}  •  {len(p.entries)} arquivo(s)  •  {mb.human_bytes(size)}')
        for row,i in enumerate(self.visible(m.cursor,p.entries,5)):
            e=p.entries[i]
            self.row(16,212+row*30,608,28,Raw(e.name),None,m.cursor==i,tag=mb.human_bytes(e.size))
        if isinstance(p,cd.Plan):
            detail='Lixeira: não libera espaço.' if p.mode=='trash' else 'Exclusão permanente. Espaço estimado: '+mb.human_bytes(p.allocated_bytes)+'.'
            color=GREEN if p.mode=='trash' else RED
        elif isinstance(p,mb.TransferPlan):
            detail=f'{p.card} → {p.destination} • {mb.human_bytes(p.available)} livres no destino'
            color=GREEN
        else:detail='Restaurar arquivos sem sobrescrever.';color=GREEN
        self.text(20,371,detail,'small',color,maxw=606)
        self.text(20,391,f'Arquivo {m.cursor+1} de {len(p.entries)} • A para continuar','small',MUTED,maxw=606)
        self.text(20,410,'Saves ficam no cartão de origem.' if isinstance(p,mb.TransferPlan) else 'Saves e configurações ficam no cartão.','small',GREEN)
    def save_review(self,m,p):
        self.section('ARQUIVOS ESCOLHIDOS',m.save_title)
        for row,i in enumerate(self.visible(m.cursor,p.entries,4)):
            e=p.entries[i];label=tr(m.language,'Save' if e.role=='SAVE' else 'Jogo')+': '+e.name
            tag='Já existe igual' if e.outcome=='identical' else mb.human_bytes(e.size)
            self.row(16,212+row*33,608,30,Raw(label),None,m.cursor==i,tag=tag)
        self.text(20,350,f'{p.card} → {p.destination} • {mb.human_bytes(p.logical_bytes)}','small',GREEN)
        self.text(20,369,'Espaço necessário: '+mb.human_bytes(p.required_bytes),'small',GREEN)
        note='O jogo fica onde está; somente os saves serão transferidos.' if p.scope=='saves' else 'O jogo e seus saves exclusivos serão transferidos.'
        self.text(20,389,note,'small',GREEN,maxw=607)
        self.text(20,409,'Arquivos diferentes no destino não serão substituídos.','small',GOLD,maxw=607)
    def confirm(self,m):
        armed=m.screen=='armed';p=m.plan;ds=isinstance(p,cd.Plan);permanent=ds and p.mode=='permanent'
        if m.save_scope:self.save_confirm(m,p,armed);return
        title='ÚLTIMA CONFIRMAÇÃO' if armed else 'CONFIRMAR OPERAÇÃO?'
        self.section(title,f'{m.action_label}   •   {m.src}'+(' → '+m.dst if isinstance(p,mb.TransferPlan) else '')+'  •  '+mb.human_bytes(sum(e.size for e in p.entries)))
        s=self.s;s.panel(16,213,608,160,PANEL,RED if permanent else BORDER)
        self.text(28,221,f'{len(p.entries)} arquivo(s) selecionado(s)','bodybold',RED if permanent else WHITE)
        if ds:self.text(28,249,'PERMANENTE: sem desfazer!' if permanent else 'Lixeira recuperável: não libera espaço.','bodybold',RED if permanent else GREEN)
        elif isinstance(p,mb.TransferPlan):
            self.text(28,249,'Os originais só serão removidos quando a cópia estiver correta.' if p.action=='move' else 'Os originais ficam no cartão de origem.','body',GREEN)
        else:self.text(28,249,'Arquivos existentes não serão substituídos.','body',GREEN)
        for i,e in enumerate(p.entries[:2]):self.text(30,281+i*18,Raw('• '+e.name),'small',MUTED,maxw=568)
        self.text(28,333,'Saves ficam no cartão de origem.' if isinstance(p,mb.TransferPlan) else 'Saves e configurações ficam no cartão.','small',GOLD,maxw=578)
        if armed:
            self.text(320,382,'START PARA CONFIRMAR','heading',RED if permanent else GOLD,align='center')
            self.text(320,410,'B: voltar sem alterar os jogos.','small',MUTED,align='center')
        else:
            for i,label in enumerate(('VOLTAR','CONTINUAR')):
                x=16+i*308
                s.panel(x,382,300,40,PANEL2 if m.cursor==i else PANEL,
                        RED if permanent and i==1 and m.cursor==i else PURPLE if m.cursor==i else BORDER)
                self.text(x+150,389,label,'bodybold',RED if permanent and i==1 else WHITE,align='center')
    def save_confirm(self,m,p,armed):
        self.section('ÚLTIMA CONFIRMAÇÃO' if armed else 'CONFIRMAR OPERAÇÃO?',m.save_title)
        self.s.panel(16,213,608,160,PANEL,BORDER)
        self.text(28,225,f'{p.card} → {p.destination} • {mb.human_bytes(p.logical_bytes)}','bodybold',WHITE)
        self.text(28,255,'Somente saves exclusivos.' if p.scope=='saves' else 'Jogo + saves exclusivos.','body',GREEN)
        self.text(28,281,'Originais serão removidos após conferir o destino.' if p.action=='move' else 'Os originais serão mantidos no cartão de origem.','small',GOLD if p.action=='move' else GREEN,maxw=578)
        self.text(28,306,'O jogo não será movido.' if p.scope=='saves' else 'Saves compartilhados não serão alterados.','small',GREEN)
        self.text(28,333,'Arquivos diferentes no destino não serão substituídos.','small',GREEN,maxw=578)
        if armed:
            self.text(320,382,'START PARA CONFIRMAR','heading',GOLD,align='center')
            self.text(320,410,'B: voltar sem alterar os jogos.','small',MUTED,align='center')
        else:
            for i,label in enumerate(('VOLTAR','CONTINUAR')):
                x=16+i*308;self.s.panel(x,382,300,40,PANEL2 if m.cursor==i else PANEL,PURPLE if m.cursor==i else BORDER)
                self.text(x+150,389,label,'bodybold',WHITE,align='center')
    def busy(self,m,now):
        st=m.status or mb.Status('Processando...')
        phase,detail=friendly_progress(st)
        title='CANCELANDO...' if m.cancel_notice else phase.upper()
        self.section(title,'Não desligue o console' if m.critical else 'Aguarde um momento')
        s=self.s;s.panel(16,213,608,198,PANEL,BORDER)
        self.text(29,225,Raw(detail) if phase=='Procurando arquivos...' else detail,'body',MUTED,maxw=580)
        x,y,w=29,286,582;s.fill(x,y,w,20,BORDER)
        if st.total is None or st.completed is None or st.total<=0:
            length=100;offset=int((now*135)%(w+length))-length
            left=max(0,offset);right=min(w,offset+length)
            if right>left:s.fill(x+left,y,right-left,20,PURPLE)
            self.text(x,312,'Aguarde, ainda estamos trabalhando...','small',MUTED)
        else:
            done=w*st.completed//st.total;s.fill(x,y,done,20,PURPLE)
            self.text(611,312,f'{100*st.completed//st.total}%','bodybold',GOLD,align='right')
            if st.unit=='bytes':detail=f'{mb.human_bytes(st.completed)} / {mb.human_bytes(st.total)}'
            else:detail=f'{st.completed} / {st.total} {st.unit}'
            self.text(x,316,detail,'small',MUTED)
        msg=('Não desligue o console até terminar.' if m.critical else
             'Cancelando, aguarde um momento.' if m.cancel_notice else 'B: cancelar enquanto for possível.')
        self.text(x,376,msg,'small',GOLD if m.critical else GREEN,maxw=580)
    def result(self,m):
        err=m.screen=='error';self.section('INTERROMPIDO' if err else 'OPERAÇÃO CONCLUÍDA','Veja o que aconteceu.' if err else 'Confira o espaço livre nos cartões.')
        s=self.s;s.panel(16,214,608,197,PANEL,RED if err else GREEN)
        if err:
            words=tr(self.language, 'Não foi possível salvar as configurações. Confira o cartão.' if m.job in ('save_language','save_theme') else friendly_error(m.detail)).split();lines=[];line=''
            for word in words:
                cand=line+' '+word if line else word
                if self.s.measure(cand,'body')>572 and line:lines.append(line);line=word
                else:line=cand
            if line:lines.append(line)
            for i,line in enumerate(lines[:4]):self.text(28,230+i*25,Raw(line),'body',RED,maxw=575)
            self.text(28,354,('Extração parcial pode existir; consulte o log.' if m.failed_critical else 'Nenhum arquivo original foi alterado.') if m.job.startswith('archive_') else ('Confira os jogos antes de tentar novamente.' if m.failed_critical else 'Nenhum jogo foi alterado nesta tentativa.'),'small',GOLD,maxw=575)
        else:
            r=m.outcome;self.text(320,230,'OK','title',GREEN,align='center')
            self.text(320,278,f'{r["files"]} arquivo(s) • {mb.human_bytes(r["bytes"])}','heading',WHITE,align='center',maxw=578)
            detail='Saves transferidos e conferidos.' if r.get('scope')=='saves' else 'Jogo e saves transferidos e conferidos.' if r.get('scope')=='game+saves' else 'Arquivos conferidos com sucesso.'
            if r.get('mode')=='trash':detail='Arquivos na lixeira; espaço não liberado.'
            elif r.get('mode')=='permanent':detail='Espaço livre observado: '+mb.human_bytes(r.get('observed_free_delta',0))
            self.text(320,325,detail,'body',GREEN,align='center',maxw=578)
            if 'log' in r:self.text(320,354,Raw(Path(r['log']).name),'small',MUTED,align='center',maxw=578)
            self.text(320,378,'Atualize a biblioteca após voltar.','small',MUTED,align='center')
    def footer(self,m):
        s=self.s;s.line(16,433,624,433,BORDER)
        controls={'home':[('A','Abrir'),('↑↓←→','Navegar'),('SELECT','Sair')],
                  'settings':[('A','Abrir'),('B','Voltar'),('SELECT','Sair')],
                  'theme':[('A','Aplicar'),('B','Voltar'),('SELECT','Sair')],
                  'sort':[('A','Ordenar'),('B','Voltar'),('SELECT','Sair')],
                  'system':[('A','Abrir'),('B','Voltar'),('SELECT','Sair')],
                  'archive_entry':[('A','Abrir'),('B','Voltar'),('SELECT','Sair')],
                  'archive_scan_card':[('A','Escolher'),('B','Voltar'),('SELECT','Sair')],
                  'archive_results':[('A','Escolher'),('Y','Detalhes'),('X','Atualizar'),('B','Voltar'),('SELECT','Sair')],
                  'archive_extract_mode':[('A','Escolher'),('B','Voltar'),('SELECT','Sair')],
                  'search_menu':[('A','Escolher'),('Y','Plataformas'),('B','Voltar'),('SELECT','Sair')],
                  'search_keyboard':[('A','Digitar'),('X','Buscar'),('B','Voltar'),('SELECT','Sair')],
                  'search_results':[('A','Detalhes'),('X','Buscar'),('B','Voltar'),('SELECT','Sair')],
                  'search_detail':([('A','Abrir')] if 'archive' in m.search_detail.categories else [])+[('↑↓','Navegar'),('B','Voltar'),('SELECT','Sair')] if m.search_detail else [],
                  'archive_source':[('A','Escolher'),('B','Voltar'),('SELECT','Sair')],
                  'archive_dest':[('A','Escolher'),('B','Voltar'),('SELECT','Sair')],
                  'archive_browse':[('A','Abrir'),('B','Voltar'),('SELECT','Sair')],
                  'archive_dest_browse':[('A','Abrir'),('X','Continuar'),('B','Voltar'),('SELECT','Sair')],
                  'archive_info':[('A','Voltar'),('B','Voltar'),('SELECT','Sair')],
                  'archive_review':[('A','Continuar'),('B','Cancelar'),('SELECT','Sair')],
                  'archive_confirm':[('A','Continuar'),('B','Voltar'),('SELECT','Sair')],
                  'archive_armed':[('START','Confirmar'),('B','Voltar'),('SELECT','Sair')],
                  'archive_result':[('A','Menu'),('B','Voltar'),('SELECT','Sair')],
                  'system_diag':[('A','Atualizar'),('↑↓','Navegar'),('B','Voltar'),('SELECT','Sair')],
                  'system_logs':([('A','Selecionar'),('X','Continuar'),('B','Voltar'),('SELECT','Sair')] if m.log_mode=='export' else [('A','Abrir'),('B','Voltar'),('SELECT','Sair')]),
                  'system_view':[('↑↓←→','Navegar'),('B','Voltar'),('SELECT','Sair')],
                  'system_review':[('A','Continuar'),('B','Cancelar'),('SELECT','Sair')],
                  'system_confirm':[('A','Continuar'),('B','Voltar'),('SELECT','Sair')],
                  'system_armed':[('START','Confirmar'),('B','Voltar'),('SELECT','Sair')],
                  'system_result':[('A','Menu'),('B','Voltar'),('SELECT','Sair')],
                  'saves':[('A','Abrir'),('B','Voltar'),('SELECT','Sair')],
                  'language':[('A','Escolher'),('B','Voltar'),('SELECT','Sair')],
                  'direction':[('A','Escolher'),('B','Voltar'),('SELECT','Sair')],
                  'systems':[('A','Abrir'),('B','Voltar'),('SELECT','Sair')],
                  'games':[('A','Selecionar'),('X','Continuar'),('B','Voltar'),('→','Ordenar'),('SELECT','Sair')],
                  'mode':[('A','Escolher'),('B','Voltar'),('SELECT','Sair')],
                  'trash':[('A','Abrir'),('B','Voltar'),('SELECT','Sair')],
                  'review':[('↑↓','Arquivos'),('A','Continuar'),('B','Cancelar'),('SELECT','Sair')],
                  'confirm':[('A','Continuar'),('B','Voltar'),('SELECT','Sair')],
                  'armed':[('START','Confirmar'),('B','Voltar'),('SELECT','Sair')],
                  'busy':[] if m.critical else [('B','Cancelar')],
                  'result':[('A','Menu'),('SELECT','Sair')],'error':[('A','Menu'),('SELECT','Sair')]}[m.screen]
        x=18
        controls=[(tr(self.language,key),tr(self.language,label)) for key,label in controls]
        widths=[max(23,self.s.measure(key,'small')+10)+self.s.measure(label,'small')+20 for key,label in controls]
        gap=15 if sum(widths)<=535 else max(2,15-(sum(widths)-535+max(1,len(controls))-1)//max(1,len(controls)))
        for key,label in controls:
            ww=max(23,self.s.measure(key,'small')+10);s.panel(x,444,ww,22,PANEL2,BORDER)
            self.text(x+ww//2,446,Raw(key),'small',GOLD,align='center')
            x+=ww+5;self.text(x,446,Raw(label),'small',MUTED);x+=self.s.measure(label,'small')+gap
        if m.critical:self.text(18,446,'Não desligue o console até terminar.','small',GOLD)
        else:self.text(623,446,'v0.6 RC','small',DIM,align='right')

def run_demo(fullscreen):
    sdl=SDL(fullscreen=fullscreen);m=Model();v=View(sdl);start=time.monotonic()
    try:
        dirty=True;next_frame=0.0
        while not m.done:
            now=time.monotonic()-start
            keys=sdl.event_keys();old=m.screen
            for k in keys:m.key(k,now)
            m.tick(now)
            if dirty or keys or old!=m.screen or (m.screen in ('scan','progress') and now>=next_frame):
                v.draw(m,now);sdl.present();next_frame=now+0.1;dirty=False
            time.sleep(.045)
    finally:sdl.close()

def run_real(fullscreen):
    # Real mode never accepts configurable roots. Guard validates exact
    # /dev/mmcblk2p1 and /dev/mmcblk1p3 and the dualsd systemd service.
    sdl=SDL(fullscreen=fullscreen)
    m=LiveModel(backend_factory=mb.Backend.real);v=LiveView(sdl);start=time.monotonic()
    # Handle SIGTERM/SIGINT like SELECT: defer orderly exit during critical
    # work rather than letting a signal break the mount context.
    requested=[False]
    def request(signum,frame):requested[0]=True
    old_handlers={sig:signal.signal(sig,request) for sig in (signal.SIGTERM,signal.SIGINT)}
    try:
        dirty=True;next_frame=0.0
        while not m.done:
            now=time.monotonic()-start;old=m.screen
            keys=sdl.event_keys()
            if requested[0]:
                if m.task is None:keys.append('EXIT');requested[0]=False
                elif not m.task.critical:keys.append('EXIT');requested[0]=False
            for k in keys:m.key(k)
            had_task=m.task is not None
            m.tick()
            if dirty or keys or old!=m.screen or (had_task and m.task is None) or (m.task is not None and now>=next_frame):
                v.draw(m,now);sdl.present();next_frame=now+.1;dirty=False
            time.sleep(.045)
    finally:
        # On an SDL failure, do not terminate a critical writer thread.
        if m.task:
            m.task.cancel();m.task.thread.join()
        m.task=None;m.forget_plan()
        for sig,h in old_handlers.items():signal.signal(sig,h)
        sdl.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--real',action='store_true',help='explicit experimental R36S backend')
    parser.add_argument('--allow-writes',action='store_true',help='must accompany --real')
    parser.add_argument('--fullscreen',action='store_true')
    args=parser.parse_args()
    if args.real!=args.allow_writes:parser.error('--real and --allow-writes are both required together')
    if args.real:run_real(args.fullscreen)
    else:run_demo(args.fullscreen)
if __name__=='__main__':main()
