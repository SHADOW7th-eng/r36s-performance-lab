#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Read-only diagnostics and explicit inert-text log export/import."""
from dataclasses import dataclass
from pathlib import Path
import hashlib,hmac,os,re,secrets,shutil,stat,subprocess,time,unicodedata,uuid
import manager_backend as mb
import corvino_transfer as ct
MAX_LOG=16*1024*1024
MAX_TOTAL=64*1024*1024
MAX_VIEW=128*1024
MAX_ROWS=300
# Only known Corvino-generated or explicitly imported text names.
LOG=re.compile(r"^(?:focus|system|manager|delete|transfer|minetest|corvino|imported)-[A-Za-z0-9_.-]{1,140}\.(?:log|txt|jsonl)$",re.I)
INBOX=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_. -]{0,100}\.(?:log|txt|jsonl)$",re.I)
@dataclass(frozen=True)
class Diagnostics:
    rows:tuple;focus_status:str
@dataclass(frozen=True)
class LogInfo:
    name:str;size:int;mtime_ns:int;source:str="local"
@dataclass(frozen=True)
class LogView:
    name:str;lines:tuple;truncated:bool;sha256:str
@dataclass(frozen=True)
class ExportPlan:
    id:str;entries:tuple;hashes:tuple;logical_bytes:int;token:str;action:str
def clean(s):
    # No control sequences, ANSI, bidi controls, terminal escapes, or invisible
    # format characters. Retain tabs as spaces and newlines as line boundaries.
    return "".join(c if c=="\n" or not unicodedata.category(c).startswith("C") else " " if c=="\t" else "?" for c in s)
def mib(n):return "%.1f MiB"%(n/1048576)
def plain(p):
    p=Path(p)
    if p.is_symlink() or not p.is_dir() or p.resolve()!=p.absolute():raise mb.Unsafe("Pasta de logs insegura")
    return p
def info(p,source):
    st=p.lstat()
    if p.is_symlink() or not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_dev!=p.parent.stat().st_dev:raise mb.Unsafe("Log nao regular: "+p.name)
    if st.st_size>MAX_LOG:raise mb.Unsafe("Log excede limite de 16 MiB")
    return LogInfo(p.name,st.st_size,st.st_mtime_ns,source)
