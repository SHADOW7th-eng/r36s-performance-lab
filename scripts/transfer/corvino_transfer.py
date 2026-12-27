#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Corvino Transfer: verified, local-only ROM transfers for an ArkOS dual-SD lab."""
import ctypes as C
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid

MIB = 1024 * 1024
SYSTEMS = {
    "psx": ("PlayStation", ".chd .pbp .cue .m3u .iso"),
    "n64": ("Nintendo 64", ".z64 .n64 .v64 .zip .7z"),
    "dreamcast": ("Dreamcast", ".chd .cdi .gdi .m3u"),
    "psp": ("PSP", ".iso .cso .pbp"),
    "pspminis": ("PSP Minis", ".iso .cso .pbp"),
    "nes": ("NES", ".nes .zip .7z"),
    "snes": ("SNES", ".sfc .smc .zip .7z"),
    "sfc": ("Super Famicom", ".sfc .smc .zip .7z"),
    "gba": ("GBA", ".gba .zip .7z"),
    "gb": ("Game Boy", ".gb .zip .7z"),
    "gbc": ("Game Boy Color", ".gbc .zip .7z"),
    "megadrive": ("Mega Drive", ".md .gen .smd .zip .7z"),
    "genesis": ("Genesis", ".md .gen .smd .zip .7z"),
    "mastersystem": ("Master System", ".sms .zip .7z"),
    "gamegear": ("Game Gear", ".gg .zip .7z"),
    "nds": ("Nintendo DS", ".nds .zip .7z"),
}
DESCRIPTORS = {".cue", ".m3u", ".gdi"}
DISC = re.compile(r"\s*[\[(](?:disc|disk|cd)\s*\d+(?:\s+of\s+\d+)?[\])]", re.I)
SAFE_CUE = re.compile(r'^\s*FILE\s+(?:"([^"]+)"|(\S+))\s+\S+', re.I)
@dataclass(frozen=True)
class Game:
    name: str
    files: tuple
    size: int

def normal_file(p):
    return p.is_file() and not p.is_symlink()

def refs(p):
    s = p.read_text(encoding="utf-8-sig", errors="strict")
    if p.suffix.lower() == ".m3u":
        out = [x.strip() for x in s.splitlines() if x.strip() and not x.lstrip().startswith("#")]
    elif p.suffix.lower() == ".cue":
        out = []
        for line in s.splitlines():
            m=SAFE_CUE.match(line)
            if m:
                out.append(m.group(1) or m.group(2))
    else:
        import shlex
        lines = [x for x in s.splitlines() if x.strip()]
        out = [shlex.split(x)[4] for x in lines[1:]]
        if int(lines[0]) != len(out):
            raise ValueError("GDI track count")
    if not out:
        raise ValueError("empty descriptor")
    if any(not safe_name(x) or x.startswith(".") for x in out):
        raise ValueError("nested/unsafe reference")
    return out

def safe_name(n):
    return n not in ("", ".", "..") and not any(x in n for x in ("/", "\\", "\x00", ":")) and all(ord(x) >= 32 for x in n)

def has_rom_candidates(folder,kind):
    """Cheap platform discovery: stop at the first recognized regular file.
    Full validation is deferred until selection; never used to authorize writes.
    """
    folder=Path(folder)
    if not folder.is_dir() or folder.is_symlink():
        return False
    allowed=set(SYSTEMS[kind][1].split())
    with os.scandir(folder) as entries:
        return any(not e.name.startswith(".") and safe_name(e.name)
            and Path(e.name).suffix.lower() in allowed and e.is_file(follow_symlinks=False)
            for e in entries)

