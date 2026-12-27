# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Move only immutable Luanti assets; retain writable worlds and settings."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from corvino_transfer import digest, normal_file, MIB

ASSETS=("bin","builtin","games","libs.aarch64","fonts","po","license")
HELPER=r'''#!/bin/bash
# CORVINO_MINETEST_ASSETS_V2
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
set -Eeuo pipefail
base=/roms/ports/minetest
data=/mnt/corvino-tf1/corvino-data/minetest
log=/roms/ports/Corvino/logs/minetest-mount.log
exec >>"$log" 2>&1
date
echo "ACTION: ${1:-}"
trap 'echo "ERROR: line=$LINENO command=$BASH_COMMAND status=$?"' ERR
[ "$(findmnt -rn -o SOURCE --mountpoint /roms)" = /dev/mmcblk2p1 ]
[ "$(findmnt -rn -o SOURCE --mountpoint /mnt/corvino-tf1)" = /dev/mmcblk1p3 ]
findmnt -rn -o OPTIONS --mountpoint /mnt/corvino-tf1 | grep -Eq '(^|,)ro(,|$)'
assets=(bin builtin games libs.aarch64 fonts po license)
owned() {
 # Verify the actual bind mount via the kernel device/inode identity.
 # findmnt ROOT is not a portable column; FSROOT also varies by version.
 local src_id dst_id
 mountpoint -q "$base/$1" || return 1
 src_id="$(stat -Lc '%d:%i' -- "$data/$1")" || return 1
 dst_id="$(stat -Lc '%d:%i' -- "$base/$1")" || return 1
 [ -n "$src_id" ] && [ "$src_id" = "$dst_id" ]
}
readonly_mount() {
 findmnt -rn -o OPTIONS --mountpoint "$base/$1" | grep -Eq '(^|,)ro(,|$)'
}
case "${1:-}" in
 mount)
  made=()
  rollback() {
   for ((i=${#made[@]}-1;i>=0;i--)); do
    d="${made[i]}"
    if owned "$d"; then umount "$base/$d" || echo "ROLLBACK FAILED $d"; fi
   done
  }
  trap rollback EXIT
  for d in "${assets[@]}"; do
   echo "CHECK $d"
   [ -d "$data/$d" ] && [ -d "$base/$d" ]
   if mountpoint -q "$base/$d"; then
    owned "$d" || { echo "FOREIGN MOUNT $d"; exit 1; }
    readonly_mount "$d" || { echo "UNSAFE EXISTING MOUNT $d"; exit 1; }
    continue
   fi
   [ -z "$(ls -A "$base/$d")" ] || { echo "NONEMPTY TARGET $d"; exit 1; }
   mount --bind "$data/$d" "$base/$d"
   made+=("$d")
   owned "$d" || { echo "IDENTITY CHECK FAILED $d"; exit 1; }
   if ! readonly_mount "$d"; then mount -o remount,bind,ro "$base/$d"; fi
   readonly_mount "$d" || { echo "READONLY CHECK FAILED $d"; exit 1; }
   echo "MOUNT VERIFIED $d"
  done
  trap - EXIT
  ;;
 unmount)
  for d in "${assets[@]}"; do
   if mountpoint -q "$base/$d"; then
    owned "$d" || { echo "FOREIGN MOUNT $d"; exit 1; }
    umount "$base/$d"
    echo "UNMOUNTED $d"
   fi
  done
  ;;
 *) exit 2 ;;
esac
echo "ACTION OK"
'''
WRAPPER=r'''#!/bin/bash
# CORVINO_MINETEST_ASSETS_V1
set -u
helper=/usr/local/sbin/corvino-minetest-assets
sudo -n "$helper" mount || { echo "Minetest TF1 assets unavailable"; sleep 4; exit 1; }
cleanup() { sudo -n "$helper" unmount || :; }
trap cleanup EXIT
trap 'exit 143' TERM INT
/bin/bash /roms/ports/Corvino/Minetest.original.sh "$@"
exit $?
'''
def scan_assets(base):
    result={}
    for name in ASSETS:
        d=base/name
        if not d.is_dir() or d.is_symlink():
            raise ValueError("Dados faltando: "+name)
        for root,dirs,files in os.walk(d,followlinks=False):
            for n in dirs+files:
                p=Path(root)/n
                if p.is_symlink():raise ValueError("Link nao suportado: "+n)
            for n in files:
                p=Path(root)/n
                if not normal_file(p):raise ValueError("Arquivo invalido")
                result[p.relative_to(base)]=(p.stat().st_size,digest(p))
    if Path("bin/luanti") not in result or not result:
        raise ValueError("Luanti ausente")
    return result
def verify_tree(base,manifest):
    for rel,(sz,h) in manifest.items():
        p=base/rel
        if not normal_file(p) or p.stat().st_size!=sz or digest(p)!=h:
            raise IOError("SHA-256 divergente: "+str(rel))
