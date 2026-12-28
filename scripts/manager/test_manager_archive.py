# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
from pathlib import Path
import hashlib,io,os,stat,tarfile,tempfile,time,unittest,zipfile
from unittest.mock import patch
if not hasattr(os,'sync'):os.sync=lambda:None
import manager_backend as mb
import manager_archive as ar
import corvino_transfer as ct
class Immediate:
    def __init__(self):self.critical=False;self.events=[]
    def checkpoint(self):pass
    def status(self,*a):self.events.append(a)
    def seal(self):self.critical=True
class Cancel(Immediate):
    def checkpoint(self):raise mb.Cancelled('Cancelado')
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='archive-fixture-');self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.tf1=self.root/'TF1';self.tf2=self.root/'TF2'
        self.tf1.mkdir();self.tf2.mkdir();(self.tf2/'ports/Corvino/logs').mkdir(parents=True)
        for n in ('validate_mounts','tf1_write'):
            q=patch.object(ct,n,side_effect=AssertionError('hardware prohibited'));q.start();self.addCleanup(q.stop)
        self.b=mb.Backend.fixture(self.root);self.a=ar.ArchiveBackend(self.b)
        self.src=self.tf2/'downloads';self.src.mkdir();self.dst=self.tf1/'results';self.dst.mkdir()
    def makezip(self,name='archive.zip',items=None):
        p=self.src/name
        with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for n,s in (items or [('folder/hello.txt',b'abc'),('other.bin',b'defg')]):z.writestr(n,s)
        return p
    def maketar(self,name='archive.tar.gz',items=None):
        p=self.src/name
        with tarfile.open(p,'w:gz' if name.endswith(('.gz','.tgz')) else 'w:') as t:
            for n,s in (items or [('folder/hello.txt',b'abc'),('other.bin',b'defg')]):
                m=tarfile.TarInfo(n);m.size=len(s);t.addfile(m,io.BytesIO(s))
        return p
    def plan(self,p):return self.a.preview('TF2','downloads/'+p.name,'TF1','results',Immediate())
    def finish(self,p):return self.a.execute(p,p.token,Immediate())
    def test_zip_extract_verified(self):
        path=self.makezip();before=path.read_bytes();p=self.plan(path)
        self.assertEqual(p.logical_bytes,7);self.assertEqual(p.output_name,'archive-extracted')
        out=self.finish(p);d=Path(out['path'])
        self.assertEqual((d/'folder/hello.txt').read_bytes(),b'abc')
        self.assertEqual((d/'other.bin').read_bytes(),b'defg')
        self.assertFalse((d/ar.MARKER).exists());self.assertEqual(path.read_bytes(),before)
        self.assertFalse(self.b.guard.writing);self.assertIn('ARCHIVE_DONE',Path(out['log']).read_text())
    def test_tar_and_tgz(self):
        for name in ('one.tar','two.tar.gz','three.tgz'):
            p=self.plan(self.maketar(name));out=self.finish(p)
            self.assertEqual((Path(out['path'])/'folder/hello.txt').read_bytes(),b'abc')
    def test_browse_unsupported_multipart(self):
        self.makezip();(self.src/'example.rar').write_bytes(b'f');(self.src/'test.7z').write_bytes(b'g')
        (self.src/'multi.part1.rar').write_bytes(b'h');(self.src/'joined.001').write_bytes(b'i')
        (self.src/'split.zip').write_bytes(b'x');(self.src/'split.z01').write_bytes(b'y')
        names={e.name:e for e in self.a.browse('TF2','downloads',Immediate())}
        self.assertTrue(names['archive.zip'].supported)
        self.assertEqual(names['example.rar'].reason,'unsupported_parser')
        self.assertEqual(names['test.7z'].reason,'unsupported_parser')
        for n in ('multi.part1.rar','joined.001','split.zip','split.z01'):self.assertEqual(names[n].reason,'multipart')
    def test_absolute_and_traversal(self):
        for name in ('../outside','/outside','a/../../outside','C:/escape'):
            p=self.makezip(items=[(name,b'x')])
            with self.assertRaises(mb.Unsafe):self.plan(p)
        # Windows ZipInfo writer normalizes backslashes. Patch a synthetic
        # filename of the same length in the ZIP local + central headers.
        p=self.makezip(items=[('aXescape',b'x')])
        p.write_bytes(p.read_bytes().replace(b'aXescape',b'a'+bytes([92])+b'escape'))
        with self.assertRaises(mb.Unsafe):self.plan(p)
        self.assertEqual(list(self.dst.iterdir()),[])
    def test_casefold_collision_and_file_parent(self):
        for items in ([('Foo/a',b'a'),('foo/b',b'b')],[('file',b'a'),('file/x',b'b')],[('A',b'a'),('a',b'b')]):
            with self.assertRaises(mb.Unsafe):self.plan(self.makezip(items=items))
    def test_tar_links_and_zip_symlink(self):
        p=self.src/'link.tar'
        with tarfile.open(p,'w') as t:
            m=tarfile.TarInfo('link');m.type=tarfile.SYMTYPE;m.linkname='../outside';t.addfile(m)
        with self.assertRaises(mb.Unsafe):self.plan(p)
        p=self.src/'link.zip'
        with zipfile.ZipFile(p,'w') as z:
            m=zipfile.ZipInfo('link');m.create_system=3;m.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(m,'../escape')
        with self.assertRaises(mb.Unsafe):self.plan(p)
    def test_existing_destination_casefold(self):
        p=self.makezip();(self.dst/'ARCHIVE-EXTRACTED').mkdir()
        with self.assertRaises(mb.Unsafe):self.plan(p)
    def test_changed_archive_and_race_destination(self):
        path=self.makezip();p=self.plan(path);path.write_bytes(path.read_bytes()+b'extra')
        with self.assertRaises(mb.Unsafe):self.finish(p)
        p=self.plan(self.makezip());(self.dst/p.output_name).mkdir()
        with self.assertRaises(mb.Unsafe):self.finish(p)
        self.assertEqual(list((self.dst/p.output_name).iterdir()),[])
    def test_cancel_token_never_writes(self):
        p=self.plan(self.makezip());self.a.cancel(p)
        with self.assertRaises(mb.Unsafe):self.finish(p)
        p=self.plan(self.makezip())
        with self.assertRaises(mb.Cancelled):self.a.execute(p,p.token,Cancel())
        self.assertEqual(list(self.dst.iterdir()),[])
        p=self.plan(self.makezip())
        with self.assertRaises(mb.Unsafe):self.a.execute(p,'wrong',Immediate())
        self.assertEqual(list(self.dst.iterdir()),[])
    def test_fat32_limit_and_free_space(self):
        fat=[ar.ArchiveMember('huge',ar.FAT_MAX+1,'file')]
        with patch.object(self.a,'_filesystem',return_value='vfat'):
            with self.assertRaisesRegex(mb.Unsafe,'FAT32'):self.a._space(self.dst,fat,'TF1')
        with patch.object(self.a,'_filesystem',return_value='fuseblk'):
            with self.assertRaisesRegex(mb.Unsafe,'FAT32'):self.a._space(self.dst,fat,'TF1')
        with patch('manager_archive.shutil.disk_usage',return_value=type('Usage',(),{'free':1})()):
            with self.assertRaisesRegex(mb.Unsafe,'Espaço'):self.plan(self.makezip())
    def test_failed_write_keeps_marker_and_original(self):
        path=self.makezip();before=path.read_bytes();p=self.plan(path)
        real=ar.digest
        def fail(f,task,phase,label,size):
            if phase=='Verificando arquivos...':raise IOError('injected readback failure')
            return real(f,task,phase,label,size)
        with patch.object(ar,'digest',side_effect=fail):
            with self.assertRaises(IOError):self.finish(p)
        self.assertTrue((self.dst/p.output_name/ar.MARKER).exists())
        self.assertEqual(path.read_bytes(),before);self.assertFalse(self.b.guard.writing)
    def test_tf2_destination(self):
        path=self.makezip();p=self.a.preview('TF2','downloads/'+path.name,'TF2','',Immediate())
        with patch.object(self.b.guard,'write',side_effect=AssertionError('TF1 remount not needed')):
            out=self.finish(p)
        self.assertEqual((Path(out['path'])/'other.bin').read_bytes(),b'defg')
    def test_hidden_manager_and_absolute_paths_rejected(self):
        for rel in ('../TF1','/downloads','ports/Corvino','downloads/../'):
            with self.assertRaises(mb.Unsafe):self.a.browse('TF2',rel,Immediate())
