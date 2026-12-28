#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Asynchronous, fail-closed manager adapter. No hardware access on import."""
from dataclasses import dataclass
from contextlib import contextmanager, nullcontext
from pathlib import Path
from queue import Queue, Empty, Full
from typing import Optional
from threading import Thread, Lock
import json, os, re, shutil, stat, subprocess, time, uuid
import corvino_transfer as ct
import corvino_delete as cd

MIB=1024*1024; RESERVE=128*MIB
class Cancelled(Exception):pass
class Unsafe(ValueError):pass

@dataclass(frozen=True)
class Status:
    phase:str
    detail:str=''
    completed:Optional[int]=None
    total:Optional[int]=None
    unit:str='itens'
    critical:bool=False

@dataclass(frozen=True)
class Outcome:
    value:object=None
    error:str=''
    cancelled:bool=False

class Task:
    """Single non-daemon worker. Cancellation and entering write are atomic."""
    def __init__(self,fn,name='corvino-task'):
        self._lock=Lock();self._cancel=False;self._critical=False
        self.events=Queue(maxsize=64);self.result=Queue(maxsize=1)
        self.thread=Thread(target=self._run,args=(fn,),name=name,daemon=False)
        self.thread.start()
    def _run(self,fn):
        try:value=fn(self)
        except Cancelled:self.result.put(Outcome(cancelled=True))
        except BaseException as ex:self.result.put(Outcome(error=f'{type(ex).__name__}: {ex}'))
        else:self.result.put(Outcome(value=value))
    @property
    def critical(self):
        with self._lock:return self._critical
    @property
    def cancel_requested(self):
        with self._lock:return self._cancel
    def cancel(self):
        with self._lock:
            if self._critical:return False
            self._cancel=True;return True
    def checkpoint(self):
        with self._lock:
            if self._cancel and not self._critical:raise Cancelled('Cancelado')
    def seal(self):
        with self._lock:
            if self._cancel:raise Cancelled('Cancelado antes da gravação')
            self._critical=True
    def status(self,phase,detail='',completed=None,total=None,unit='itens'):
        self.checkpoint()
        if total is None or completed is None or not 0<=completed<=total:total=completed=None
        s=Status(phase,str(detail),completed,total,unit,self.critical)
        try:self.events.put_nowait(s)
        except Full:
            try:self.events.get_nowait()
            except Empty:pass
            try:self.events.put_nowait(s)
            except Full:pass
    def drain(self):
        out=None
        while True:
            try:out=self.events.get_nowait()
            except Empty:return out
    def poll(self):
        try:o=self.result.get_nowait()
        except Empty:return None
        self.thread.join()
        return o

@dataclass(frozen=True)
class Capacity:
    label:str
    total:int
    free:int

@dataclass(frozen=True)
class FileSnapshot:
    name:str
    size:int
    mtime_ns:int
    sha256:str=""

@dataclass(frozen=True)
class TransferPlan:
    id:str
    card:str
    destination:str
    kind:str
    action:str
    games:tuple
    entries:tuple
    logical_bytes:int
    required_upper_bound:int
    available:int

def human_bytes(n):
    sign='-' if n<0 else '';n=abs(n)
    if n>=MIB:return sign+f'{n/MIB:.1f} MiB'
    if n>=1024:return sign+f'{n/1024:.1f} KiB'
    return sign+f'{n} B'

def plain_dir(path):
    p=Path(path)
    if not p.is_dir() or p.is_symlink() or p.resolve(strict=True)!=p.absolute():
        raise Unsafe('Pasta ausente ou link: '+p.name)
    return p

def snapshot(p):
    st=p.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise Unsafe('Arquivo não regular/link: '+p.name)
    if cd.protected(p.name):raise Unsafe('Arquivo protegido: '+p.name)
    return FileSnapshot(p.name,st.st_size,st.st_mtime_ns)

class DeviceGuard:
    """Absolute mount identity/options, exact roots and no alternative mounts."""
    def __init__(self):
        self.roots={'TF1':ct.TF1,'TF2':ct.TF2};self.writing=False
        self.check()
    def _targets(self,source):
        return subprocess.check_output(['findmnt','-rn','-o','TARGET','-S',source],text=True).splitlines()
    def check(self):
        ct.validate_mounts()
        tf1,tf2=self.roots['TF1'],self.roots['TF2']
        for p in (tf1,tf2):plain_dir(p)
        opts1=ct.mount_field(tf1,'OPTIONS').split(',')
        opts2=ct.mount_field(tf2,'OPTIONS').split(',')
        if ('rw' if self.writing else 'ro') not in opts1:
            raise Unsafe('TF1 não está no modo esperado')
        if 'rw' not in opts2:raise Unsafe('TF2 não gravável')
        if self._targets('/dev/mmcblk1p3')!=[str(tf1)] or self._targets('/dev/mmcblk2p1')!=[str(tf2)]:
            raise Unsafe('Cartão com montagens alternativas')
        targets=set(subprocess.check_output(['findmnt','-rn','-o','TARGET'],text=True).splitlines())
        for p in (tf1,tf2):
            for k in ct.SYSTEMS:
                base=str(p/k)
                if any(t==base or t.startswith(base+'/') for t in targets):
                    raise Unsafe('Biblioteca tem montagem separada: '+k)
    @contextmanager
    def write(self):
        self.check()
        try:
            with ct.tf1_write():
                self.writing=True
                try:
                    self.check();yield
                finally:self.writing=False
        finally:
            self.writing=False
            self.check()

