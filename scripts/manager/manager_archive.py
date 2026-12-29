# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""Generic, local archive browsing and extraction. Never executes archive entries."""
import os, re, stat, struct, hashlib, hmac, secrets, uuid, shutil, tarfile, zipfile, gzip
import subprocess, contextlib, unicodedata, json
from pathlib import Path
from dataclasses import dataclass
import manager_backend as mb
import corvino_transfer as ct

B=1024*1024
RESERVE=256*B
FAT_MAX=(1<<32)-1
MAX_MEMBERS=4096
MAX_LOGICAL=64*1024**3
MAX_METADATA=8*B
MAX_BROWSE=10000
MARKER='.corvino-incomplete'
JOURNAL='.corvino-transaction.json'
STAGE_PREFIX='.corvino-archive-stage-'
PENDING_MESSAGE='Extração anterior pendente. Consulte os logs; não apague o estágio.'
@dataclass(frozen=True)
class BrowseEntry:
    name:str;relative:str;kind:str;format:str;size:int;supported:bool;reason:str
@dataclass(frozen=True)
class ArchiveMember:
    name:str;size:int;kind:str
@dataclass(frozen=True)
class ArchivePlan:
    id:str;token:str;src_card:str;relative:str;dst_card:str;dst_relative:str;output_name:str
    members:tuple;logical_bytes:int;required_bytes:int;free:int
    archive_size:int;archive_sha256:str;snapshot:tuple;format:str;fstype:str
    mode:str='folder'

def check(ok,msg):
    if not ok:raise mb.Unsafe(msg)
def folded(s):return unicodedata.normalize('NFC',s).casefold()
def mount_targets():
    raw=subprocess.check_output(['findmnt','-rn','-o','TARGET'],text=True,timeout=15).splitlines()
    return tuple(re.sub(r'\\x([0-9a-fA-F]{2})',lambda m:chr(int(m[1],16)),re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),s)) for s in raw)
def component(s):
    check(isinstance(s,str) and bool(s) and s not in ('.','..') and not s.endswith(('.', ' ')) and
          len(s.encode('utf8'))<=255 and not any(c in s for c in '<>:"/\\|?*') and
          not any(unicodedata.category(c).startswith('C') for c in s) and
          not re.fullmatch(r'(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',s),
          'Caminho do arquivo não permitido')
    check(folded(s) not in (folded(MARKER),folded(JOURNAL)) and not folded(s).startswith(STAGE_PREFIX),'Nome reservado para controle de extração')
    return s
def relative_parts(relative):
    check(isinstance(relative,str),'Caminho inválido')
    if relative=='':return ()
    check(len(relative.encode('utf8'))<=4096,'Caminho longo demais')
    p=tuple(component(x) for x in relative.split('/'))
    check(len(p)<=24 and all(not x.startswith('.') for x in p),'Pasta interna ou caminho profundo não permitido')
    check(not (len(p)>=2 and folded(p[0])=='ports' and folded(p[1])=='corvino'),'Pasta interna do Manager não permitida')
    return p
def member_parts(name):
    check(isinstance(name,str) and not name.startswith(('/', '\\')),'Caminho absoluto no pacote')
    while name.startswith('./'):name=name[2:]
    if name in ('','.'):return ()
    if name.endswith('/'):name=name[:-1]
    check(len(name.encode('utf8'))<=4096,'Caminho do pacote longo demais')
    p=tuple(component(x) for x in name.split('/'))
    check(len(p)<=24,'Caminho do pacote profundo demais')
    return p
def archive_format(name,siblings=()):
    low=name.lower();names=siblings if isinstance(siblings,(set,frozenset)) else {n.lower() for n in siblings}
    if re.search(r'\.part\d+\.rar$',low) or re.search(r'\.[rz]\d{2}$',low) or re.search(r'\.\d{3,}$',low):
        return ('multipart',False,'multipart')
    if low.endswith('.zip') and (low[:-4]+'.z01' in names or low+'.001' in names):return ('ZIP',False,'multipart')
    if low.endswith('.rar') and (low[:-4]+'.r00' in names or low+'.001' in names):return ('RAR',False,'multipart')
    for suffix,fmt in (('.tar.gz','TAR.GZ'),('.tgz','TAR.GZ'),('.tar','TAR'),('.zip','ZIP')):
        if low.endswith(suffix):return (fmt,True,'supported')
    for suffix,fmt in (('.rar','RAR'),('.7z','7Z')):
        if low.endswith(suffix):return (fmt,False,'unsupported_parser')
    return None
