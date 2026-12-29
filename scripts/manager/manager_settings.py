# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Read-only on startup; language preference saved only by an explicit choice."""
import errno,json,os,stat,sys,tempfile
from pathlib import Path
import manager_backend as mb

LANGUAGES=('pt','en','es','it','ru','fr','vi')
THEMES=('purple','cyber','red','contrast')
DEFAULT={'language':'pt','theme':'purple'}
def _path(backend):
    folder=mb.plain_dir(backend.logdir)
    root=backend.roots['TF2']
    if root not in folder.parents or folder.stat().st_dev!=root.stat().st_dev:
        raise mb.Unsafe('Configurações fora do TF2')
    return folder/'manager-settings.json'
def _read(p):
    try:fd=os.open(str(p),os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    except FileNotFoundError:return dict(DEFAULT)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>4096 or p.is_symlink():
            raise mb.Unsafe('Arquivo de configuração inválido')
        data=json.loads(os.read(fd,4097).decode('utf-8'))
        lang=data.get('language')
        if lang not in LANGUAGES:raise mb.Unsafe('Idioma inválido')
        theme=data.get('theme','purple')
        if theme not in THEMES:raise mb.Unsafe('Tema inválido')
        return {'language':lang,'theme':theme}
    finally:os.close(fd)
def load_profile(backend):
    try:return _read(_path(backend))
    except Exception as e:
        print('CORVINO_SETTINGS_READ '+str(e).replace('\n',' '),file=sys.stderr,flush=True)
        return dict(DEFAULT)
def load(backend):return load_profile(backend)['language']
def save_profile(backend,changes,task):
    if set(changes)-set(DEFAULT):raise mb.Unsafe('Configuração inválida')
    task.status('Salvando configurações...');backend._validate();p=_path(backend)
    profile=_read(p);profile.update(changes)
    if profile['language'] not in LANGUAGES or profile['theme'] not in THEMES:raise mb.Unsafe('Configuração inválida')
    # Never follow or replace an unexpected link/foreign artifact.
    if p.exists() or p.is_symlink():_read(p)
    task.seal()
    fd,name=tempfile.mkstemp(prefix='.corvino-settings-',dir=str(p.parent))
    tmp=Path(name)
    try:
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f:
            json.dump(profile,f,ensure_ascii=True);f.write('\n');f.flush();os.fsync(f.fileno())
        backend._validate()
        if p.exists() or p.is_symlink():_read(p)
        os.replace(str(tmp),str(p))
        if os.name=='posix':
            try:
                dfd=os.open(str(p.parent),os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
                try:os.fsync(dfd)
                finally:os.close(dfd)
            except OSError as e:
                if e.errno not in (errno.EINVAL,errno.ENOTSUP,errno.EBADF):raise
        if _read(p)!=profile:raise IOError('Falha ao conferir configurações salvas')
        return profile
    finally:
        if tmp.exists():tmp.unlink()

def save(backend,language,task):return save_profile(backend,{'language':language},task)['language']