class SystemTools:
    def __init__(self,backend):
        self.b=backend;self.sysroot=Path("/");self.fixture_mode=False;self.fixture_focus=None;self.pending={}
    @classmethod
    def fixture(cls,backend,sysroot,focus_status=None):
        s=cls(backend);s.sysroot=plain(Path(sysroot));s.fixture_mode=True;s.fixture_focus=focus_status;return s
    def _read(self,rel,limit=65536):
        # Only fixed proc/sys paths generated internally; not arbitrary log data.
        p=self.sysroot/rel
        try:
            with p.open("rb") as f:
                b=f.read(limit+1)
            if len(b)>limit:return None
            return b.decode("ascii","strict").strip()
        except (OSError,UnicodeError):return None
    def _logs(self,source="local",create=False):
        self.b._validate();root=plain(self.b.logdir);card=plain(self.b.roots["TF2"])
        if root != card/"ports"/"Corvino"/"logs" or root.stat().st_dev!=card.stat().st_dev:raise mb.Unsafe("Logs fora de Corvino/TF2")
        if not self.fixture_mode:
            # Reject even same-device bind mounts inside the log hierarchy.
            mountinfo=self._read("proc/self/mountinfo",4*1024*1024)
            if mountinfo is None:raise mb.Unsafe("Nao foi possivel verificar montagens de logs")
            for line in mountinfo.splitlines():
                fields=line.split()
                if len(fields)<6:continue
                target=re.sub(r"\\([0-7]{3})",lambda m:chr(int(m.group(1),8)),fields[4])
                if target==str(root) or target.startswith(str(root)+"/") or (target.startswith(str(card)+"/") and str(root).startswith(target+"/")):raise mb.Unsafe("Montagem separada em logs")
        p=root if source=="local" else root/"inbox" if source=="inbox" else root/"exports" if source=="exports" else None
        if p is None:raise mb.Unsafe("Origem invalida")
        if create and not p.exists():p.mkdir(mode=0o700)
        if not p.exists() and not p.is_symlink():return None
        p=plain(p)
        if p.stat().st_dev!=card.stat().st_dev or (p!=root and os.path.ismount(p)):raise mb.Unsafe("Pasta externa de logs")
        return p
    def _path(self,i):
        if i.source not in ("local","inbox"):raise mb.Unsafe("Origem invalida")
        regex=LOG if i.source=="local" else INBOX
        if not regex.fullmatch(i.name) or "/" in i.name or "\\" in i.name:raise mb.Unsafe("Nome invalido")
        p=self._logs(i.source)
        if p is None:raise mb.Unsafe("Pasta indisponivel")
        q=p/i.name
        if info(q,i.source)!=i:raise mb.Unsafe("Log mudou; atualize a selecao")
        return q
    def logs(self,task,source="local"):
        if source not in ("local","inbox"):raise mb.Unsafe("Origem invalida")
        root=self._logs(source)
        if root is None:return ()
        regex=LOG if source=="local" else INBOX
        out=[];names=set()
        for p in root.iterdir():
            task.checkpoint()
            if not regex.fullmatch(p.name):continue
            if p.name.casefold() in names:raise mb.Unsafe("Nomes de logs ambiguos")
            names.add(p.name.casefold())
            try:out.append(info(p,source))
            except (OSError,mb.Unsafe):continue
        return tuple(sorted(out,key=lambda i:(-i.mtime_ns,i.name.casefold())))
    def _load(self,i,task,view=False):
        p=self._path(i)
        fd=os.open(str(p),os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_BINARY",0))
        try:
            st=os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or (st.st_size,st.st_mtime_ns)!=(i.size,i.mtime_ns):raise mb.Unsafe("Log mudou")
            h=hashlib.sha256();chunks=[];total=0
            while True:
                task.checkpoint();b=os.read(fd,65536)
                if not b:break
                total+=len(b)
                if total>MAX_LOG:raise mb.Unsafe("Log excede limite")
                h.update(b);chunks.append(b)
            end=os.fstat(fd);now=p.lstat()
            if total!=i.size or (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)!=(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns) or (now.st_dev,now.st_ino)!=(end.st_dev,end.st_ino):raise mb.Unsafe("Log mudou")
            raw=b"".join(chunks)
            try:s=raw.decode("utf-8-sig","strict")
            except UnicodeError:raise mb.Unsafe("Log nao e texto UTF-8")
            if "\x00" in s:raise mb.Unsafe("Log binario bloqueado")
            if not view:return raw,h.hexdigest()
            truncated=len(raw)>MAX_VIEW
            if truncated:s=raw[-MAX_VIEW:].decode("utf-8","replace")
            lines=clean(s).splitlines()
            if len(lines)>MAX_ROWS:truncated=True;lines=lines[-MAX_ROWS:]
            # Bound each displayed row to avoid abusive line length.
            if any(len(x)>512 for x in lines):truncated=True
            return LogView(i.name,tuple(x[:512] for x in lines),truncated,h.hexdigest())
        finally:os.close(fd)
    def read_log(self,i,task):return self._load(i,task,True)
    def _focus(self,task):
        if self.fixture_mode and self.fixture_focus is not None:return self.fixture_focus
        # Installed evidence: fixed files only, never follow manifest paths
        # outside the known four wrappers; do not run a script or alter service.
        root=self.sysroot/"usr/local/share/corvino-auto-focus"
        expected={"/usr/local/bin/"+x+".sh" for x in ("AltSDL","n64","dreamcast","ppsspp")}
        def fixed(path,limit):
            try:
                if path.is_symlink() or not path.is_file() or path.resolve()!=path.absolute():return None
                with path.open("rb") as f:data=f.read(limit+1)
                return data if len(data)<=limit else None
            except OSError:return None
        launch=fixed(root/"launch.sh",1024*1024)
        mf=fixed(root/"installed.sha256",8192)
        installed="Foco nao confirmado"
        if launch and b"# CORVINO_TELEMETRY_V1" in launch and mf:
            try:
                hashes={}
                for line in mf.decode("ascii").splitlines():
                    m=re.fullmatch(r"([a-fA-F0-9]{64}) [ *](/usr/local/bin/(?:AltSDL|n64|dreamcast|ppsspp)\.sh)",line)
                    if not m or m.group(2) in hashes:raise ValueError("manifesto invalido")
                    hashes[m.group(2)]=m.group(1).lower()
                if set(hashes)!=expected:raise ValueError("manifesto incompleto")
                for path,h in hashes.items():
                    data=fixed(self.sysroot/path.lstrip("/"),1024*1024)
                    if data is None or hashlib.sha256(data).hexdigest()!=h:raise ValueError("hash divergente")
                installed="Instalado V2 (estado atual nao confirmado)" if b"# CORVINO_WAIT_ES_V2" in launch else "Instalado V1 (estado atual nao confirmado)"
            except (ValueError,UnicodeError):installed="Marcador presente; wrappers nao conferem"
        for i in self.logs(task):
            if i.name.startswith("focus-"):
                try:v=self.read_log(i,task)
                except (OSError,mb.Unsafe):continue
                msg=" ".join(v.lines).casefold()
                if "stop: es ainda ativo" in msg:installed+="; ultimo log STOP (ES ativo)"
                break
        return installed
    def diagnostics(self,task):
        self.b._validate();rows=[]
        d={}
        for line in (self._read("proc/meminfo") or "").splitlines():
            m=re.fullmatch(r"(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+([0-9]+)\s+kB",line)
            if m:d[m.group(1)]=int(m.group(2))*1024
        for label,key in (("RAM total","MemTotal"),("RAM disponivel","MemAvailable"),("Swap total","SwapTotal"),("Swap livre","SwapFree")):
            rows.append((label,mib(d[key]) if key in d else "Indisponivel"))
        swaps=self._read("proc/swaps");zram=False
        for l in (swaps or "").splitlines()[1:]:
            f=l.split()
            if len(f)==5 and f[0]=="/dev/zram0" and f[2].isdigit() and f[3].isdigit():
                zram=True;rows.append(("ZRAM swap",mib(int(f[3])*1024)+" / "+mib(int(f[2])*1024)))
        if not zram:rows.append(("ZRAM swap","Inativo" if swaps is not None else "Indisponivel"))
        z=self._read("sys/block/zram0/disksize")
        rows.append(("ZRAM capacidade",mib(int(z)) if z and z.isdigit() else "Indisponivel"))
        vm=self._read("proc/vmstat")
        if vm:
            m=re.search(r"(?m)^oom_kill ([0-9]+)$",vm)
            if m:rows.append(("OOM desde boot",m.group(1)))
        thermal=self.sysroot/"sys/class/thermal";n=0
        if thermal.is_dir():
            for p in sorted(thermal.glob("thermal_zone*"))[:32]:
                task.checkpoint()
                if not re.fullmatch(r"thermal_zone[0-9]+",p.name):continue
                reading=self._read("sys/class/thermal/"+p.name+"/temp");label=self._read("sys/class/thermal/"+p.name+"/type",256) or p.name
                if reading and re.fullmatch(r"-?\d+",reading) and -40000<=int(reading)<=200000:
                    rows.append(("Temp "+clean(label)[:30],"%.1f C"%(int(reading)/1000)));n+=1
        if not n:rows.append(("Temperatura","Indisponivel"))
        for c in self.b.capacity(task):
            rows.append((c.label+" livre",mib(c.free)+" / "+mib(c.total)))
            if self.fixture_mode:state="Fixture (sem montagem real)"
            else:
                try:
                    path=self.b.roots[c.label];src=ct.mount_field(path,"SOURCE");opts=ct.mount_field(path,"OPTIONS").split(",")
                    state=clean(src)+" "+("RO" if "ro" in opts else "RW" if "rw" in opts else "?")
                except (OSError,subprocess.SubprocessError):state="Indisponivel"
            rows.append((c.label+" montagem",state))
        focus=self._focus(task);rows.append(("Modo Foco",focus));self.b._validate();return Diagnostics(tuple(rows),focus)
    def _preview(self,infos,task,action):
        source="local" if action=="export" else "inbox"
        if not infos or len(infos)>100 or len(set(infos))!=len(infos) or any(i.source!=source for i in infos):raise mb.Unsafe("Selecao invalida")
        if sum(i.size for i in infos)>MAX_TOTAL:raise mb.Unsafe("Selecao excede 64 MiB")
        hashes=[]
        for i in infos:
            task.status("Verificando texto",i.name);_,h=self._load(i,task);hashes.append(h)
        p=ExportPlan(uuid.uuid4().hex,tuple(infos),tuple(hashes),sum(i.size for i in infos),"LOG-"+secrets.token_hex(8),action);self.pending[p.id]=p;return p
    def preview_export(self,infos,task):return self._preview(infos,task,"export")
    def preview_import(self,infos,task):return self._preview(infos,task,"import")
    def cancel(self,p):self.pending.pop(p.id,None)
    def _execute(self,p,token,task,action):
        if self.pending.pop(p.id,None)!=p or p.action!=action or not isinstance(token,str) or not hmac.compare_digest(token,p.token):raise mb.Unsafe("Confirmacao invalida")
        if shutil.disk_usage(self.b.roots["TF2"]).free < p.logical_bytes+8*1024*1024:raise mb.Unsafe("Espaco insuficiente")
        for i,h in zip(p.entries,p.hashes):
            if self._load(i,task)[1]!=h:raise mb.Unsafe("Log alterado")
        task.seal()
        with self.b._audit(p.id) as (audit,logpath):
            audit("CONFIRMED LOG "+action)
            try:
                result=self._write_logs(p,task,action,audit)
                audit("DONE LOG "+action);self.b.sync();result["log"]=str(logpath);return result
            except BaseException as ex:
                audit("ABORT LOG "+str(ex));raise
    def _write_logs(self,p,task,action,audit):
        base=self._logs("exports",True) if action=="export" else self._logs("local")
        dest=base/p.id if action=="export" else base
        if action=="export":dest.mkdir(mode=0o700)
        plain(dest)
        written=[]
        for idx,(i,h) in enumerate(zip(p.entries,p.hashes),1):
            task.status("Copiando log",i.name,idx-1,len(p.entries),"arquivos")
            base=self._logs("exports" if action=="export" else "local");plain(dest)
            if dest!=(base/p.id if action=="export" else base):raise mb.Unsafe("Destino mudou")
            name=i.name if action=="export" else "imported-"+p.id+"-"+str(idx)+".txt"
            raw,now=self._load(i,task)
            if now!=h:raise mb.Unsafe("Log alterado")
            q=dest/name
            # No overwrite; imports are text-only, never parsed or executed.
            audit("LOG_COPY_BEGIN "+i.name+" sha256="+h)
            with q.open("xb") as f:
                f.write(raw);f.flush();os.fsync(f.fileno())
            self.b.sync()
            if hashlib.sha256(q.read_bytes()).hexdigest()!=h:raise mb.Unsafe("Copia nao confere")
            audit("LOG_COPY_VERIFIED "+q.name+" sha256="+h);written.append(str(q))
        self.b._validate()
        return {"action":action,"path":str(dest),"files":len(written),"bytes":p.logical_bytes,"written":tuple(written)}
    def export(self,p,token,task):return self._execute(p,token,task,"export")
    def import_logs(self,p,token,task):return self._execute(p,token,task,"import")