def output_name(name,fmt):
    suffixes={'ZIP':('.zip',),'TAR':('.tar',),'TAR.GZ':('.tar.gz','.tgz')}
    suffix=next(s for s in suffixes[fmt] if name.lower().endswith(s))
    stem=name[:-len(suffix)]
    check(bool(stem) and not stem.startswith('.'),'Nome de saída inválido')
    return component(stem+'-extracted')

def snapshot(st):
    return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)
def regular(st):
    check(stat.S_ISREG(st.st_mode) and st.st_nlink==1,'Arquivo irregular ou link')
    return st
def digest(f,task,phase,label,size):
    f.seek(0);h=hashlib.sha256();done=0
    for block in iter(lambda:f.read(B),b''):
        task.checkpoint();h.update(block);done+=len(block);task.status(phase,label,done,size,'bytes')
    check(done==size,'Tamanho do arquivo mudou')
    f.seek(0);return h.hexdigest()

class BoundedRead:
    """Bound a tar parser's single metadata allocation and decompressed seek."""
    def __init__(self,f,task,slow=False):self.f=f;self.task=task;self.slow=slow
    def read(self,n=-1):
        check(0<=n<=MAX_METADATA,'Metadados do TAR grandes demais')
        self.task.checkpoint();return self.f.read(n)
    def tell(self):return self.f.tell()
    def seek(self,offset,whence=0):
        if whence==0:target=offset
        elif whence==1:target=self.tell()+offset
        else:raise mb.Unsafe('Busca não suportada no TAR')
        check(0<=target<=MAX_LOGICAL+MAX_MEMBERS*MAX_METADATA,'TAR excede limite de leitura')
        self.task.checkpoint()
        if not self.slow:return self.f.seek(offset,whence)
        # gzip seeks inflate intermediate bytes. Break large forward/backward
        # seeks into bounded work and keep cancellation responsive pre-write.
        if target<self.tell():self.f.seek(0)
        while self.tell()<target:
            self.task.checkpoint()
            before=self.tell()
            self.f.seek(min(target,before+4*B))
            check(self.tell()>before,'TAR comprimido truncado')
        return self.tell()
    def close(self):pass
    def seekable(self):return True
    def readable(self):return True

def zip_bound(f,size):
    # Reject oversized central directories before ZipFile reads them into memory.
    # EOCD is at most 65535 comment bytes after the 22-byte record.
    f.seek(max(0,size-65557));tail=f.read(65557)
    i=tail.rfind(b'PK\x05\x06')
    check(i>=0 and len(tail)-i>=22,'ZIP inválido ou dividido')
    end=size-len(tail)+i
    fields=struct.unpack('<4s4H2LH',tail[i:i+22])
    _,disk,cd_disk,count_disk,count,cd_size,cd_offset,comment=fields
    check(end+22+comment==size,'ZIP com final ou comentário inválido')
    check(disk==0 and cd_disk==0,'ZIP dividido não suportado')
    if count==0xffff or cd_size==0xffffffff or cd_offset==0xffffffff:
        check(end>=20,'ZIP64 inválido')
        f.seek(end-20);locator=f.read(20)
        check(len(locator)==20 and locator[:4]==b'PK\x06\x07','ZIP64 inválido')
        _,d,rec,total_disks=struct.unpack('<4sLQL',locator)
        check(d==0 and total_disks==1 and rec+56<=end-20,'ZIP64 dividido ou inválido')
        f.seek(rec);raw=f.read(56)
        check(len(raw)==56 and raw[:4]==b'PK\x06\x06','ZIP64 inválido')
        _,length,_,_,d,cd_disk,count_disk,count,cd_size,cd_offset=struct.unpack('<4sQ2H2L4Q',raw)
        check(length>=44 and d==cd_disk==0,'ZIP64 dividido ou inválido')
    check(count==count_disk and count<=MAX_MEMBERS and cd_size<=MAX_METADATA and cd_offset+cd_size<=end,'ZIP excede limite de metadados ou é dividido')
    f.seek(0)

