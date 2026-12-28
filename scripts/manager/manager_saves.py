#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Save-aware next-revision transfer. No actions at import."""
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
import hashlib,hmac,os,re,secrets,shutil,stat,uuid
import corvino_transfer as ct
import corvino_delete as cd
import manager_backend as mb
GENERIC=re.compile(r"^(.+)\.(srm|sav|state(?:[0-9]+|\.auto)?)$",re.I)
RTC=re.compile(r"^(.+)\.rtc$",re.I)
SHARED=re.compile(r"(^|[^a-z0-9])(bios|vmu|memorycard|memcard|shared|default|scph|card[0-9]*)([^a-z0-9]|$)",re.I)
@dataclass(frozen=True)
class SaveEntry:
    name:str;size:int;sha256:str;mtime_ns:int;role:str;outcome:str
@dataclass(frozen=True)
class SavePlan:
    id:str;card:str;destination:str;kind:str;action:str;scope:str;games:tuple
    entries:tuple;rom_proof:tuple;logical_bytes:int;required_bytes:int;token:str
def exact_stems(g,kind):
    allowed=set(ct.SYSTEMS[kind][1].lower().split())
    return {Path(n).stem for n in g.files if Path(n).suffix.lower() in allowed}
def game_saves(folder,games,kind):
    owners={}
    for g in games:
        for stem in exact_stems(g,kind):owners.setdefault(stem.casefold(),set()).add(g.files)
    result={g.files:[] for g in games};seen=set()
    for q in folder.iterdir():
        m=GENERIC.fullmatch(q.name)
        if m is None and kind in ("gb","gbc","gba"):m=RTC.fullmatch(q.name)
        if m is None:continue
        stem=m.group(1)
        if SHARED.search(stem) or not ct.safe_name(q.name) or q.name.startswith("."):continue
        # DC VMU images and PSX memory-card pools are not safe to associate.
        if kind=="dreamcast" and not re.search(r"\.state(?:[0-9]+|\.auto)?$",q.name,re.I):continue
        if kind=="psx" and q.suffix.lower()==".sav":continue
        matches=owners.get(stem.casefold(),set())
        if len(matches)!=1:continue
        key=next(iter(matches))
        if q.name.casefold() in seen:raise mb.Unsafe("Nomes de saves ambiguos")
        seen.add(q.name.casefold())
        g=next(g for g in games if g.files==key)
        if stem not in exact_stems(g,kind):continue
        st=q.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or q.is_symlink():
            raise mb.Unsafe("Save nao regular ou compartilhado: "+q.name)
        result[key].append(q.name)
    return {k:tuple(sorted(v,key=str.casefold)) for k,v in result.items()}