class FixtureGuard:
    """No mount/system commands. Only two explicit child directories."""
    def __init__(self,base):
        self.base=plain_dir(Path(base).absolute())
        self.roots={'TF1':self.base/'TF1','TF2':self.base/'TF2'};self.writing=False
        self.check()
    def check(self):
        for path in self.roots.values():
            plain_dir(path)
            if path.parent!=self.base or path.stat().st_dev!=self.base.stat().st_dev:
                raise Unsafe('Fixture escapou da pasta de teste')
    @contextmanager
    def write(self):
        self.check();self.writing=True
        try:yield
        finally:self.writing=False;self.check()

class Backend:
    """Do not construct with arbitrary roots from CLI. Use real()/fixture()."""
    def __init__(self,guard,logdir,sync):
        self.guard=guard;self.roots=guard.roots;self.logdir=Path(logdir);self.sync=sync
        self._pending={}
        self._validate()
        self.delete=cd.Controller(self.roots,self._validate,self.guard.write,self.logdir,self.sync)
    @classmethod
    def real(cls):
        if not hasattr(os,'geteuid') or os.geteuid()!=0:raise Unsafe('Modo real exige root no R36S')
        guard=DeviceGuard()
        return cls(guard,ct.TF2/'ports'/'Corvino'/'logs',ct.sync)
    @classmethod
    def fixture(cls,base):
        guard=FixtureGuard(base)
        return cls(guard,guard.roots['TF2']/'ports'/'Corvino'/'logs',lambda:None)
    def _validate(self):
        self.guard.check()
        root=self.roots['TF2']
        plain_dir(self.logdir)
        if root not in self.logdir.parents or self.logdir.stat().st_dev!=root.stat().st_dev:
            raise Unsafe('Diretório de auditoria fora de TF2')
    def _folder(self,card,kind,missing=True):
        if card not in self.roots or kind not in ct.SYSTEMS:raise Unsafe('Cartão/sistema não suportado')
        root=self.roots[card];p=root/kind
        if missing and not p.exists() and not p.is_symlink():return p
        plain_dir(p)
        if p.stat().st_dev!=root.stat().st_dev or os.path.ismount(p):raise Unsafe('Biblioteca fora do cartão')
        return p
    def capacity(self,task=None):
        if task:task.checkpoint()
        self._validate()
        return tuple(Capacity(k,shutil.disk_usage(p).total,shutil.disk_usage(p).free) for k,p in self.roots.items())
    def platforms(self,card,task):
        self._validate();found=[]
        for i,k in enumerate(ct.SYSTEMS,1):
            task.status('Analisando biblioteca...',ct.SYSTEMS[k][0],i-1,len(ct.SYSTEMS),'sistemas')
            p=self._folder(card,k)
            if ct.has_rom_candidates(p,k):found.append(k)
            task.status('Analisando biblioteca...',ct.SYSTEMS[k][0],i,len(ct.SYSTEMS),'sistemas')
        self._validate();return tuple(found)
    def inventory(self,card,kind,action,task):
        task.status('Lendo jogos...',ct.SYSTEMS[kind][0])
        self._validate();folder=self._folder(card,kind)
        # Conservative candidate intersection with strict deletion inventory.
        strict=tuple(self.delete.inventory(card,kind))
        task.checkpoint()
        if action=='delete':games=strict
        elif action in ('copy','move'):
            legacy={g.files:g for g in ct.inventory(folder,kind)}
            games=tuple(legacy[g.files] for g in strict if g.files in legacy and legacy[g.files].size==g.size
                        and all(not cd.protected(n) for n in g.files))
        else:raise Unsafe('Ação desconhecida')
        self._validate();task.checkpoint()
        return games
    @staticmethod
    def _choose(games,selected):
        by_files={g.files:g for g in games};keys=[g.files for g in selected]
        if not keys or len(keys)!=len(set(keys)) or any(by_files.get(g.files)!=g for g in selected):
            raise Unsafe('Seleção desatualizada')
        return tuple(by_files[k] for k in keys)
    def _move_snapshot(self,card,kind,selected,task):
        """Leverage the strict deletion preview without committing anything.

        Move includes source deletion, so cross-library dependencies and
        hash-bound snapshots must be checked before the transfer engine is
        authorized. The temporary deletion authorization is always discarded.
        """
        strict={g.files:g for g in self.delete.inventory(card,kind)}
        try:games=tuple(strict[g.files] for g in selected)
        except KeyError:raise Unsafe('Agrupamento de arquivos mudou')
        plan=self.delete.preview(card,kind,games,'permanent',
            lambda msg:self._delete_progress(task,msg,'Verificando dependências'))
        try:
            task.checkpoint()
            return tuple(FileSnapshot(e.name,e.size,e.mtime_ns,e.sha256) for e in plan.entries)
        finally:self.delete.cancel(plan)
    def preview_transfer(self,card,kind,action,selected,task):
        if action not in ('copy','move'):raise Unsafe('Ação inválida')
        src=self._folder(card,kind,False);destination='TF2' if card=='TF1' else 'TF1'
        dst=self._folder(destination,kind)
        selected=self._choose(self.inventory(card,kind,action,task),selected)
        names=sorted({n for g in selected for n in g.files},key=str.casefold)
        existing={n.name.casefold():n.name for n in dst.iterdir()} if dst.exists() else {}
        entries=[];required=0
        for i,n in enumerate(names,1):
            task.status('Revisando seleção',n,i-1,len(names),'arquivos')
            e=snapshot(src/n);entries.append(e)
            if n.casefold() in existing:raise Unsafe('Arquivo já existe no destino: '+n)
            required+=((e.size+65535)//65536)*65536
        free=shutil.disk_usage(self.roots[destination]).free
        if free<required+RESERVE:raise Unsafe('Espaço insuficiente (reserva de 128 MiB)')
        if action=='move':
            checked=self._move_snapshot(card,kind,selected,task)
            if tuple((e.name,e.size,e.mtime_ns) for e in checked)!=tuple((e.name,e.size,e.mtime_ns) for e in entries):
                raise Unsafe('Arquivos mudaram durante a revisão')
            entries=list(checked)
        self._validate();task.checkpoint()
        p=TransferPlan(uuid.uuid4().hex,card,destination,kind,action,selected,tuple(entries),sum(e.size for e in entries),required,free)
        self._pending[p.id]=p
        return p
    def cancel_plan(self,p):
        if isinstance(p,TransferPlan):self._pending.pop(p.id,None)
        elif p is not None:self.delete.cancel(p)
    @contextmanager
    def _audit(self,ident):
        self._validate()
        p=self.logdir/('manager-'+ident+'.jsonl')
        fd=os.open(str(p),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            def write(event):
                f.write(json.dumps({'time':time.time(),'event':ct.clean_text(event)},ensure_ascii=True)+'\n')
                f.flush();os.fsync(f.fileno())
            yield write,p
    def execute_transfer(self,p,task):
        if self._pending.pop(p.id,None)!=p:raise Unsafe('Revisão ausente; selecione novamente')
        self._validate();src=self._folder(p.card,p.kind,False);dst=self._folder(p.destination,p.kind)
        chosen=self._choose(self.inventory(p.card,p.kind,p.action,task),p.games)
        for i,e in enumerate(p.entries,1):
            task.status('Confirmando seleção',e.name,i-1,len(p.entries),'arquivos')
            seen=snapshot(src/e.name)
            if (seen.name,seen.size,seen.mtime_ns)!=(e.name,e.size,e.mtime_ns):raise Unsafe('Arquivo mudou após revisão: '+e.name)
        if p.action=='move' and self._move_snapshot(p.card,p.kind,chosen,task)!=p.entries:
            raise Unsafe('Conteúdo/dependências mudaram após revisão')
        if dst.exists():
            existing={x.name.casefold() for x in dst.iterdir()}
            if any(e.name.casefold() in existing for e in p.entries):raise Unsafe('Destino mudou após revisão')
        verified=0;planned=0;removed=0;copied=0
        total=len(p.entries)
        def validate_operation():
            self._validate();self._folder(p.card,p.kind,False);self._folder(p.destination,p.kind)
        @contextmanager
        def destination_writer():
            task.seal();task.status('Preparando gravação','Controles bloqueados')
            with (self.guard.write() if p.destination=='TF1' else nullcontext()):
                yield
                task.status('Sincronizando e restaurando proteção')
        @contextmanager
        def source_writer():
            task.status('Preparando remoção','Originais já verificados no destino')
            with (self.guard.write() if p.card=='TF1' else nullcontext()):yield
        def progress(msg):
            nonlocal copied
            task.checkpoint()
            if msg.startswith('Verificando '):
                task.status('Gerando SHA-256',msg,planned,total,'arquivos')
            elif msg.startswith('Releitura SHA-256:'):
                task.status('Verificando destino',msg,verified,total,'arquivos')
            else:
                ix=re.match(r'^(\d+)/(\d+) - (.*)$',msg)
                if ix and int(ix.group(2))==total:
                    copied=int(ix.group(1))-1
                    task.status('Transferindo jogos',ix.group(3),copied,total,'arquivos')
                else:task.status('Transferindo jogos',msg,copied,total,'arquivos')
        def sync():
            task.status('Sincronizando dados','Sem total mensurável nesta etapa')
            self.sync()
        with self._audit(p.id) as (log,logpath):
            log(f'CONFIRMED {p.action} {p.card}->{p.destination} {p.kind}')
            def audit(msg):
                nonlocal planned,verified,removed
                task.checkpoint();log(msg)
                if msg.startswith('SOURCE '):
                    if p.action=='move':
                        m=re.fullmatch(r'SOURCE (.*) bytes=(\d+) sha256=([0-9a-f]{64})',msg)
                        expected=next((e for e in p.entries if m and e.name==m.group(1)),None)
                        if expected is None or expected.size!=int(m.group(2)) or expected.sha256!=m.group(3):
                            raise Unsafe('Hash mudou após confirmar a movimentação')
                    planned+=1;task.status('Gerando SHA-256','Arquivo verificado',planned,total,'arquivos')
                elif msg.startswith('COPY_BEGIN'):
                    task.status('Preparando gravação','Capacidade e origem verificadas')
                elif msg.startswith('DEST_VERIFIED '):
                    verified+=1;task.status('Verificando destino','SHA-256 confere',verified,total,'arquivos')
                elif msg.startswith('SOURCE_WRITE_BEGIN'):
                    task.status('Validando originais antes de remover')
                elif msg.startswith('SOURCE_REMOVED '):
                    removed+=1;task.status('Removendo originais verificados',msg,removed,total,'arquivos')
                elif msg.startswith('SOURCE_WRITE_END'):
                    task.status('Confirmando proteção','Verificando estado final')
            try:
                n=ct.transfer(self.roots[p.card],self.roots[p.destination],p.kind,chosen,move=p.action=='move',
                    writable=destination_writer,source_writable=source_writer,validate=validate_operation,
                    reserve=RESERVE,progress=progress,sync=sync,audit=audit)
                self._validate();log(f'DONE bytes={n}')
            except BaseException as ex:
                log('ABORT '+str(ex));raise
        return {'action':p.action,'bytes':n,'files':total,'log':str(logpath),'capacity':self.capacity()}
    def preview_delete(self,card,kind,selected,mode,task):
        task.status('Gerando prévia segura','Aguarde os hashes dos arquivos')
        p=self.delete.preview(card,kind,selected,mode,
            lambda msg:self._delete_progress(task,msg,'Gerando prévia segura'))
        try:task.checkpoint()
        except Cancelled:self.delete.cancel(p);raise
        return p
    def _delete_progress(self,task,msg,phase):
        m=re.match(r'^(Preparando|Excluindo) (\d+)/(\d+): (.*)$',msg)
        sha=re.match(r'^SHA-256 (.*): (\d+)/(\d+) B$',msg)
        if m:task.status(m.group(1)+' arquivos',m.group(4),int(m.group(2))-1,int(m.group(3)),'arquivos')
        elif sha:task.status(phase,sha.group(1),int(sha.group(2)),int(sha.group(3)),'bytes')
        else:task.status(phase,msg)
    def execute_delete(self,p,task):
        self._validate()
        # TF2 commit has no writer-hook before its staging: seal for both cards.
        try:task.seal()
        except Cancelled:self.delete.cancel(p);raise
        task.status('Validando transação confirmada','Não desligue')
        r=self.delete.commit(p,p.token,lambda m:self._delete_progress(task,m,'Verificando integridade'))
        self._validate();r.update(action='delete',bytes=p.logical_bytes,files=len(p.entries),capacity=self.capacity())
        return r
    def trash(self,card,task):
        task.status('Procurando lixeira','Lendo transações recuperáveis')
        r=self.delete.trash_transactions(card);task.checkpoint();return r
    def preview_restore(self,card,ident,task):
        task.status('Verificando manifesto','Conferindo arquivos e conflitos')
        p=self.delete.preview_restore(card,ident)
        try:task.checkpoint()
        except Cancelled:self.delete.cancel(p);raise
        return p
    def execute_restore(self,p,task):
        self._validate()
        try:task.seal()
        except Cancelled:self.delete.cancel(p);raise
        task.status('Restaurando lixeira','Não desligue')
        n=self.delete.restore(p,p.token,lambda msg:task.status('Restaurando lixeira',msg))
        self._validate()
        return {'action':'restore','bytes':n,'files':len(p.entries),'capacity':self.capacity()}
