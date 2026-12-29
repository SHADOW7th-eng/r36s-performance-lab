# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""Use actual GUI navigation and archive backend with only synthetic archives."""
import os,io,zipfile,tarfile,hashlib,tempfile,time,unittest,json
from pathlib import Path
from unittest.mock import patch
if not hasattr(os,'sync'):os.sync=lambda:None
import manager_backend as mb
import manager_archive as ar
import corvino_transfer as ct
import corvino_manager_gui as cg
from manager_native import LiveModel,LiveView
class ArchiveUI(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='archive-ui-fixture-');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.tf1=self.root/'TF1';self.tf2=self.root/'TF2'
        self.src=self.tf2/'archives';self.src.mkdir(parents=True)
        self.dest=self.tf1/'output';self.dest.mkdir(parents=True)
        (self.tf2/'ports/Corvino/logs').mkdir(parents=True)
        self.zip=self.src/'sample.zip'
        with zipfile.ZipFile(self.zip,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('folder/data.txt',b'test-data');z.writestr('readme.txt',b'example')
        for name in ('sample.rar','sample.7z','split.7z.001','split.7z.002'):(self.src/name).write_bytes(b'mock archive name')
        self.tar=self.tf1/'sample.tgz'
        with tarfile.open(self.tar,'w:gz') as t:
            data=b'tar-example';x=tarfile.TarInfo('tar.txt');x.size=len(data);t.addfile(x,io.BytesIO(data))
        for n in ('validate_mounts','tf1_write'):
            q=patch.object(ct,n,side_effect=AssertionError('hardware prohibited'));q.start();self.addCleanup(q.stop)
        self.backend=mb.Backend.fixture(self.root)
    def model(self):
        m=LiveModel(self.backend,fixture=True);self.wait(m,'home');return m
    def wait(self,m,screen):
        end=time.monotonic()+15
        while time.monotonic()<end:
            m.tick()
            if m.screen==screen and m.task is None:return
            if m.screen=='error':self.fail(m.detail)
            time.sleep(.003)
        self.fail(f'Expected {screen}, got {m.screen}')
    def menu(self,m,card='TF2'):
        for _ in range(6):m.key('DOWN')
        m.key('A');m.key('DOWN');m.key('DOWN');m.key('A')
        for _ in range(3):m.key('DOWN')
        m.key('A');self.assertEqual(m.screen,'archive_source')
        if card=='TF1':m.key('UP')
        m.key('A');self.wait(m,'archive_browse')
    def select(self,m,name,dest=False):
        offset=1 if dest else 0; target=next(i for i,e in enumerate(m.archive_entries) if e.name==name)+offset
        while m.cursor!=target:m.key('DOWN')
        m.key('A')
    def to_zip(self,m):
        self.menu(m);self.select(m,'archives');self.wait(m,'archive_browse')
        self.select(m,'sample.zip');self.assertEqual(m.screen,'archive_dest')
    def arm(self,m,dest_folder=None):
        m.key('A');self.wait(m,'archive_dest_browse')
        if dest_folder:self.select(m,dest_folder,True);self.wait(m,'archive_dest_browse')
        m.key('X');self.wait(m,'archive_review')
        m.key('START');self.assertEqual(m.screen,'archive_review')
        m.key('A');m.key('START');self.assertEqual(m.screen,'archive_confirm')
        m.key('RIGHT');m.key('A');self.assertEqual(m.screen,'archive_armed')
    def test_formats_visible_and_unsupported_safe(self):
        m=self.model();self.menu(m);self.select(m,'archives');self.wait(m,'archive_browse')
        entries={e.name:e for e in m.archive_entries}
        self.assertTrue(entries['sample.zip'].supported)
        for n in ('sample.rar','sample.7z','split.7z.001','split.7z.002'):self.assertFalse(entries[n].supported)
        self.select(m,'sample.rar');self.assertEqual(m.screen,'archive_info');m.key('B');self.assertEqual(m.screen,'archive_browse')
        self.assertFalse((self.dest/'sample-extracted').exists())
    def test_zip_tf2_to_tf1_and_no_overwrite(self):
        m=self.model();self.to_zip(m);self.arm(m,'output')
        target=self.dest/'sample-extracted';self.assertFalse(target.exists())
        original=hashlib.sha256(self.zip.read_bytes()).hexdigest()
        m.key('START');self.wait(m,'archive_result')
        self.assertEqual((target/'folder/data.txt').read_bytes(),b'test-data');self.assertEqual((target/'readme.txt').read_bytes(),b'example')
        self.assertFalse((target/ar.MARKER).exists());self.assertFalse(self.backend.guard.writing)
        self.assertEqual(hashlib.sha256(self.zip.read_bytes()).hexdigest(),original)
        self.assertIn('ARCHIVE',Path(m.archive_result['log']).read_text())
        m.key('EXIT');self.assertTrue(m.done)
    def test_tar_tf1_to_tf2(self):
        m=self.model();self.menu(m,'TF1');self.select(m,'sample.tgz');self.arm(m)
        m.key('START');self.wait(m,'archive_result')
        self.assertEqual((self.tf2/'sample-extracted/tar.txt').read_bytes(),b'tar-example')
        self.assertTrue(self.tar.exists());self.assertFalse(self.backend.guard.writing)
    def test_cancel_safe_and_select_exit(self):
        m=self.model();self.to_zip(m);self.arm(m,'output')
        plan=m.archive_plan;m.key('B');m.key('B');m.key('B')
        self.assertEqual(m.screen,'archive_dest_browse')
        self.assertNotIn(plan.id,m.archive_backend.pending)
        self.assertFalse((self.dest/'sample-extracted').exists())
        m.key('EXIT');self.assertTrue(m.done)
    def test_render_english_supported_review_and_result(self):
        class Recorder:
            def __init__(self):self.calls=[];self.fonts=json.loads((cg.ASSET_DIR/'glyphs.json').read_text(encoding='utf8'))
            def __getattr__(self,key):return lambda *a,**kw:None
            def measure(self,text,style='body'):
                glyphs=self.fonts[style]['glyphs'];return sum(glyphs.get(k,glyphs['?'])[4] for k in str(text))
            def text(self,x,y,text,*a,**kw):self.calls.append(str(text))
        r=Recorder();v=LiveView(r);m=self.model();m.language='en';self.menu(m)
        self.select(m,'archives');self.wait(m,'archive_browse');v.draw(m)
        self.assertIn('ARCHIVES',r.calls)
        self.select(m,'sample.rar');r.calls.clear();v.draw(m);self.assertIn('Extractor unavailable',r.calls);m.key('B')
        self.select(m,'sample.zip');self.arm(m,'output');r.calls.clear();v.draw(m)
        self.assertIn('PRESS START TO CONFIRM',r.calls);m.key('START');self.wait(m,'archive_result')
        r.calls.clear();v.draw(m);self.assertIn('EXTRACTION COMPLETE',r.calls)
