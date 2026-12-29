# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""On-demand, read-only filename index. No card access on import or keystroke."""
from dataclasses import dataclass
from pathlib import PurePosixPath
import os, re, stat, unicodedata
import manager_backend as mb
import manager_archive as ar
import corvino_transfer as ct

MAX_VISITED=120000
MAX_HITS=50000
MAX_PATH_BYTES=16*1024*1024
SAVE_RE=re.compile(r'\.(srm|sav|state(?:[0-9]+|\.auto)?|rtc|mcr|mem|dsv|eep|fla|mpk)$',re.I)
ROM_EXT={k:frozenset(v[1].lower().split()) for k,v in ct.SYSTEMS.items()}
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).casefold().replace('đ','d')

@dataclass(frozen=True)
class Hit:
    card:str
    relative:str
    name:str
    platform:str
    size:int
    categories:tuple
    format:str=''
    supported:bool=False
    reason:str=''
    match:str=''
    def archive_entry(self):
        if 'archive' not in self.categories:raise mb.Unsafe('Não é arquivo compactado')
        return ar.BrowseEntry(self.name,self.relative,'archive',self.format,self.size,self.supported,self.reason)

@dataclass(frozen=True)
class Index:
    cards:tuple
    hits:tuple
    visited:int
    skipped:int
    limited:bool
    @property
    def platforms(self):return tuple(sorted({h.platform for h in self.hits},key=norm))
    def filter(self,query='',category='all',platform='all'):
        # No filesystem operations: even across thousands of entries.
        words=norm(query).split()
        return tuple(h for h in self.hits if (category=='all' or category in h.categories)
                     and (platform=='all' or h.platform==platform)
                     and all(w in h.match for w in words))

def index_cards(backend,cards,task):
    cards=tuple(cards)
    if not cards or len(cards)!=len(set(cards)) or any(c not in ('TF1','TF2') for c in cards):
        raise mb.Unsafe('Cartão inválido')
    backend._validate()
    mounts=set()
    if not isinstance(backend.guard,mb.FixtureGuard):
        mounts=set(ar.mount_targets())
    hits=[];visited=skipped=memory=0;limited=False
    for card in cards:
        root=mb.plain_dir(backend.roots[card]);device=root.stat().st_dev
        stack=[('',root)]
        while stack:
            task.checkpoint()
            rel,p=stack.pop()
            if rel:
                try:
                    st=p.lstat()
                    if not stat.S_ISDIR(st.st_mode) or st.st_dev!=device or str(p) in mounts or os.path.ismount(p):
                        skipped+=1;continue
                    mb.plain_dir(p)
                except (OSError,mb.Unsafe):
                    skipped+=1;continue
            try:
                with os.scandir(p) as it:
                    entries=[]
                    for e in it:
                        task.checkpoint()
                        visited+=1
                        if visited%32==0:task.status('Procurando arquivos...',str(visited)+' | '+card+':/'+rel)
                        if visited>MAX_VISITED:
                            limited=True;break
                        if len(entries)>=ar.MAX_BROWSE:
                            # Skip an oversized folder rather than misidentify split archives.
                            skipped+=1;entries=[];limited=True;break
                        entries.append(e)
            except OSError:
                skipped+=1;continue
            if visited>MAX_VISITED:break
            names=[e.name for e in entries];counts={}
            for name in names:counts[ar.folded(name)]=counts.get(ar.folded(name),0)+1
            siblings={n.lower() for n in names}
            for e in entries:
                task.checkpoint()
                if e.name.startswith('.') or counts[ar.folded(e.name)]!=1:continue
                child='/'.join(x for x in (rel,e.name) if x);q=p/e.name
                try:
                    parts=ar.relative_parts(child);st=e.stat(follow_symlinks=False)
                except (OSError,ValueError,UnicodeError,mb.Unsafe):
                    skipped+=1;continue
                if st.st_dev!=device or stat.S_ISLNK(st.st_mode) or str(q) in mounts:continue
                if stat.S_ISDIR(st.st_mode):
                    if len(parts)<24 and not os.path.ismount(q):stack.append((child,q))
                    continue
                if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:continue
                fmt=ar.archive_format(e.name,siblings)
                platform=parts[0].lower() if len(parts)>1 else 'other'
                if platform not in ROM_EXT and platform not in ('ports','other'):platform='folder:'+parts[0]
                cats=[]
                if fmt:cats.append('archive')
                if SAVE_RE.search(e.name):cats.append('save')
                if platform in ROM_EXT and PurePosixPath(e.name).suffix.lower() in ROM_EXT[platform]:cats.append('game')
                if platform=='ports' and len(parts)==2 and e.name.lower().endswith('.sh') and not e.name.casefold().startswith(('corvino','install','update','uninstall','setup','portmaster','tools')):
                    cats.append('port')
                if not cats:cats.append('file')
                memory+=len(child.encode('utf8'))
                if len(hits)>=MAX_HITS or memory>MAX_PATH_BYTES:
                    limited=True;break
                hits.append(Hit(card,child,e.name,platform,st.st_size,tuple(cats),*(fmt or ('',False,'')),norm(child)))
            if len(hits)>=MAX_HITS or memory>MAX_PATH_BYTES:break
        if visited>MAX_VISITED or len(hits)>=MAX_HITS or memory>MAX_PATH_BYTES:break
    backend._validate();task.checkpoint()
    hits.sort(key=lambda h:(norm(h.name),h.card,h.relative))
    task.status('Procurando arquivos...',str(visited))
    return Index(cards,tuple(hits),visited,skipped,limited)