@contextlib.contextmanager
def archive(f,fmt,size,task):
    f.seek(0)
    if fmt=='ZIP':
        zip_bound(f,size)
        with zipfile.ZipFile(f,'r') as z:
            yield z
    elif fmt in ('TAR','TAR.GZ'):
        if fmt=='TAR.GZ':
            with gzip.GzipFile(fileobj=f,mode='rb') as gf:
                with tarfile.open(fileobj=BoundedRead(gf,task,True),mode='r:') as t:yield t
        else:
            with tarfile.open(fileobj=BoundedRead(f,task),mode='r:') as t:yield t
    else:raise mb.Unsafe('Descompactador indisponível')

def catalog(a,fmt,task):
    result=[];items=[];known={};explicit=set();total=0
    iterator=a.infolist() if fmt=='ZIP' else iter(a)
    for idx,item in enumerate(iterator):
        task.checkpoint()
        check(idx<MAX_MEMBERS,'Pacote contém arquivos demais')
        if fmt=='ZIP':
            name=item.filename
            check(item.orig_filename==name,'Nome inválido no ZIP')
            typ=stat.S_IFMT(item.external_attr>>16)
            isdir=item.is_dir()
            check(typ in (0,stat.S_IFDIR if isdir else stat.S_IFREG),'Links e arquivos especiais não permitidos')
            check(not item.flag_bits&1,'Arquivo criptografado não suportado')
            check(item.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'Método de compressão ZIP indisponível')
            n=item.file_size
        else:
            name=item.name;isdir=item.isdir()
            check((item.isfile() and not item.issparse()) or isdir,'Links, arquivos esparsos e especiais não permitidos')
            n=item.size
        check(n>=0 and (not isdir or n==0),'Tamanho inválido no pacote')
        p=member_parts(name)
        if not p:
            check(isdir,'Nome vazio no pacote');continue
        k=tuple(folded(x) for x in p)
        check(k not in explicit,'Nomes repetidos no pacote')
        explicit.add(k)
        for j in range(1,len(p)):
            kk=k[:j];actual=p[:j]
            prev=known.get(kk)
            check(prev is None or prev==(actual,'directory'),'Conflito de nome ou de pasta no pacote')
            known[kk]=(actual,'directory')
        kind='directory' if isdir else 'file'
        prev=known.get(k)
        check(prev is None or prev==(p,'directory') and isdir,'Conflito de nome ou de pasta no pacote')
        known[k]=(p,kind)
        total+=n
        check(total<=MAX_LOGICAL and len(known)<=MAX_MEMBERS,'Pacote excede limite de extração')
        result.append(ArchiveMember('/'.join(p),n,kind));items.append(item)
        task.status('Lendo arquivos do pacote...',name,idx+1,None,'arquivos')
    check(any(m.kind=='file' for m in result),'Pacote sem arquivos')
    return tuple(result),tuple(items),total

