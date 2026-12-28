#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Opt-in, audited ROM deletion. Nothing runs at import."""
from contextlib import nullcontext
from dataclasses import dataclass
import ctypes as C
import errno, hashlib, hmac, json, os, re, secrets, shutil, stat, subprocess, time, uuid
from pathlib import Path
import corvino_transfer as ct

TRACK={".cue":{".bin",".img",".raw",".wav",".flac",".ape",".iso"},".gdi":{".bin",".raw",".iso"}}
PROTECTED=re.compile(r"(^|[^a-z0-9])(bios|firmware|scph[\s_-]*\d+|dc[_ -]?(?:boot|flash)|neogeo|awbios|bootrom|system-rom)([^a-z0-9]|$)",re.I)
SAVES={".sav",".srm",".state",".rtc",".mcr",".mem",".dsv",".eep",".fla",".mpk",".cfg",".ini",".xml",".json",".txt",".log",".png",".jpg",".jpeg"}
DISC_NUM=re.compile(r"[\[(](?:disc|disk|cd)\s*(\d+)(?:\s+of\s+\d+)?[\])]",re.I)
STAGE=".corvino-trash"
MAX_DESCRIPTOR=4*1024*1024
class UnsafeDelete(ValueError):pass
class RenameUnsupported(UnsafeDelete):pass
@dataclass(frozen=True)
class Entry:
    name:str;size:int;allocated:int;sha256:str;mtime_ns:int
@dataclass(frozen=True)
class Plan:
    id:str;card:str;platform:str;mode:str;games:tuple;entries:tuple;token:str;logical_bytes:int;allocated_bytes:int
@dataclass(frozen=True)
class RestorePlan:
    id:str;card:str;platform:str;entries:tuple;token:str
def protected(name):return Path(name).suffix.lower() in SAVES or bool(PROTECTED.search(Path(name).stem))
def safe(name):
    if not ct.safe_name(name) or name.startswith(".") or not name.strip() or protected(name):
        raise UnsafeDelete("Arquivo protegido ou nome inseguro: "+name)
def real_dir(p,parent=None):
    p=Path(p)
    if p.is_symlink() or not p.is_dir() or p.resolve(strict=True)!=p.absolute() or (parent is not None and p.parent!=Path(parent)):
        raise UnsafeDelete("Pasta insegura: "+p.name)
    return p
def absent(p):
    try:p.lstat()
    except FileNotFoundError:return True
    return False