def inventory(folder, kind):
    folder = Path(folder)
    if not folder.is_dir() or folder.is_symlink():
        return []
    # scandir allows filesystems that expose d_type to avoid extra stat calls.
    with os.scandir(folder) as entries:
        files={e.name:folder/e.name for e in entries
               if not e.name.startswith(".") and safe_name(e.name) and e.is_file(follow_symlinks=False)}
    allowed = set(SYSTEMS[kind][1].split())
    parent = {n:n for n in files}
    def root(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n
    def unite(a,b):
        parent[root(b)] = root(a)
    bad = set()
    candidates = {n for n,p in files.items() if p.suffix.lower() in allowed}
    for n in list(candidates):
        p = files[n]
        if p.suffix.lower() not in DESCRIPTORS:
            continue
        try:
            for r in refs(p):
                if r not in files:
                    bad.add(n)
                else:
                    unite(n,r)
                    if files[r].suffix.lower() in DESCRIPTORS and r not in candidates:
                        bad.add(n)
        except (OSError, ValueError, UnicodeError, IndexError):
            bad.add(n)
    # Group named multidisc images, and sidecar descriptors, conservatively.
    families = {}
    for n in candidates:
        stem = files[n].stem
        key = DISC.sub("", stem).strip().casefold()
        if key in families:
            unite(n, families[key])
        else:
            families[key] = n
    blocked = {root(n) for n in bad}
    groups = {}
    for n in files:
        groups.setdefault(root(n), []).append(n)
    games = []
    for k, names in groups.items():
        if k in blocked or not any(n in candidates for n in names):
            continue
        ordered = sorted(names,key=str.casefold)
        p = next((files[n] for n in ordered if files[n].suffix.lower()==".m3u"),
                 next(files[n] for n in ordered if n in candidates))
        games.append(Game(DISC.sub("", p.stem).strip(),tuple(ordered),sum(files[n].stat().st_size for n in ordered)))
    return sorted(games,key=lambda g:g.name.casefold())

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def copy_verified(src,dst,expected,progress=lambda x:None):
    if dst.exists() or dst.is_symlink():
        if not normal_file(dst) or digest(dst)!=expected:
            raise ValueError("Destino diferente: "+dst.name)
        return
    tmp=dst.parent/(".corvino-partial-"+uuid.uuid4().hex)
    try:
        with src.open("rb") as r,tmp.open("xb") as w:
            total=0
            for b in iter(lambda:r.read(1024*1024),b""):
                w.write(b)
                total+=len(b)
                if total%(16*MIB)==0:
                    progress("Copiando %s: %d MiB" % (src.name,total//MIB))
            w.flush()
            os.fsync(w.fileno())
        if digest(tmp)!=expected:
            raise IOError("SHA-256 divergente antes de publicar")
        if dst.exists() or dst.is_symlink():
            raise IOError("Destino apareceu durante a copia")
        os.rename(tmp,dst)
    finally:
        if tmp.exists():
            tmp.unlink()

def transfer(srcroot,dstroot,kind,games,*,move, writable=nullcontext, validate=lambda:None,
             free_bytes=None,reserve=128*MIB,progress=lambda x:None, sync=lambda:None,audit=lambda x:None,
             source_writable=nullcontext):
    """Copy all selected files before any deletion. Recheck after RO restore."""
    if kind not in SYSTEMS or not games:
        raise ValueError("Selecao invalida")
    srcroot,dstroot=Path(srcroot),Path(dstroot)
    srcdir,dstdir=srcroot/kind,dstroot/kind
    validate()
    if not srcdir.is_dir() or srcdir.is_symlink() or dstdir.is_symlink():
        raise ValueError("Pasta invalida")
    if dstdir.exists() and not dstdir.is_dir():
        raise ValueError("Destino nao e pasta")
    if srcroot.resolve()==dstroot.resolve():
        raise ValueError("Cartoes iguais")
    names=sorted({n for g in games for n in g.files},key=str.casefold)
    if any(not safe_name(n) for n in names):
        raise ValueError("Nome inseguro")
    # Re-inventory, reject stale or incomplete selection.
    current={g.files for g in inventory(srcdir,kind)}
    if not all(g.files in current for g in games):
        raise ValueError("Selecao mudou")
    plan=[]
    required=0
    existing={q.name.casefold():q.name for q in dstdir.iterdir()} if dstdir.is_dir() else {}
    for n in names:
        a,b=srcdir/n,dstdir/n
        if n.casefold() in existing and existing[n.casefold()] != n:
            raise ValueError("Conflito de maiusculas/minusculas: "+n)
        if not normal_file(a):
            raise ValueError("Origem mudou")
        progress("Verificando "+n)
        h=digest(a)
        if b.exists() or b.is_symlink():
            if not normal_file(b) or digest(b)!=h:
                raise ValueError("Conflito (sem sobrescrever): "+n)
        else:
            required += ((a.stat().st_size+65535)//65536)*65536
        plan.append((a,b,h))
        audit("SOURCE %s bytes=%d sha256=%s"%(n,a.stat().st_size,h))
    free=shutil.disk_usage(dstroot).free if free_bytes is None else free_bytes
    if free < required+reserve:
        raise ValueError("Espaco insuficiente no destino (inclui reserva)")
    audit("COPY_BEGIN free=%d required=%d move=%s"%(free,required,move))
    with writable():
        validate()
        dstdir.mkdir(exist_ok=True)
        for i,(a,b,h) in enumerate(plan,1):
            progress("%d/%d - %s" % (i,len(plan),a.name))
            copy_verified(a,b,h,progress)
        sync()
    validate()
    for a,b,h in plan:
        progress("Releitura SHA-256: "+b.name)
        if not normal_file(a) or not normal_file(b) or digest(a)!=h or digest(b)!=h:
            raise IOError("Falha na verificacao final: "+a.name)
        audit("DEST_VERIFIED "+b.name+" "+h)
    if move:
        # A read-only source (TF1) must be freshly mounted RW only after
        # every destination file has been successfully verified.
        audit("SOURCE_WRITE_BEGIN")
        with source_writable():
            validate()
            for a,b,h in plan:
                if not normal_file(a) or not normal_file(b) or digest(a)!=h or digest(b)!=h:
                    raise IOError("Falha antes de remover origem: "+a.name)
            for a,b,h in plan:
                a.unlink()
                audit("SOURCE_REMOVED "+a.name)
            sync()
        validate()
        for a,b,h in plan:
            if a.exists() or not normal_file(b) or digest(b)!=h:
                raise IOError("Falha na confirmacao da movimentacao: "+a.name)
        audit("SOURCE_WRITE_END")
    return sum(a_size for a_size in (b.stat().st_size for a,b,h in plan))

TF2=Path("/roms")
TF1=Path("/mnt/corvino-tf1")
def mount_field(path,field):
    return subprocess.check_output(["findmnt","-rn","-o",field,"--mountpoint",str(path)],text=True).strip()
def validate_mounts():
    if mount_field(TF2,"SOURCE")!="/dev/mmcblk2p1" or mount_field(TF1,"SOURCE")!="/dev/mmcblk1p3":
        raise RuntimeError("Montagens inesperadas. Nada alterado.")
    subprocess.run(["systemctl","is-active","--quiet","corvino-dualsd.service"],check=True)
def sync():
    os.sync()
# CORVINO_FRESH_EXFAT_V2
def mounted_source(path):
    r=subprocess.run(["findmnt","-rn","-o","SOURCE","--mountpoint",str(path)],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    return r.stdout.strip() if r.returncode==0 else None

def exfat_mount(mode):
    subprocess.run(["mount","-t","exfat","-o",mode+",uid=1002,gid=1002,umask=0022","/dev/mmcblk1p3",str(TF1)],check=True)

def write_probe():
    p=TF1/(".corvino-rw-probe-"+uuid.uuid4().hex)
    payload=b"CORVINO_WRITE_OK"
    try:
        with p.open("xb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        if p.read_bytes()!=payload:
            raise IOError("Teste de escrita TF1 nao confere")
    finally:
        if p.exists():p.unlink()

@contextmanager
def tf1_write():
    validate_mounts()
    if "ro" not in mount_field(TF1,"OPTIONS").split(","):
        raise RuntimeError("TF1 nao esta somente leitura; interrompido")
    targets=subprocess.check_output(["findmnt","-rn","-o","TARGET","-S","/dev/mmcblk1p3"],text=True).splitlines()
    if targets != [str(TF1)]:
        raise RuntimeError("TF1 tem mais de uma montagem; interrompido")
    # FUSE may keep a read-only backend even if VFS remount says rw.
    subprocess.run(["umount",str(TF1)],check=True)
    try:
        exfat_mount("rw")
        validate_mounts()
        if "rw" not in mount_field(TF1,"OPTIONS").split(","):
            raise RuntimeError("TF1 nao gravavel")
        write_probe()
        yield
    finally:
        sync()
        src=mounted_source(TF1)
        if src is not None:
            if src!="/dev/mmcblk1p3":
                raise RuntimeError("Montagem inesperada; nao desmontada")
            subprocess.run(["umount",str(TF1)],check=True)
        exfat_mount("ro")
        validate_mounts()
        if "ro" not in mount_field(TF1,"OPTIONS").split(","):
            raise RuntimeError("Nao foi possivel restaurar TF1 somente leitura")

class UserExit(Exception):
    pass

def clean_text(x):
    return "".join(c if ord(c)>=32 and ord(c)!=127 else "?" for c in str(x))
def mi(x):
    return "%d MiB"%(x//MIB)
def render_rows(title,subtitle,rows,selected=0,marked=None,footer="",height=12,width=54):
    marked=marked or set()
    top=max(0,min(selected-height//2,max(0,len(rows)-height)))
    out=["CORVINO TRANSFER",title,subtitle,"-"*min(width,54)]
    for i in range(top,min(top+height,len(rows))):
        prefix=(">" if i==selected else " ")+("[x] " if i in marked else "[ ] ")
        out.append(prefix+clean_text(rows[i])[:width-len(prefix)])
    out.extend(["-"*min(width,54),footer])
    return "\n".join(out)
class Joy:
    def __init__(self):
        self.s=C.CDLL("libSDL2-2.0.so.0")
        s=self.s
        s.SDL_Init.argtypes=[C.c_uint32]; s.SDL_Init.restype=C.c_int
        s.SDL_JoystickNameForIndex.argtypes=[C.c_int]; s.SDL_JoystickNameForIndex.restype=C.c_char_p
        s.SDL_JoystickOpen.argtypes=[C.c_int]; s.SDL_JoystickOpen.restype=C.c_void_p
        s.SDL_JoystickNumButtons.argtypes=[C.c_void_p]; s.SDL_JoystickNumButtons.restype=C.c_int
        s.SDL_JoystickGetButton.argtypes=[C.c_void_p,C.c_int]; s.SDL_JoystickGetButton.restype=C.c_uint8
        s.SDL_JoystickClose.argtypes=[C.c_void_p]
        if s.SDL_Init(0x200):
            raise RuntimeError("SDL joystick indisponivel")
        self.j=None
        for i in range(s.SDL_NumJoysticks()):
            if s.SDL_JoystickNameForIndex(i)==b"play_joystick":
                self.j=s.SDL_JoystickOpen(i)
                break
        if not self.j or s.SDL_JoystickNumButtons(self.j)<18:
            self.close()
            raise RuntimeError("Joystick nao corresponde ao perfil testado")
        self.previous=set()
        self.mapping={14:"UP",15:"DOWN",16:"LEFT",17:"RIGHT",0:"A",1:"B",2:"X",8:"EXIT",9:"START"}
    def read(self):
        while True:
            self.s.SDL_JoystickUpdate()
            now={i for i in self.mapping if self.s.SDL_JoystickGetButton(self.j,i)}
            new=now-self.previous
            self.previous=now
            if new:
                return self.mapping[min(new)]
            time.sleep(.04)
    def close(self):
        if getattr(self,"j",None):
            self.s.SDL_JoystickClose(self.j)
            self.j=None
        self.s.SDL_Quit()
class Screen:
    def __init__(self,tty="/dev/tty1"):
        self.f=open(tty,"w",encoding="utf-8",buffering=1)
        try: self.w,self.h=os.get_terminal_size(self.f.fileno())
        except OSError: self.w,self.h=54,25
        self.w=max(25,min(self.w,70)); self.h=max(12,self.h)
    def show(self,body):
        self.f.write("\x1b[?25l\x1b[2J\x1b[H\x1b[96m")
        self.f.write("\n".join(clean_text(x)[:self.w] for x in body.split("\n"))+"\x1b[0m\n")
        self.f.flush()
    def close(self):
        self.f.write("\x1b[0m\x1b[?25h\x1b[2J\x1b[H")
        self.f.close()
def pick(screen,joy,title,subtitle,rows,multiple=False):
    i=0; marked=set()
    while True:
        screen.show(render_rows(title,subtitle,rows,i,marked,
             "A: marca X: confirma B: volta SEL: sair" if multiple else "A: abrir B: voltar SELECT: sair",height=min(12,screen.h-8),width=screen.w))
        k=joy.read()
        if k=="EXIT": raise UserExit()
        if k=="B": return None
        if k=="UP": i=(i-1)%len(rows)
        if k=="DOWN": i=(i+1)%len(rows)
        if k=="LEFT": i=max(0,i-10)
        if k=="RIGHT": i=min(len(rows)-1,i+10)
        if k=="A":
            if not multiple: return i
            if i in marked: marked.remove(i)
            else: marked.add(i)
        if multiple and k in ("X","START") and marked: return sorted(marked)
def app(screen,joy,roots=(TF2,TF1),validator=validate_mounts,writer=tf1_write,do_sync=sync,reserve=128*MIB,audit=lambda x:None,enable_minetest=False,
        direction="TF2 > TF1",source_writer=nullcontext,back_label="SAIR"):
    a,b=roots
    src_label,dst_label=direction.split(" > ")
    def space(): return f"{src_label} livre {mi(shutil.disk_usage(a).free)} | {dst_label} {mi(shutil.disk_usage(b).free)}"
    def msg(s):
        screen.show("CORVINO TRANSFER\n\n"+s+"\n\nA ou B: voltar | SELECT: sair")
        while True:
            key=joy.read()
            if key=="EXIT":raise UserExit()
            if key in ("A","B"):break
    def progress(x):
        screen.show("CORVINO TRANSFER\nNao desligue!\n"+x)
        audit(x)
    kinds=None
    cache={}
    def invalidate(kind):
        nonlocal kinds
        cache.pop(kind,None)
        kinds=None
    while True:
        if kinds is None:
            kinds=[]
            for i,k in enumerate(SYSTEMS,1):
                screen.show("CORVINO TRANSFER\nAnalisando biblioteca...\n"+src_label+" | "+SYSTEMS[k][0]+
                            "\n%d/%d plataformas"%(i,len(SYSTEMS)))
                if has_rom_candidates(a/k,k):
                    kinds.append(k)
            if enable_minetest and (a/"ports"/"minetest"/"bin"/"luanti").is_file() and not (a/"ports"/"Corvino"/"Minetest.original.sh").exists():
                kinds.append("minetest")
        if not kinds: msg("Nenhum jogo elegivel.");return
        p=pick(screen,joy,direction,space(),["Minetest (dados estaticos)" if k=="minetest" else SYSTEMS[k][0] for k in kinds]+[back_label])
        if p is None or p==len(kinds):return
        kind=kinds[p]
        if kind=="minetest":
            screen.show("MINETEST: TF2 > TF1\nMove dados estaticos.\nMundos, configuracoes e cache ficam no TF2.\nVerificacao de todos arquivos e montagem.\nNao desligue.\n\nA: confirmar    B: cancelar")
            while True:
                k=joy.read()
                if k=="EXIT":raise UserExit()
                if k in ("A","B"):break
            if k=="B":continue
            invalidate(kind)
            try:
                from minetest_relocation import transfer_assets,commit_relocation,install_real
                audit("MINETEST_MOVE_CONFIRMED "+space())
                manifest=transfer_assets(a,b,writer,validator,do_sync,progress,audit,reserve=reserve)
                commit_relocation(a,manifest,install_real,do_sync,progress,audit)
            except Exception as e:
                audit("ERROR "+str(e));msg("INTERROMPIDO\n"+str(e))
            else:
                audit("DONE "+space());msg("MINETEST ASSETS OK\n"+space()+"\nTeste um mundo novo sem apagar o antigo.")
            continue
        if kind not in cache:
            screen.show("CORVINO TRANSFER\nAnalisando biblioteca...\n"+SYSTEMS[kind][0]+
                        "\nCarregando os jogos desta plataforma")
            cache[kind]=inventory(a/kind,kind)
        games=cache[kind]
        if not games:
            msg("Nenhum jogo valido nesta pasta.\nDescritores invalidos nao serao selecionados.")
            continue
        chosen=pick(screen,joy,SYSTEMS[kind][0],space(),
                    [f"{mi(g.size):>9}  {g.name}" for g in games],True)
        if chosen is None:continue
        sel=[games[i] for i in chosen]
        mode=pick(screen,joy,"Escolher operacao",f"{len(sel)} jogos / {mi(sum(g.size for g in sel))}",
                  ["COPIAR (manter os dois)","MOVER (origem removida apos SHA-256)"])
        if mode is None:continue
        screen.show("CONFIRMAR\n"+str(len(sel))+" jogos "+direction+"\n"+mi(sum(g.size for g in sel))+
                    "\n"+("MOVER arquivos ROM" if mode else "COPIAR arquivos ROM")+"\nSaves e metadados ficam intactos.\nPode exigir restaurar caminho de saves.\nNao desligue durante a operacao.\n\nA: confirmar   B: cancelar")
        while True:
            k=joy.read()
            if k=="EXIT":raise UserExit()
            if k in ("A","B"):break
        if k=="B":continue
        invalidate(kind)
        try:
            audit("CONFIRMED %s %s mode=%s games=%s %s"%(direction,kind,"move" if mode else "copy",", ".join(g.name for g in sel),space()))
            n=transfer(a,b,kind,sel,move=bool(mode),writable=writer,validate=validator,reserve=reserve,
                       progress=progress,sync=do_sync,audit=audit,source_writable=source_writer)
        except Exception as e:
            audit("ERROR "+str(e));msg("INTERROMPIDO\n"+str(e)+"\nVerifique antes de repetir.")
        else:
            audit("DONE "+space());msg("SHA-256 OK\n"+mi(n)+" confirmados.\nReinicie o menu para atualizar a lista.")
def bidirectional_app(screen,joy,roots=(TF2,TF1),validator=validate_mounts,
                      tf1_writer=tf1_write,do_sync=sync,reserve=128*MIB,
                      audit=lambda x:None,enable_minetest=False):
    """Only TF1 is temporarily writable; reverse copy never remounts it."""
    tf2,tf1=roots
    while True:
        validator()
        space=f"TF2 livre {mi(shutil.disk_usage(tf2).free)} | TF1 {mi(shutil.disk_usage(tf1).free)}"
        d=pick(screen,joy,"Direcao da transferencia",space,
               ["TF2 > TF1","TF1 > TF2","SAIR"])
        if d is None or d==2:
            return
        if d==0:
            audit("DIRECTION TF2->TF1")
            app(screen,joy,(tf2,tf1),validator,tf1_writer,do_sync,reserve,audit,
                enable_minetest=enable_minetest,back_label="VOLTAR")
        else:
            audit("DIRECTION TF1->TF2")
            app(screen,joy,(tf1,tf2),validator,nullcontext,do_sync,reserve,audit,
                direction="TF1 > TF2",source_writer=tf1_writer,back_label="VOLTAR")

def main():
    if os.geteuid()!=0:raise SystemExit("Requer root no console")
    validate_mounts()
    logs=TF2/"ports"/"Corvino"/"logs"
    logs.mkdir(exist_ok=True)
    log=logs/("transfer-"+uuid.uuid4().hex[:12]+".log")
    def audit(x):
        with log.open("a",encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S")+" "+clean_text(x)+"\n")
    audit("START BIDIRECTIONAL")
    @contextmanager
    def logged_writer():
        audit("TF1 REMOUNT RW BEGIN")
        try:
            with tf1_write():
                audit("TF1 RW OK")
                yield
        finally:
            try:
                audit("TF1 mount options: "+mount_field(TF1,"OPTIONS"))
            except Exception as e:
                audit("TF1 mount status unavailable: "+str(e))
            try:
                r=subprocess.run(["dmesg"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=5)
                for line in r.stdout.splitlines()[-30:]:
                    audit("KERNEL "+line)
            except Exception as e:
                audit("Kernel log unavailable: "+str(e))
    screen=Screen()
    joy=None
    try:
        joy=Joy()
        bidirectional_app(screen,joy,tf1_writer=logged_writer,audit=audit,enable_minetest=True)
    except UserExit:
        audit("USER_EXIT")
    except Exception as e:
        audit("ERROR "+str(e))
        screen.show("CORVINO TRANSFER\nERRO: "+str(e))
        time.sleep(6)
        raise
    finally:
        audit("EXIT")
        sync()
        if joy:joy.close()
        screen.close()
if __name__=="__main__":
    def stop(signum,frame):raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM,stop)
    main()