class ArchiveBackend:
    def __init__(self,backend):self.b=backend;self.pending={}
    def _dir(self,card,relative):
        self.b._validate()
        check(card in ('TF1','TF2'),'Cartão inválido')
        root=mb.plain_dir(self.b.roots[card]);path=root
        for part in relative_parts(relative):
            child=path/part
            st=child.lstat()
            check(stat.S_ISDIR(st.st_mode) and not child.is_symlink() and st.st_dev==root.stat().st_dev and not os.path.ismount(child),'Pasta fora do cartão ou link')
            path=child
        mb.plain_dir(path)
        if not isinstance(self.b.guard,mb.FixtureGuard):
            mounts=mount_targets()
            check(not any(t!=str(root) and (str(path)==t or str(path).startswith(t+'/')) and t.startswith(str(root)+'/') for t in mounts),'Pasta em montagem separada')
        return path
    def _no_nested(self,folder,child):
        if not isinstance(self.b.guard,mb.FixtureGuard):
            mounts=mount_targets()
            check(not any(t==str(child) or t.startswith(str(child)+'/') for t in mounts),'Arquivo ou destino em montagem separada')
        check(not os.path.ismount(child),'Arquivo ou destino em montagem separada')
    def browse(self,card,relative,task):
        folder=self._dir(card,relative);result=[]
        with os.scandir(folder) as it:
            names=[]
            for i,x in enumerate(it):
                task.checkpoint();check(i<MAX_BROWSE,'Pasta possui entradas demais')
                names.append(x.name)
        counts={}
        siblings={n.lower() for n in names}
        for n in names:counts[folded(n)]=counts.get(folded(n),0)+1
        for n in names:
            task.checkpoint()
            if n.startswith('.') or counts[folded(n)]!=1:continue
            rel='/'.join(x for x in (relative,n) if x)
            try:relative_parts(rel);st=(folder/n).lstat()
            except (OSError,ValueError,mb.Unsafe,UnicodeError):continue
            if (folder/n).is_symlink() or st.st_dev!=folder.stat().st_dev:continue
            if stat.S_ISDIR(st.st_mode):
                if not os.path.ismount(folder/n):result.append(BrowseEntry(n,rel,'directory','',0,True,'folder'))
            elif stat.S_ISREG(st.st_mode) and st.st_nlink==1:
                info=archive_format(n,siblings)
                if info:result.append(BrowseEntry(n,rel,'archive',info[0],st.st_size,info[1],info[2]))
        self.b._validate();return tuple(sorted(result,key=lambda e:(e.kind!='directory',folded(e.name),e.name)))
    def _source(self,card,relative):
        parts=relative_parts(relative);check(bool(parts),'Arquivo não escolhido')
        folder=self._dir(card,'/'.join(parts[:-1]));path=folder/parts[-1]
        names=[]
        with os.scandir(folder) as entries:
            for i,e in enumerate(entries):
                check(i<MAX_BROWSE,'Pasta possui entradas demais');names.append(e.name)
        check(sum(folded(n)==folded(path.name) for n in names)==1,'Nome de arquivo ambíguo')
        info=archive_format(path.name,names);check(info is not None and info[1],'Descompactador indisponível ou pacote dividido')
        self._no_nested(folder,path)
        st=regular(path.lstat())
        check(st.st_dev==folder.stat().st_dev,'Arquivo fora do cartão')
        return folder,path,info[0],snapshot(st)
    @contextlib.contextmanager
    def _open(self,path,expected):
        fd=os.open(str(path),os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_BINARY',0))
        with os.fdopen(fd,'rb') as f:
            check(snapshot(regular(os.fstat(f.fileno())))==expected,'Arquivo mudou após seleção')
            yield f
            check(snapshot(regular(os.fstat(f.fileno())))==expected and snapshot(regular(path.lstat()))==expected,'Arquivo mudou durante leitura')
    def _filesystem(self,card):
        if isinstance(self.b.guard,mb.FixtureGuard):return 'fixture'
        fstype=ct.mount_field(self.b.roots[card],'FSTYPE').lower()
        if fstype.startswith('fuse.') and fstype.endswith('exfat'):return 'exfat'
        if fstype in ('fuseblk','fuse','unknown',''):
            # Only probe the fixed, already validated block device; no mount or write.
            device=ct.mount_field(self.b.roots[card],'SOURCE')
            expected='/dev/mmcblk1p3' if card=='TF1' else '/dev/mmcblk2p1'
            check(device==expected,'Cartão não identificado')
            try:
                detected=subprocess.check_output(['blkid','-p','-s','TYPE','-o','value',device],text=True,timeout=10,stderr=subprocess.DEVNULL).strip().lower()
                if detected in ('exfat','vfat','fat','fat32','msdos','ntfs','ext4','ext3','ext2'):return detected
            except (OSError,subprocess.SubprocessError):pass
        return fstype
    def _pending_guard(self,card,folder,ignore_stage=None):
        # Any pending extraction in this destination or an ancestor safely
        # blocks a retry. We do not auto-delete output: inode identity cannot
        # reliably survive FAT remounts after a power failure.
        root=self.b.roots[card]
        for parent in (folder,*folder.parents):
            try:parent.relative_to(root)
            except ValueError:break
            with os.scandir(parent) as entries:
                for i,e in enumerate(entries):
                    check(i<MAX_BROWSE,'Pasta possui entradas demais')
                    n=folded(e.name)
                    if n==folded(MARKER) or n.startswith(STAGE_PREFIX):
                        if ignore_stage is not None and parent/e.name==ignore_stage:continue
                        raise mb.Unsafe(PENDING_MESSAGE)
            if parent==root:break
    def _dest(self,card,relative,name):
        folder=self._dir(card,relative);final=folder/name
        self._pending_guard(card,folder)
        with os.scandir(folder) as entries:
            for i,e in enumerate(entries):
                check(i<MAX_BROWSE,'Pasta possui entradas demais')
                check(folded(e.name)!=folded(name),'Pasta de destino já existe; nada será substituído')
        self._no_nested(folder,final)
        return folder,final
    def _space(self,folder,members,card,mode='folder'):
        fstype=self._filesystem(card)
        # FAT32, ambiguous or unknown filesystem: use the conservative 4GiB bound.
        large_ok=fstype in ('exfat','ext4','ext3','ext2','ntfs','ntfs3','btrfs','xfs','fixture')
        # FUSE's generic fuseblk type doesn't identify the filesystem reliably.
        if not large_ok:check(all(m.size<=FAT_MAX for m in members),'Arquivo excede limite FAT32 de 4 GiB')
        try:
            v=os.statvfs(folder);cluster=max(4096,v.f_frsize)
        except (AttributeError,OSError):cluster=65536
        dirs=set()
        for m in members:
            parts=m.name.split('/')
            for i in range(1,len(parts)):dirs.add(tuple(parts[:i]))
            if m.kind=='directory':dirs.add(tuple(parts))
        required=sum(((m.size+cluster-1)//cluster)*cluster for m in members if m.kind=='file')
        required+=cluster*(len(dirs)+2)
        # Direct extraction stages, then publishes using exclusive creation.
        # Both copies can coexist until verification; never assume sparse space.
        if mode=='direct':required*=2
        required+=RESERVE
        free=shutil.disk_usage(folder).free;check(free>=required,'Espaço insuficiente para extração')
        return required,free,fstype
    def _target(self,card,relative,name,members,mode,ignore_stage=None):
        check(mode in ('folder','direct'),'Modo de extração inválido')
        if mode=='folder':return self._dest(card,relative,name)
        folder=self._dir(card,relative)
        self._pending_guard(card,folder,ignore_stage)
        # Conservative direct extraction: do not merge with any existing top
        # level entry, even a directory or a case-insensitive name elsewhere.
        top=set()
        for m in members:
            rel='/'.join(x for x in (relative,m.name) if x)
            relative_parts(rel)
            top.add(m.name.split('/')[0])
        topfold={folded(n) for n in top}
        with os.scandir(folder) as entries:
            for i,e in enumerate(entries):
                check(i<MAX_BROWSE,'Pasta possui entradas demais')
                check(folded(e.name) not in topfold,'Arquivo ou pasta de destino já existe; nada será substituído')
        for n in top:self._no_nested(folder,folder/n)
        return folder,folder
    def preview(self,src_card,relative,dst_card,dst_relative,task,mode='folder'):
        check(mode in ('folder','direct'),'Modo de extração inválido')
        _,path,fmt,snap=self._source(src_card,relative)
        name=output_name(path.name,fmt) if mode=='folder' else ''
        with self._open(path,snap) as f:
            h=digest(f,task,'Verificando pacote...',path.name,snap[2])
            with archive(f,fmt,snap[2],task) as a:members,_,logical=catalog(a,fmt,task)
        folder,_=self._target(dst_card,dst_relative,name,members,mode)
        required,free,fstype=self._space(folder,members,dst_card,mode)
        self.b._validate();task.checkpoint()
        p=ArchivePlan(uuid.uuid4().hex,secrets.token_hex(16),src_card,relative,dst_card,dst_relative,name,members,logical,required,free,snap[2],h,snap,fmt,fstype,mode)
        self.pending[p.id]=p;return p
    def cancel(self,p):self.pending.pop(p.id,None)
    def _extract_stage(self,p,f,snap,fmt,path,stage,task,audit):
        stage.mkdir()
        marker=stage/MARKER
        with marker.open('xb') as out:
            out.write(b'Extraction incomplete. Do not use.');out.flush();os.fsync(out.fileno())
        self.b.sync();audit('ARCHIVE_BEGIN '+str(stage))
        done=0;hashes={}
        with archive(f,fmt,snap[2],task) as a:
            actual,items,_=catalog(a,fmt,task)
            check(actual==p.members,'Conteúdo mudou após revisão')
            for m,item in zip(p.members,items):
                dest=stage.joinpath(*m.name.split('/'))
                parent=stage
                for part in m.name.split('/')[:-1]:
                    parent=parent/part;parent.mkdir(exist_ok=True)
                    mb.plain_dir(parent)
                    check(parent.stat().st_dev==stage.stat().st_dev and not os.path.ismount(parent),'Pasta de extração mudou')
                if m.kind=='directory':
                    dest.mkdir(exist_ok=True);mb.plain_dir(dest)
                    check(dest.stat().st_dev==stage.stat().st_dev and not os.path.ismount(dest),'Pasta de extração mudou')
                    continue
                check(not dest.exists() and not dest.is_symlink(),'Arquivo de destino já existe')
                h=hashlib.sha256();written=0
                inp=a.open(item,'r') if fmt=='ZIP' else a.extractfile(item)
                check(inp is not None,'Arquivo não pode ser lido')
                with inp,dest.open('xb') as out:
                    while True:
                        chunk=inp.read(min(B,m.size-written+1))
                        if not chunk:break
                        written+=len(chunk);check(written<=m.size,'Arquivo excedeu o tamanho declarado')
                        out.write(chunk);h.update(chunk);done+=len(chunk)
                        task.status('Extraindo arquivos...',m.name,done,p.logical_bytes,'bytes')
                    check(written==m.size,'Tamanho extraído incorreto')
                    out.flush();os.fsync(out.fileno())
                with dest.open('rb') as verify:
                    check(digest(verify,task,'Verificando arquivos...',m.name,m.size)==h.hexdigest(),'Arquivo extraído não confere')
                hashes[m.name]=h.hexdigest()
                audit('ARCHIVE_FILE '+m.name+' size='+str(m.size)+' sha256='+h.hexdigest())
        check(snapshot(regular(path.lstat()))==snap and snapshot(regular(os.fstat(f.fileno())))==snap and digest(f,task,'Verificando pacote...',path.name,snap[2])==p.archive_sha256,'Pacote mudou durante extração')
        check(done==p.logical_bytes,'Tamanho final não confere')
        self.b.sync()
        return hashes
    def _direct_dirs(self,members):
        dirs=set()
        for m in members:
            parts=tuple(m.name.split('/'))
            for i in range(1,len(parts)):dirs.add(parts[:i])
            if m.kind=='directory':dirs.add(parts)
        return sorted(dirs,key=lambda d:(len(d),d))
    def _safe_parent(self,folder,parts,created):
        path=mb.plain_dir(folder);base=path.stat().st_dev
        for part in parts:
            path=path/part;st=path.lstat()
            check(stat.S_ISDIR(st.st_mode) and st.st_dev==base and not os.path.ismount(path),'Pasta de destino mudou')
            check(created.get(path)==(st.st_dev,st.st_ino,'directory'),'Pasta de destino mudou')
        return path
    def _publish_direct(self,p,folder,stage,hashes,task,audit):
        created={}
        done=0
        try:
            # Re-evaluate all target names after staging, immediately before writing.
            self._target(p.dst_card,p.dst_relative,'',p.members,'direct',ignore_stage=stage)
            self._space(folder,p.members,p.dst_card,'folder')
            # Journal is stored in the same durable staging directory. Flush
            # full intended inventory before publishing any destination names.
            journal=stage/JOURNAL
            data={'version':1,'transaction':p.id,'state':'pending',
                  'source_card':p.src_card,'source':p.relative,'archive_sha256':p.archive_sha256,
                  'destination_card':p.dst_card,'destination':p.dst_relative,
                  'members':[{'path':m.name,'type':m.kind,'bytes':m.size,
                              'sha256':hashes.get(m.name)} for m in p.members]}
            with journal.open('x',encoding='utf-8') as jf:
                json.dump(data,jf,ensure_ascii=True);jf.write('\n');jf.flush();os.fsync(jf.fileno())
            self.b.sync()
            audit('ARCHIVE_DIRECT_JOURNAL_SYNCED '+str(journal))
            for parts in self._direct_dirs(p.members):
                parent=self._safe_parent(folder,parts[:-1],created);q=parent/parts[-1]
                self._exclusive_name(parent,q.name)
                q.mkdir()
                st=q.lstat();created[q]=(st.st_dev,st.st_ino,'directory')
                audit('ARCHIVE_PUBLISH_DIRECTORY '+str(q))
            for m in p.members:
                if m.kind!='file':continue
                parts=tuple(m.name.split('/'));parent=self._safe_parent(folder,parts[:-1],created);q=parent/parts[-1]
                self._exclusive_name(parent,q.name)
                sf=stage.joinpath(*parts);expected=snapshot(regular(sf.lstat()))
                with self._open(sf,expected) as inp:
                    fd=os.open(str(q),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o666)
                    with os.fdopen(fd,'wb') as out:
                        st=os.fstat(out.fileno());created[q]=(st.st_dev,st.st_ino,'file')
                        audit('ARCHIVE_PUBLISH_BEGIN '+str(q))
                        h=hashlib.sha256();count=0
                        for block in iter(lambda:inp.read(B),b''):
                            count+=len(block);check(count<=m.size,'Arquivo mudou após revisão')
                            out.write(block);h.update(block);done+=len(block)
                            task.status('Publicando arquivos...',m.name,done,p.logical_bytes,'bytes')
                        check(count==m.size and h.hexdigest()==hashes[m.name],'Arquivo de estágio mudou')
                        out.flush();os.fsync(out.fileno())
                st=regular(q.lstat())
                check(created[q]==(st.st_dev,st.st_ino,'file'),'Arquivo de destino mudou')
                with self._open(q,snapshot(st)) as out:
                    check(digest(out,task,'Verificando arquivos...',m.name,m.size)==hashes[m.name],'Arquivo extraído não confere')
                audit('ARCHIVE_PUBLISH_DONE '+str(q))
            self.b.sync();check(done==p.logical_bytes,'Tamanho final não confere')
            audit('ARCHIVE_DIRECT_COMMITTED')
            self.b.sync()
        except BaseException:
            # Only names created by this transaction, with matching inode and
            # type; never recursively delete or touch pre-existing files.
            for q,(dev,ino,kind) in reversed(tuple(created.items())):
                try:
                    self._safe_parent(folder,q.relative_to(folder).parts[:-1],created)
                    st=q.lstat()
                    check((st.st_dev,st.st_ino)==(dev,ino),'Arquivo de destino mudou')
                    if kind=='file':
                        check(stat.S_ISREG(st.st_mode) and st.st_nlink==1,'Arquivo de destino mudou')
                        q.unlink()
                    else:
                        check(stat.S_ISDIR(st.st_mode) and not os.path.ismount(q),'Pasta de destino mudou')
                        q.rmdir()
                    audit('ARCHIVE_ROLLBACK '+str(q))
                except (OSError,ValueError) as e:
                    audit('ARCHIVE_ROLLBACK_PENDING '+str(q)+' '+str(e))
            self.b.sync();raise
    def _exclusive_name(self,parent,name):
        with os.scandir(parent) as entries:
            for i,e in enumerate(entries):
                check(i<MAX_BROWSE,'Pasta possui entradas demais')
                check(folded(e.name)!=folded(name),'Arquivo ou pasta de destino já existe; nada será substituído')
    def _remove_stage(self,stage,p,hashes,task,audit):
        # Successful copy: remove only manifest-owned staging names, no recursion.
        # If unexpected children remain, preserve stage and marker for inspection.
        try:
            self._no_nested(stage.parent,stage);mb.plain_dir(stage)
            for m in p.members:
                if m.kind!='file':continue
                q=stage.joinpath(*m.name.split('/'));mb.plain_dir(q.parent)
                st=regular(q.lstat());check(st.st_dev==stage.stat().st_dev,'Estágio mudou')
                with self._open(q,snapshot(st)) as inp:
                    check(digest(inp,task,'Verificando arquivos...',m.name,m.size)==hashes[m.name],'Estágio mudou')
                q.unlink()
            for parts in reversed(self._direct_dirs(p.members)):
                q=stage.joinpath(*parts);mb.plain_dir(q);q.rmdir()
            check(set(q.name for q in stage.iterdir())=={MARKER,JOURNAL},'Estágio contém arquivos não previstos')
            (stage/JOURNAL).unlink();self.b.sync();(stage/MARKER).unlink();stage.rmdir();self.b.sync();return True
        except (OSError,ValueError) as e:
            audit('ARCHIVE_STAGE_CLEANUP_PENDING '+str(e));return False
    def execute(self,p,token,task):
        check(self.pending.pop(p.id,None)==p and isinstance(token,str) and hmac.compare_digest(p.token,token),'Confirmação inválida')
        _,path,fmt,snap=self._source(p.src_card,p.relative)
        check((fmt,snap)==(p.format,p.snapshot),'Arquivo mudou após revisão')
        folder,final=self._target(p.dst_card,p.dst_relative,p.output_name,p.members,p.mode)
        # Never hold an open directory/file on TF1 while guard.write unmounts it.
        with self._open(path,snap) as f:
            check(digest(f,task,'Verificando pacote...',path.name,snap[2])==p.archive_sha256,'Arquivo mudou após revisão')
            with archive(f,fmt,snap[2],task) as a:members,_,logical=catalog(a,fmt,task)
            check(members==p.members and logical==p.logical_bytes,'Conteúdo mudou após revisão')
        required,_,fstype=self._space(folder,members,p.dst_card,p.mode)
        check(required==p.required_bytes and fstype==p.fstype,'Destino mudou após revisão')
        task.checkpoint();task.seal()
        with self.b._audit(p.id) as (audit,logpath):
            audit('ARCHIVE_CONFIRMED source='+p.src_card+'/'+p.relative+' dest='+p.dst_card+'/'+p.dst_relative+'/'+p.output_name+' mode='+p.mode)
            try:
                mount=self.b.guard.write() if p.dst_card=='TF1' else contextlib.nullcontext()
                with mount:
                    folder,final=self._target(p.dst_card,p.dst_relative,p.output_name,p.members,p.mode)
                    self._space(folder,members,p.dst_card,p.mode)
                    _,path,fmt,new_snap=self._source(p.src_card,p.relative)
                    check(fmt==p.format and new_snap[2:]==snap[2:],'Arquivo mudou após revisão')
                    if p.src_card!=p.dst_card or p.dst_card!='TF1':
                        check(new_snap==snap,'Arquivo mudou após revisão')
                    # A fresh TF1 FUSE mount may assign different inode/device
                    # numbers; content/size/mtime are compared after reopen.
                    stage=folder/(STAGE_PREFIX+p.id) if p.mode=='direct' else final
                    self._no_nested(folder,stage)
                    with self._open(path,new_snap) as f:
                        check(digest(f,task,'Verificando pacote...',path.name,new_snap[2])==p.archive_sha256,'Arquivo mudou após revisão')
                        hashes=self._extract_stage(p,f,new_snap,fmt,path,stage,task,audit)
                    cleanup_pending=False
                    if p.mode=='direct':
                        self._publish_direct(p,folder,stage,hashes,task,audit)
                        cleanup_pending=not self._remove_stage(stage,p,hashes,task,audit)
                    else:
                        task.status('Salvando alterações...');self.b.sync();(stage/MARKER).unlink();self.b.sync()
                self.b._validate();audit('ARCHIVE_DONE originals_preserved')
                return {'action':'archive','files':len(hashes),'bytes':p.logical_bytes,'path':str(final),'log':str(logpath),'capacity':self.b.capacity(),'stage_cleanup_pending':cleanup_pending}
            except BaseException as e:
                audit('ARCHIVE_ABORT '+type(e).__name__+': '+str(e));raise