def nofollow_hash(path,progress=lambda _:None):
    fd=os.open(str(path),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise UnsafeDelete("Arquivo nao regular ou link compartilhado: "+path.name)
        h=hashlib.sha256();total=0
        while True:
            chunk=os.read(fd,1024*1024)
            if not chunk:break
            h.update(chunk);total+=len(chunk)
            if total%(16*1024*1024)==0:progress("SHA-256 %s: %d/%d B"%(path.name,total,st.st_size))
        end=os.fstat(fd);now=path.lstat()
        if (st.st_size,st.st_mtime_ns,st.st_ino,st.st_dev)!=(end.st_size,end.st_mtime_ns,end.st_ino,end.st_dev) or (now.st_dev,now.st_ino)!=(end.st_dev,end.st_ino):
            raise UnsafeDelete("Arquivo mudou: "+path.name)
        return Entry(path.name,st.st_size,getattr(st,"st_blocks",(st.st_size+511)//512)*512,h.hexdigest(),st.st_mtime_ns)
    finally:os.close(fd)
def strict_refs(path,validate_names=True):
    if path.stat().st_size>MAX_DESCRIPTOR:raise UnsafeDelete("Descritor grande demais: "+path.name)
    try:
        s=path.read_text(encoding="utf-8-sig",errors="strict");ext=path.suffix.lower()
        if ext==".cue":
            out=[]
            for line in s.splitlines():
                if re.match(r"^\s*FILE(?:\s|$)",line,re.I):
                    m=ct.SAFE_CUE.fullmatch(line.strip())
                    if not m:raise ValueError("linha FILE invalida")
                    out.append(m.group(1) or m.group(2))
        elif ext==".m3u":
            out=[x.strip() for x in s.splitlines() if x.strip() and not x.lstrip().startswith("#")]
        else:
            import shlex
            rows=[x for x in s.splitlines() if x.strip()]
            if not rows or int(rows[0])!=len(rows)-1:raise ValueError("numero de faixas")
            out=[]
            for row in rows[1:]:
                cols=shlex.split(row)
                if len(cols)!=6:raise ValueError("faixa invalida")
                for i in (0,1,2,3,5):int(cols[i])
                out.append(cols[4])
        if not out or len(set(out))!=len(out):raise ValueError("referencia vazia ou duplicada")
        if validate_names:
            for r in out:safe(r)
        return out
    except (OSError,ValueError,UnicodeError,IndexError) as e:raise UnsafeDelete("Descritor invalido: "+path.name+" ("+str(e)+")") from e
def scan(root,kind):
    if kind not in ct.SYSTEMS or kind.casefold() in {"bios","ports","system","tools"}:raise UnsafeDelete("Sistema nao suportado")
    root=real_dir(root);folder=root/kind
    if absent(folder):return []
    real_dir(folder,root)
    if folder.stat().st_dev!=root.stat().st_dev or os.path.ismount(folder):raise UnsafeDelete("Biblioteca montada em outro volume")
    allowed=set(ct.SYSTEMS[kind][1].lower().split());files={};folded={}
    for p in folder.iterdir():
        n=p.name;ext=p.suffix.lower()
        if n.startswith("."):continue
        if not ct.safe_name(n):
            if ext in allowed or ext in ct.DESCRIPTORS:raise UnsafeDelete("Nome inseguro")
            continue
        if n.casefold() in folded:raise UnsafeDelete("Nomes ambiguos: "+n)
        folded[n.casefold()]=n
        if p.is_symlink():
            if ext in allowed or ext in ct.DESCRIPTORS:raise UnsafeDelete("Link de ROM/descritor")
            continue
        if p.is_file():files[n]=p
    candidates={n for n,p in files.items() if p.suffix.lower() in allowed and not protected(n)}
    links={};inbound={}
    for n,p in files.items():
        ext=p.suffix.lower()
        if ext not in ct.DESCRIPTORS:continue
        if n not in candidates:raise UnsafeDelete("Descritor nao suportado")
        out=strict_refs(p)
        for r in out:
            if r not in files or not ct.normal_file(files[r]):raise UnsafeDelete("Referencia ausente, pasta ou link: "+r)
            if protected(r):raise UnsafeDelete("Referencia protegida: "+r)
            if ext==".m3u":
                if r not in candidates:raise UnsafeDelete("Playlist aponta para tipo desconhecido")
            elif files[r].suffix.lower() not in TRACK[ext]:raise UnsafeDelete("Faixa nao reconhecida")
            if r in inbound:raise UnsafeDelete("Arquivo compartilhado: "+r)
            inbound[r]=n
        links[n]=tuple(out)
    visiting=set();done=set()
    def check(n):
        if n in visiting:raise UnsafeDelete("Ciclo de descritores")
        if n in done:return
        visiting.add(n)
        for r in links.get(n,()):check(r)
        visiting.remove(n);done.add(n)
    def expand(n):
        out={n}
        for r in links.get(n,()):out.update(expand(r))
        return out
    for n in links:check(n)
    families={};groups=[]
    for n in sorted(candidates,key=str.casefold):
        if n in inbound:continue
        names=expand(n);m=DISC_NUM.search(Path(n).stem)
        if not m:groups.append((n,names));continue
        key=ct.DISC.sub("",Path(n).stem).strip().casefold()
        families.setdefault(key,[]).append((int(m.group(1)),n,names))
    for parts in families.values():
        nums=[x[0] for x in parts]
        if len(nums)!=len(set(nums)):raise UnsafeDelete("Variante de disco ambigua")
        parts.sort();groups.append((parts[0][1],set().union(*(x[2] for x in parts))))
    games=[];allnames=set()
    for n,names in groups:
        if allnames&names:raise UnsafeDelete("Associacao compartilhada")
        allnames.update(names);ordered=tuple(sorted(names,key=str.casefold))
        for x in ordered:safe(x)
        games.append(ct.Game(ct.DISC.sub("",Path(n).stem).strip(),ordered,sum(files[x].stat().st_size for x in ordered)))
    return sorted(games,key=lambda g:(g.name.casefold(),g.files))
def new_dir(path):
    path.mkdir(mode=0o700);return real_dir(path,path.parent)
def existing_dir(path):return new_dir(path) if absent(path) else real_dir(path,path.parent)
def _rename(src,dst):
    real_dir(src.parent);real_dir(dst.parent)
    flags=os.O_RDONLY|os.O_DIRECTORY|getattr(os,"O_NOFOLLOW",0)
    a=os.open(str(src.parent),flags)
    try:
        b=os.open(str(dst.parent),flags)
        try:
            try:os.stat(dst.name,dir_fd=b,follow_symlinks=False)
            except FileNotFoundError:pass
            else:raise UnsafeDelete("Destino apareceu: "+dst.name)
            libc=C.CDLL(None,use_errno=True);call=getattr(libc,"renameat2",None)
            if call is not None:
                if call(a,os.fsencode(src.name),b,os.fsencode(dst.name),1)==0:return
                err=C.get_errno()
                if err not in (errno.ENOSYS,errno.EINVAL,errno.EOPNOTSUPP):raise OSError(err,os.strerror(err))
            stage=dst.parent
            if stage.name!="files" or not re.fullmatch(r"[0-9a-f]{32}",stage.parent.name) or stage.parent.parent.name!=STAGE:
                raise RenameUnsupported("Sistema sem rename seguro; arquivos preservados na lixeira")
            # Unique transaction staging only; never fall back into library.
            try:os.stat(dst.name,dir_fd=b,follow_symlinks=False)
            except FileNotFoundError:pass
            else:raise UnsafeDelete("Destino apareceu: "+dst.name)
            os.rename(src.name,dst.name,src_dir_fd=a,dst_dir_fd=b)
        finally:os.close(b)
    finally:os.close(a)
def _unlink(path):
    real_dir(path.parent);fd=os.open(str(path.parent),os.O_RDONLY|os.O_DIRECTORY|getattr(os,"O_NOFOLLOW",0))
    try:
        st=os.stat(path.name,dir_fd=fd,follow_symlinks=False)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise UnsafeDelete("Staging mudou")
        os.unlink(path.name,dir_fd=fd)
    finally:os.close(fd)
def journal(path):
    fd=os.open(str(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
    def event(label,**fields):
        b=(json.dumps({"time":time.strftime("%Y-%m-%d %H:%M:%S"),"event":label,**fields},ensure_ascii=True,sort_keys=True)+"\n").encode("ascii")
        while b:
            n=os.write(fd,b)
            if n<=0:raise IOError("Falha ao gravar auditoria")
            b=b[n:]
        os.fsync(fd)
    return fd,event
def manifest(path,obj,sync):
    tmp=path.with_suffix(".new")
    fd=os.open(str(tmp),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"w",encoding="ascii") as out:
        json.dump(obj,out,ensure_ascii=True,sort_keys=True,indent=1);out.flush();os.fsync(out.fileno())
    os.replace(tmp,path);sync()
def human_bytes(n):
    return "%.1f MiB"%(n/(1024**2)) if n>=1024**2 else "%.1f KiB"%(n/1024) if n>=1024 else "%d B"%n
class Controller:
    def __init__(self,roots,validate,tf1_writer,log_directory,do_sync=os.sync):
        if set(roots)!={"TF1","TF2"}:raise UnsafeDelete("Cartoes invalidos")
        self.roots={k:Path(v).absolute() for k,v in roots.items()}
        if self.roots["TF1"]==self.roots["TF2"]:raise UnsafeDelete("Cartoes iguais")
        self.validate=validate;self.tf1_writer=tf1_writer;self.log_directory=Path(log_directory).absolute();self.sync=do_sync
        self._pending={};self._restore_pending={}
    def _check(self,card):
        if card not in self.roots:raise UnsafeDelete("Cartao invalido")
        self.validate()
        for p in self.roots.values():real_dir(p)
        a,b=self.roots.values()
        if a.resolve()==b.resolve() or a in b.parents or b in a.parents:raise UnsafeDelete("Raizes sobrepostas")
        return self.roots[card]
    def inventory(self,card,kind):return scan(self._check(card),kind)
    def _cross_reference_guard(self,card,kind,names):
        target={str(self.roots[card]/kind/n).casefold() for n in names}
        for c,root in self.roots.items():
            for k in ct.SYSTEMS:
                if c==card and k==kind:continue
                folder=root/k
                if not folder.is_dir() or folder.is_symlink():continue
                for desc in folder.iterdir():
                    if desc.suffix.lower() not in ct.DESCRIPTORS or not ct.normal_file(desc):continue
                    try:refs=strict_refs(desc,False)
                    except UnsafeDelete:continue
                    for ref in refs:
                        if "\x00" in ref:continue
                        if os.path.normpath(os.path.join(str(folder),ref.replace("\\","/"))).casefold() in target:
                            raise UnsafeDelete("Referencia externa conhecida: "+c+"/"+k+"/"+desc.name)
    def preview(self,card,kind,selected,mode="trash",progress=lambda _:None):
        if mode not in {"trash","permanent"}:raise UnsafeDelete("Modo invalido")
        root=self._check(card);current={g.files:g for g in scan(root,kind)}
        if not selected:raise UnsafeDelete("Selecione jogos")
        keys=[g.files for g in selected]
        if len(keys)!=len(set(keys)) or any(current.get(k)!=g for k,g in zip(keys,selected)):raise UnsafeDelete("Selecao alterada")
        names=tuple(sorted({n for g in selected for n in g.files},key=str.casefold));self._cross_reference_guard(card,kind,names)
        entries=[]
        for n in names:
            safe(n);progress("Lendo "+n);entries.append(nofollow_hash(root/kind/n,progress))
        p=Plan(uuid.uuid4().hex,card,kind,mode,tuple(selected),tuple(entries),"EXCLUIR-"+secrets.token_hex(4).upper(),sum(e.size for e in entries),sum(e.allocated for e in entries))
        self._pending[p.id]=p;return p
    def cancel(self,p):
        self._pending.pop(p.id,None);self._restore_pending.pop(p.id,None)
    def _entrycheck(self,path,e,progress=lambda _:None):
        a=nofollow_hash(path,progress)
        if (a.size,a.sha256,a.mtime_ns)!=(e.size,e.sha256,e.mtime_ns):raise UnsafeDelete("Plano desatualizado: "+e.name)
    def _revalidate(self,p,progress=lambda _:None):
        root=self._check(p.card);curr={g.files:g for g in scan(root,p.platform)}
        if any(curr.get(g.files)!=g for g in p.games):raise UnsafeDelete("Biblioteca mudou; confirme de novo")
        self._cross_reference_guard(p.card,p.platform,[e.name for e in p.entries])
        for e in p.entries:self._entrycheck(root/p.platform/e.name,e,progress)
        return root
    def _audit(self,ident):
        logdir=real_dir(self.log_directory)
        if self.roots["TF2"] not in logdir.parents:raise UnsafeDelete("Auditoria precisa estar no TF2")
        return journal(logdir/("delete-"+ident+".jsonl"))
    def commit(self,p,confirmation,progress=lambda _:None):
        pending=self._pending.pop(p.id,None)
        if pending!=p or not isinstance(confirmation,str) or not hmac.compare_digest(p.token,confirmation):raise UnsafeDelete("Confirmacao ausente/incorreta")
        root=self._revalidate(p,progress);fd,audit=self._audit(p.id);writer=self.tf1_writer if p.card=="TF1" else nullcontext
        try:
            before=shutil.disk_usage(root).free
            audit("CONFIRMED",card=p.card,platform=p.platform,mode=p.mode,files=[e.name for e in p.entries],logical_bytes=p.logical_bytes,allocated_estimate=p.allocated_bytes);self.sync()
            with writer():
                root=self._revalidate(p,progress)
                tx=new_dir(existing_dir(root/STAGE)/p.id);staged=new_dir(tx/"files");mf=tx/"manifest.json"
                meta={"version":1,"id":p.id,"card":p.card,"platform":p.platform,"mode":p.mode,"state":"staging","files":[e.__dict__ for e in p.entries]}
                manifest(mf,meta,self.sync);moved=[];permanent_started=False
                try:
                    for idx,e in enumerate(p.entries,1):
                        a,b=root/p.platform/e.name,staged/e.name
                        self._entrycheck(a,e,progress)
                        progress("Preparando %d/%d: %s"%(idx,len(p.entries),e.name));audit("STAGE_BEGIN",name=e.name,sha256=e.sha256)
                        _rename(a,b);moved.append(e);self.sync();self._entrycheck(b,e,progress);audit("STAGE_OK",name=e.name)
                    meta["state"]="staged";manifest(mf,meta,self.sync)
                    if p.mode=="permanent":
                        for e in p.entries:self._entrycheck(staged/e.name,e,progress)
                        for e in p.entries:
                            if not absent(root/p.platform/e.name):raise UnsafeDelete("Arquivo surgiu na origem")
                        meta["state"]="committing";manifest(mf,meta,self.sync)
                        for idx,e in enumerate(p.entries,1):
                            progress("Excluindo %d/%d: %s"%(idx,len(p.entries),e.name))
                            path=staged/e.name;self._entrycheck(path,e,progress);audit("REMOVE_BEGIN",name=e.name,sha256=e.sha256)
                            permanent_started=True;_unlink(path);self.sync()
                            if not absent(path):raise IOError("Arquivo ainda existe")
                            audit("REMOVED",name=e.name)
                        meta["state"]="committed";manifest(mf,meta,self.sync);staged.rmdir()
                    else:
                        meta["state"]="trash";manifest(mf,meta,self.sync);audit("TRASH_READY",transaction=p.id)
                    self.sync()
                except BaseException:
                    failed=[]
                    if not permanent_started:
                        for e in reversed(moved):
                            a,b=root/p.platform/e.name,staged/e.name
                            try:
                                self._entrycheck(b,e);audit("ROLLBACK_BEGIN",name=e.name);_rename(b,a);self.sync();audit("ROLLBACK_OK",name=e.name)
                            except BaseException:failed.append(e.name)
                        meta["state"]="recovery_required" if failed else "rolled_back"
                    else:meta["state"]="recovery_required"
                    try:manifest(mf,meta,self.sync)
                    except BaseException:pass
                    raise
            self._check(p.card)
            for e in p.entries:
                if not absent(root/p.platform/e.name):raise UnsafeDelete("Origem reapareceu")
                if p.mode=="trash":self._entrycheck(staged/e.name,e)
            delta=shutil.disk_usage(root).free-before
            audit("DONE",mode=p.mode,logical_bytes=p.logical_bytes,observed_free_delta=delta,transaction=p.id);self.sync()
            return {"mode":p.mode,"transaction":p.id,"logical_bytes":p.logical_bytes,"allocated_estimate":p.allocated_bytes,"observed_free_delta":delta,"log":str(self.log_directory/("delete-"+p.id+".jsonl"))}
        except BaseException as e:
            try:audit("ABORT",message=str(e))
            except BaseException:pass
            raise
        finally:os.close(fd)
    def _trash_info(self,card,ident):
        if not re.fullmatch(r"[0-9a-f]{32}",ident):raise UnsafeDelete("Transacao invalida")
        root=self._check(card);trash=real_dir(root/STAGE,root);tx=real_dir(trash/ident,trash);staged=real_dir(tx/"files",tx);mf=tx/"manifest.json"
        if not ct.normal_file(mf) or mf.stat().st_size>16*1024*1024:raise UnsafeDelete("Manifesto invalido")
        meta=json.loads(mf.read_text(encoding="ascii"))
        if (meta.get("version"),meta.get("id"),meta.get("card"),meta.get("mode"),meta.get("state"))!=(1,ident,card,"trash","trash"):raise UnsafeDelete("Transacao nao recuperavel automaticamente")
        k=meta.get("platform");files=meta.get("files")
        if k not in ct.SYSTEMS or not isinstance(files,list) or not files:raise UnsafeDelete("Manifesto invalido")
        allowed=set(ct.SYSTEMS[k][1].split())|set().union(*TRACK.values());names=set()
        for f in files:
            e=Entry(**f);safe(e.name)
            if e.name.casefold() in names or Path(e.name).suffix.lower() not in allowed or not isinstance(e.size,int) or e.size<0 or not re.fullmatch(r"[0-9a-f]{64}",e.sha256):raise UnsafeDelete("Manifesto invalido")
            names.add(e.name.casefold())
        if {x.name.casefold() for x in staged.iterdir()}!=names:raise UnsafeDelete("Arquivos inesperados")
        return meta,staged
    def trash_transactions(self,card):
        root=self._check(card);trash=root/STAGE
        if absent(trash):return []
        real_dir(trash,root);out=[]
        for p in trash.iterdir():
            if not re.fullmatch(r"[0-9a-f]{32}",p.name):continue
            try:m,_=self._trash_info(card,p.name)
            except (UnsafeDelete,OSError,ValueError,TypeError,KeyError):continue
            out.append((p.name,m["platform"],sum(x["size"] for x in m["files"])))
        return sorted(out)
    def preview_restore(self,card,ident):
        m,staged=self._trash_info(card,ident);k=m["platform"];root=self._check(card);folder=real_dir(root/k,root)
        entries=tuple(Entry(**f) for f in m["files"]);current={x.name.casefold() for x in folder.iterdir()}
        for e in entries:
            if e.name.casefold() in current:raise UnsafeDelete("Conflito ao recuperar")
            self._entrycheck(staged/e.name,e)
        p=RestorePlan(ident,card,k,entries,"RESTAURAR-"+secrets.token_hex(4).upper());self._restore_pending[ident]=p;return p
    def _copy_restore(self,p,m,staged,folder,audit,progress):
        # FUSE/exFAT may reject RENAME_NOREPLACE. Retain ALL trash copies until
        # every destination is exclusive-created, fsynced and verified.
        reserve=sum(max(e.size,e.allocated) for e in p.entries)+1024*1024
        if shutil.disk_usage(folder).free<reserve:
            raise UnsafeDelete("Espaco insuficiente para restauracao segura por copia")
        mf=staged.parent/"manifest.json";made={};committed=False
        m["state"]="restoring_copy";manifest(mf,m,self.sync)
        try:
            for e in p.entries:
                self._check(p.card);real_dir(folder);real_dir(staged)
                self._entrycheck(staged/e.name,e,progress)
                progress("Copiando da lixeira "+e.name);audit("COPY_RESTORE_BEGIN",name=e.name,sha256=e.sha256)
                if e.name.casefold() in {x.name.casefold() for x in folder.iterdir()}:
                    raise UnsafeDelete("Conflito: "+e.name)
                src=staged/e.name;dst=folder/e.name
                sf=os.open(str(src),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
                try:
                    st=os.fstat(sf)
                    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise UnsafeDelete("Origem insegura")
                    df=os.open(str(dst),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o666)
                    try:
                        ds=os.fstat(df);made[e.name]=(ds.st_dev,ds.st_ino)
                        h=hashlib.sha256();total=0
                        while True:
                            b=os.read(sf,1024*1024)
                            if not b:break
                            h.update(b);total+=len(b)
                            while b:
                                n=os.write(df,b)
                                if n<=0:raise IOError("Falha ao restaurar")
                                b=b[n:]
                            if total%(16*1024*1024)==0:progress("Copiando %s: %d/%d B"%(e.name,total,e.size))
                        end=os.fstat(sf)
                        if (st.st_size,st.st_mtime_ns,st.st_ino,st.st_dev)!=(end.st_size,end.st_mtime_ns,end.st_ino,end.st_dev) or total!=e.size or h.hexdigest()!=e.sha256:
                            raise UnsafeDelete("Origem mudou durante copia")
                        os.fsync(df)
                    finally:os.close(df)
                finally:os.close(sf)
                self.sync();self._restore_content_check(dst,e,made[e.name],progress)
                audit("COPY_RESTORE_VERIFIED",name=e.name)
            # Recheck both sides before committing. The manifest is a durable
            # commit marker, before any trash copy can be removed.
            for e in p.entries:
                self._check(p.card);self._entrycheck(staged/e.name,e,progress)
                self._restore_content_check(folder/e.name,e,made[e.name],progress)
            self.sync();audit("ALL_RESTORED_VERIFIED",transaction=p.id);self.sync()
            m["state"]="restored_cleanup_pending";manifest(mf,m,self.sync);committed=True
            for e in p.entries:
                self._check(p.card);self._restore_content_check(folder/e.name,e,made[e.name],progress)
                self._entrycheck(staged/e.name,e,progress);audit("TRASH_REMOVE_BEGIN",name=e.name)
                _unlink(staged/e.name);self.sync();audit("TRASH_REMOVED",name=e.name)
            m["state"]="restored";manifest(mf,m,self.sync);staged.rmdir();self.sync()
        except BaseException:
            if not committed:
                # Originals remain in trash. Roll back only files whose identity
                # still matches the exclusive fd we created; never an intruder.
                # If identity/mount verification fails, leave the copy alone.
                failed=[]
                for name,identity in reversed(list(made.items())):
                    try:
                        self._check(p.card);real_dir(folder);q=folder/name
                        st=q.lstat()
                        if (st.st_dev,st.st_ino)!=identity or not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
                            raise UnsafeDelete("Destino mudou")
                        audit("COPY_ROLLBACK_BEGIN",name=name);_unlink(q);self.sync();audit("COPY_ROLLBACK_OK",name=name)
                    except BaseException:failed.append(name)
                m["state"]="recovery_required" if failed else "trash"
                try:manifest(mf,m,self.sync)
                except BaseException:pass
            # Once committed, never remove a destination or revert the marker.
            # Interrupted cleanup keeps remaining trash copies for manual review.
            raise
    def _restore_content_check(self,path,e,identity=None,progress=lambda _:None):
        a=nofollow_hash(path,progress);st=path.lstat()
        if (a.size,a.sha256)!=(e.size,e.sha256) or (identity is not None and (st.st_dev,st.st_ino)!=identity):
            raise UnsafeDelete("Destino nao confere: "+e.name)
    def restore(self,p,confirmation,progress=lambda _:None):
        pending=self._restore_pending.pop(p.id,None)
        if pending!=p or not isinstance(confirmation,str) or not hmac.compare_digest(p.token,confirmation):raise UnsafeDelete("Confirmacao ausente/incorreta")
        root=self._check(p.card);fd,audit=self._audit("restore-"+p.id+"-"+uuid.uuid4().hex[:8]);writer=self.tf1_writer if p.card=="TF1" else nullcontext
        try:
            audit("RESTORE_CONFIRMED",card=p.card,platform=p.platform,files=[e.name for e in p.entries]);self.sync()
            with writer():
                m,staged=self._trash_info(p.card,p.id)
                if tuple(Entry(**f) for f in m["files"])!=p.entries:raise UnsafeDelete("Manifesto mudou")
                folder=real_dir(root/p.platform,root);current={x.name.casefold() for x in folder.iterdir()}
                for e in p.entries:
                    if e.name.casefold() in current:raise UnsafeDelete("Conflito: "+e.name)
                    self._entrycheck(staged/e.name,e)
                moved=[]
                try:
                    for e in p.entries:
                        progress("Restaurando "+e.name);audit("RESTORE_BEGIN",name=e.name);_rename(staged/e.name,folder/e.name);moved.append(e);self.sync();self._entrycheck(folder/e.name,e);audit("RESTORED",name=e.name)
                    m["state"]="restored";manifest(staged.parent/"manifest.json",m,self.sync);staged.rmdir();self.sync()
                except RenameUnsupported:
                    # Fallback only before any rename succeeded; mixed transactions
                    # are not converted to copies after moving source files.
                    if moved:
                        m["state"]="recovery_required";manifest(staged.parent/"manifest.json",m,self.sync);raise
                    audit("RENAME_UNSUPPORTED",transaction=p.id)
                    self._copy_restore(p,m,staged,folder,audit,progress)
                except BaseException:
                    failed=[]
                    for e in reversed(moved):
                        try:self._entrycheck(folder/e.name,e);_rename(folder/e.name,staged/e.name);self.sync()
                        except BaseException:failed.append(e.name)
                    m["state"]="recovery_required" if failed else "trash"
                    try:manifest(staged.parent/"manifest.json",m,self.sync)
                    except BaseException:pass
                    raise
            self._check(p.card)
            for e in p.entries:self._restore_content_check(root/p.platform/e.name,e)
            audit("RESTORE_DONE",transaction=p.id);self.sync()
        except BaseException as e:
            try:audit("RESTORE_ABORT",message=str(e))
            except BaseException:pass
            raise
        finally:os.close(fd)
        return sum(e.size for e in p.entries)
def production():
    ct.validate_mounts()
    if "ro" not in ct.mount_field(ct.TF1,"OPTIONS").split(",") or "rw" not in ct.mount_field(ct.TF2,"OPTIONS").split(","):raise UnsafeDelete("Montagens RO/RW inesperadas")
    def check():
        ct.validate_mounts()
        if "rw" not in ct.mount_field(ct.TF2,"OPTIONS").split(","):raise UnsafeDelete("TF2 nao gravavel")
        mounts=set(subprocess.check_output(["findmnt","-rn","-o","TARGET"],text=True).splitlines())
        for root in (ct.TF1,ct.TF2):
            for kind in ct.SYSTEMS:
                if str(root/kind) in mounts:raise UnsafeDelete("Biblioteca com montagem separada")
    return Controller({"TF1":ct.TF1,"TF2":ct.TF2},check,ct.tf1_write,ct.TF2/"ports"/"Corvino"/"logs",ct.sync)
def menu(controller,screen,joy,pick=ct.pick):
    def acknowledge(body):
        screen.show("CORVINO MANAGER\n"+body+"\nA/B: voltar  SELECT: sair")
        while True:
            k=joy.read()
            if k=="EXIT":raise ct.UserExit()
            if k in ("A","B"):return
    def ask(key,body):
        screen.show(body+"\n"+key+": confirmar | B: cancelar")
        while True:
            k=joy.read()
            if k=="EXIT":raise ct.UserExit()
            if k in (key,"B"):return k==key
    while True:
        i=pick(screen,joy,"Excluir jogos","Saves protegidos",["TF1","TF2","RECUPERAR LIXEIRA","VOLTAR"])
        if i is None or i==3:return
        p=None
        try:
            if i==2:
                c=pick(screen,joy,"Recuperar","Cartao",["TF1","TF2","CANCELAR"])
                if c is None or c==2:continue
                card=("TF1","TF2")[c];txs=controller.trash_transactions(card)
                if not txs:acknowledge("Nenhuma lixeira recuperavel.");continue
                t=pick(screen,joy,"Lixeira "+card,"Nao sobrescreve",[f"{ct.SYSTEMS[k][0]} {human_bytes(sz)} {ident[:6]}" for ident,k,sz in txs]+["CANCELAR"])
                if t is None or t==len(txs):continue
                p=controller.preview_restore(card,txs[t][0]);rows=[e.name for e in p.entries]
                a=pick(screen,joy,"REVISAR RESTAURACAO",card,["CANCELAR"]+rows+["CONFIRMAR"])
                if a!=len(rows)+1 or not ask("START","RESTaurar "+p.token):controller.cancel(p);continue
                controller.restore(p,p.token,lambda x:screen.show("NAO DESLIGUE\n"+x));acknowledge("RESTAURADO. Atualize biblioteca.");continue
            card=("TF1","TF2")[i];platforms=[];blocked=0
            for k in ct.SYSTEMS:
                try:g=controller.inventory(card,k)
                except UnsafeDelete:blocked+=1;continue
                if g:platforms.append((k,g))
            if not platforms:acknowledge("Nenhuma biblioteca segura.");continue
            k=pick(screen,joy,card,"Bibliotecas bloqueadas: "+str(blocked),[ct.SYSTEMS[x][0] for x,_ in platforms]+["VOLTAR"])
            if k is None or k==len(platforms):continue
            kind,games=platforms[k];sel=pick(screen,joy,ct.SYSTEMS[kind][0],"Marque jogos",["%s %s [%s] (%d)"%(human_bytes(g.size),g.name,Path(g.files[0]).suffix,len(g.files)) for g in games],True)
            if sel is None:continue
            mode=pick(screen,joy,"Modo","Lixeira nao libera espaco",["LIXEIRA","PERMANENTE","CANCELAR"])
            if mode is None or mode==2:continue
            p=controller.preview(card,kind,[games[j] for j in sel],("trash","permanent")[mode],lambda x:screen.show("GERANDO PREVIA\n"+x))
            rows=[f"{e.size} B {e.name}" for e in p.entries]
            a=pick(screen,joy,"REVISAR "+card,"%d arquivos | %s | disco ~%s"%(len(rows),human_bytes(p.logical_bytes),human_bytes(p.allocated_bytes)),["CANCELAR"]+rows+["CONFIRMAR"])
            if a!=len(rows)+1:controller.cancel(p);continue
            if not ask("X",("PERMANENTE: SEM DESFAZER" if mode else "LIXEIRA: AINDA OCUPA ESPACO")+"\n"+p.token):
                controller.cancel(p);continue
            if not ask("START","ULTIMA CONFIRMACAO\n"+p.token):controller.cancel(p);continue
            result=controller.commit(p,p.token,lambda x:screen.show("NAO DESLIGUE\n"+x));acknowledge("CONCLUIDO\n"+("Lixeira: espaco nao liberado" if not mode else "Diferenca livre: %d B"%result["observed_free_delta"])+"\nAtualize biblioteca.")
        except ct.UserExit:
            if p:controller.cancel(p)
            raise
        except Exception as e:
            if p:controller.cancel(p)
            acknowledge("INTERROMPIDO\n"+str(e)+"\nConfira log.")