def transfer_assets(srcroot,dstroot,writer,validator,sync,progress=lambda x:None,audit=lambda x:None,free_bytes=None,reserve=128*MIB):
    srcroot,dstroot=Path(srcroot),Path(dstroot)
    base=srcroot/"ports"/"minetest"
    dest=dstroot/"corvino-data"/"minetest"
    validator()
    for p in (base,base.parent,dest.parent,dest):
        if p.is_symlink():raise ValueError("Link nao suportado")
    progress("Gerando manifesto SHA-256 dos dados")
    manifest=scan_assets(base)
    audit("ASSETS_FILES=%d ASSETS_BYTES=%d"%(len(manifest),sum(x[0] for x in manifest.values())))
    required=sum(((sz+65535)//65536)*65536 for sz,h in manifest.values())
    free=shutil.disk_usage(dstroot).free if free_bytes is None else free_bytes
    if dest.exists():
        progress("Copia existente no TF1: verificando para reaproveitar")
        verify_tree(dest,manifest)
        audit("TF1 data already verified; reused")
    else:
        if free<required+reserve:raise ValueError("Espaco insuficiente no TF1")
        with writer():
            validator()
            dest.parent.mkdir(exist_ok=True)
            stage=Path(tempfile.mkdtemp(prefix=".minetest-",dir=dest.parent))
            try:
                for name in ASSETS:
                    (stage/name).mkdir()
                for idx,(rel,(sz,h)) in enumerate(manifest.items(),1):
                    p=stage/rel
                    p.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(base/rel,p)
                    if idx%100==0:progress("Copiados %d/%d arquivos"%(idx,len(manifest)))
                progress("Copia concluida: verificando dados temporarios")
                verify_tree(stage,manifest)
                progress("Sincronizando arquivos no TF1")
                sync()
                if dest.exists():raise ValueError("Destino apareceu")
                stage.rename(dest)
                sync()
            except BaseException:
                # Keep incomplete staging on TF1 for recovery; never delete source.
                audit("Incomplete staging retained: "+str(stage))
                raise
        validator()
    progress("Relendo assets TF1 em somente leitura")
    verify_tree(dest,manifest)
    # Recheck unchanged source before the separate commit.
    verify_tree(base,manifest)
    for rel,(sz,h) in manifest.items():
        audit("VERIFIED %s %d %s"%(h,sz,rel))
    return manifest

def commit_relocation(srcroot,manifest,install_runtime,sync,progress=lambda x:None,audit=lambda x:None):
    """Transactional local rename, runtime setup/test, then free verified originals."""
    srcroot=Path(srcroot)
    base=srcroot/"ports"/"minetest"
    launcher=srcroot/"ports"/"Minetest.sh"
    tools=srcroot/"ports"/"Corvino"
    backup=tools/"Minetest.original.sh"
    staging=tools/"minetest-relocation-backup"
    if not normal_file(launcher) or backup.exists() or staging.exists():
        raise ValueError("Lancador ou backup inesperado; nada alterado")
    if b"CORVINO: native input init" not in launcher.read_bytes():
        raise ValueError("Lancador nativo nao reconhecido")
    shutil.copyfile(launcher,backup)
    if digest(launcher)!=digest(backup):raise IOError("Backup do lancador")
    staging.mkdir()
    moved=[]
    try:
        for name in ASSETS:
            (base/name).rename(staging/name)
            moved.append(name)
            (base/name).mkdir()
        progress("Validando montagem dos dados do Minetest")
        install_runtime(launcher,backup,manifest)
        sync()
    except BaseException:
        # Runtime hook must unmount its own mounts before raising.
        if any(os.path.ismount(str(base/name)) for name in moved):
            audit("Recovery required: bind mount still active; originals preserved")
            raise
        shutil.copyfile(backup,launcher)
        for name in reversed(moved):
            (base/name).rmdir()
            (staging/name).rename(base/name)
        staging.rmdir()
        backup.unlink()
        sync()
        raise
    progress("Assets confirmados: liberando origem")
    for name in ASSETS:
        p=staging/name
        if not p.is_dir() or p.is_symlink():raise ValueError("Origem de remocao inesperada")
        shutil.rmtree(p)
        audit("SOURCE_REMOVED "+name)
    staging.rmdir()
    sync()
    audit("MINETEST_RELOCATED; worlds/config/cache retained on TF2")

def install_real(launcher,backup,manifest):
    helper=Path("/usr/local/sbin/corvino-minetest-assets")
    if helper.exists() and helper.read_text()!=HELPER:raise ValueError("Helper existente divergente")
    # Install only our new helper. Never alter stock launchers.
    if not helper.exists():
        tmp=helper.with_name(helper.name+".new")
        with tmp.open("x") as f:f.write(HELPER)
        subprocess.run(["bash","-n",str(tmp)],check=True)
        tmp.chmod(0o755)
        tmp.rename(helper)
    tmp=launcher.with_name("Minetest.sh.corvino-new")
    with tmp.open("x") as f:f.write(WRAPPER)
    subprocess.run(["bash","-n",str(tmp)],check=True)
    try:
        try:
            subprocess.run([str(helper),"mount"],check=True)
            verify_tree(launcher.parent/"minetest",manifest)
        finally:
            subprocess.run([str(helper),"unmount"],check=True)
        os.replace(tmp,launcher)
    finally:
        if tmp.exists():
            tmp.unlink()