class SaveBackend:
    def __init__(self,backend):self.b=backend;self.pending={}
    def _inventory(self,card,kind,task):
        games=self.b.inventory(card,kind,"copy",task)
        return games,game_saves(self.b._folder(card,kind,False),games,kind)
    def inventory(self,card,kind,task):
        games,saves=self._inventory(card,kind,task)
        return tuple(g for g in games if saves[g.files])
    def _snapshot(self,path,task,role):
        task.checkpoint()
        if path.is_symlink():raise mb.Unsafe("Link nao permitido")
        return cd.nofollow_hash(path,lambda msg:task.status("Verificando "+role,msg))
    def _check_content(self,path,e,task,role,mtime=False):
        a=self._snapshot(path,task,role)
        if (a.size,a.sha256)!=(e.size,e.sha256) or (mtime and a.mtime_ns!=e.mtime_ns):
            raise mb.Unsafe("Arquivo mudou: "+path.name)
    def _precompute(self,card,kind,action,selected,scope,task):
        if action not in ("copy","move") or scope not in ("saves","game+saves"):raise mb.Unsafe("Operacao invalida")
        other="TF2" if card=="TF1" else "TF1"
        src=self.b._folder(card,kind,False);dst=self.b._folder(other,kind)
        games,saves=self._inventory(card,kind,task)
        picked=self.b._choose(tuple(g for g in games if saves[g.files]),selected)
        guarded=self.b._move_snapshot(card,kind,picked,task) if action=="move" and scope=="game+saves" else ()
        rnames=sorted({n for g in picked for n in g.files},key=str.casefold)
        snames=sorted({n for g in picked for n in saves[g.files]},key=str.casefold)
        if len({n.casefold() for n in rnames+snames})!=len(rnames)+len(snames):raise mb.Unsafe("Associacoes ambiguas")
        exists={}
        if dst.exists():
            for q in dst.iterdir():
                if q.name.casefold() in exists:raise mb.Unsafe("Destino com nomes ambiguos")
                exists[q.name.casefold()]=q.name
        proof=[];entries=[];required=0
        for n in rnames+snames:
            role="ROM" if n in rnames else "SAVE";e=self._snapshot(src/n,task,role)
            if role=="ROM" and guarded:
                chk=next(x for x in guarded if x.name==n)
                if (e.size,e.sha256,e.mtime_ns)!=(chk.size,chk.sha256,chk.mtime_ns):raise mb.Unsafe("ROM mudou apos verificar dependencias")
            existing=exists.get(n.casefold())
            if existing is not None and existing!=n:raise mb.Unsafe("Conflito de caixa: "+n)
            outcome="copy"
            if existing:self._check_content(dst/n,e,task,role);outcome="identical"
            if scope=="saves" and role=="ROM":
                if outcome!="identical":raise mb.Unsafe("Jogo identico ausente no destino: "+n)
                proof.append(SaveEntry(n,e.size,e.sha256,e.mtime_ns,role,outcome));continue
            if outcome=="copy":required+=((e.size+65535)//65536)*65536
            entries.append(SaveEntry(n,e.size,e.sha256,e.mtime_ns,role,outcome))
        if scope=="saves":
            dest_games=self.b.inventory(other,kind,"copy",task)
            if not all(any(g.files==h.files for h in dest_games) for g in picked):raise mb.Unsafe("Agrupamento de jogo diferente no destino")
        if shutil.disk_usage(self.b.roots[other]).free<required+mb.RESERVE:raise mb.Unsafe("Espaco insuficiente")
        self.b._validate();task.checkpoint()
        return other,picked,tuple(entries),tuple(proof),required
    def preview(self,card,kind,action,selected,scope,task):
        other,picked,entries,proof,required=self._precompute(card,kind,action,selected,scope,task)
        p=SavePlan(uuid.uuid4().hex,card,other,kind,action,scope,picked,entries,proof,sum(e.size for e in entries),required,"SAVES-"+secrets.token_hex(8));self.pending[p.id]=p;return p
    def cancel(self,p):self.pending.pop(p.id,None)
    def _copy_exclusive(self,a,b,e,task,made):
        sf=os.open(str(a),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_BINARY",0))
        try:
            st=os.fstat(sf)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise mb.Unsafe("Origem invalida")
            df=os.open(str(b),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_BINARY",0),0o666)
            try:
                ds=os.fstat(df);made[b.name]=(ds.st_dev,ds.st_ino);h=hashlib.sha256();n=0
                while True:
                    data=os.read(sf,1024*1024)
                    if not data:break
                    h.update(data);n+=len(data)
                    while data:
                        z=os.write(df,data)
                        if z<=0:raise IOError("Falha de escrita")
                        data=data[z:]
                    task.status("Copiando "+e.role,e.name,n,e.size,"bytes")
                end=os.fstat(sf)
                if (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)!=(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns) or n!=e.size or h.hexdigest()!=e.sha256:raise mb.Unsafe("Origem mudou durante copia")
                os.fsync(df)
            finally:os.close(df)
        finally:os.close(sf)
    def execute(self,p,token,task):
        if self.pending.pop(p.id,None)!=p or not isinstance(token,str) or not hmac.compare_digest(p.token,token):raise mb.Unsafe("Confirmacao invalida")
        if self._precompute(p.card,p.kind,p.action,p.games,p.scope,task)!=(p.destination,p.games,p.entries,p.rom_proof,p.required_bytes):raise mb.Unsafe("Revisao ficou desatualizada")
        src=self.b._folder(p.card,p.kind,False);dst=self.b._folder(p.destination,p.kind)
        with self.b._audit(p.id) as (audit,logpath):
            audit("CONFIRMED "+p.scope+" "+p.action+" "+p.card+"->"+p.destination)
            for e in p.entries:audit("PLAN "+e.role+" "+e.outcome+" "+e.name+" sha256="+e.sha256)
            self.b.sync();task.seal();made={}
            def checks():
                self.b._validate();self.b._folder(p.card,p.kind,False);self.b._folder(p.destination,p.kind,False)
                for e in p.entries+p.rom_proof:
                    self._check_content(src/e.name,e,task,e.role,True);self._check_content(dst/e.name,e,task,e.role)
            try:
                with (self.b.guard.write() if p.destination=="TF1" else nullcontext()):
                    self.b._validate();dst.mkdir(exist_ok=True);self.b._folder(p.destination,p.kind,False)
                    try:
                        for e in p.entries:
                            self.b._validate();self._check_content(src/e.name,e,task,e.role,True)
                            if e.outcome=="identical":self._check_content(dst/e.name,e,task,e.role);continue
                            if e.name.casefold() in {x.name.casefold() for x in dst.iterdir()}:raise mb.Unsafe("Destino mudou: "+e.name)
                            audit("COPY_BEGIN "+e.name);self._copy_exclusive(src/e.name,dst/e.name,e,task,made)
                            self._check_content(dst/e.name,e,task,e.role);audit("COPY_VERIFIED "+e.name)
                        self.b.sync();checks()
                    except BaseException:
                        for n,ident in reversed(list(made.items())):
                            try:
                                self.b._validate();self.b._folder(p.destination,p.kind,False)
                                q=dst/n;st=q.lstat()
                                if (st.st_dev,st.st_ino)!=ident or not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise mb.Unsafe("Destino mudou")
                                q.unlink();self.b.sync();audit("ROLLBACK "+n)
                            except BaseException:audit("RECOVERY_REQUIRED "+n)
                        raise
                checks();audit("ALL_DESTINATIONS_VERIFIED");self.b.sync()
                if p.action=="move":
                    with (self.b.guard.write() if p.card=="TF1" else nullcontext()):
                        checks();audit("SOURCE_REMOVE_BEGIN");self.b.sync()
                        for e in sorted(p.entries,key=lambda x:x.role!="SAVE"):
                            self.b._validate();self._check_content(src/e.name,e,task,e.role,True);self._check_content(dst/e.name,e,task,e.role)
                            audit("SOURCE_REMOVE "+e.name);(src/e.name).unlink();self.b.sync();audit("SOURCE_REMOVED "+e.name)
                    self.b._validate()
                    for e in p.entries:
                        if not cd.absent(src/e.name):raise mb.Unsafe("Origem reapareceu")
                        self._check_content(dst/e.name,e,task,e.role)
                audit("DONE");self.b.sync()
            except BaseException as ex:audit("ABORT "+str(ex));raise
        return {"action":p.action,"scope":p.scope,"bytes":p.logical_bytes,"files":len(p.entries),"log":str(logpath),"capacity":self.b.capacity()}
