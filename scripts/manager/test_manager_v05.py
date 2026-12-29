# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""New v0.5 synthetic tests; no real card, mount or network access."""
import os, io, zipfile, tarfile, tempfile, time, unittest, hashlib, json
from pathlib import Path
from unittest.mock import patch
import manager_backend as mb
import manager_archive as ar
import manager_search as sr
import corvino_transfer as ct
import corvino_manager_gui as cg
from manager_native import LiveModel,LiveView,HOME_INDEX

class Immediate:
    def __init__(self):self.critical=False
    def checkpoint(self):pass
    def status(self,*a):pass
    def seal(self):self.critical=True

class Fixture(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='corvino-v05-test-'); self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.tf1=self.root/'TF1';self.tf2=self.root/'TF2'
        self.dest=self.tf1/'dest';self.dest.mkdir(parents=True)
        (self.tf2/'ports/Corvino/logs').mkdir(parents=True)
        self.src=self.tf2/'downloads';self.src.mkdir()
        self.zip=self.src/'Moon.zip'
        with zipfile.ZipFile(self.zip,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('folder/file.txt',b'a'*1536);z.writestr('readme.txt',b'b'*1024)
        (self.src/'split.part01.rar').write_bytes(b'part')
        (self.src/'plain.rar').write_bytes(b'rar')
        (self.src/'seven.7z').write_bytes(b'7z')
        (self.tf1/'psx').mkdir();(self.tf1/'psx/Noite Lunar.chd').write_bytes(b'ROM')
        (self.tf1/'psx/Noite Lunar.srm').write_bytes(b'save')
        (self.tf2/'notes.txt').write_bytes(b'note')
        for n in ('validate_mounts','tf1_write'):
            q=patch.object(ct,n,side_effect=AssertionError('hardware prohibited'));q.start();self.addCleanup(q.stop)
        self.b=mb.Backend.fixture(self.root);self.a=ar.ArchiveBackend(self.b)
    def preview(self,mode='direct',src='TF2',source='downloads/Moon.zip',dst='TF1',dest='dest'):
        return self.a.preview(src,source,dst,dest,Immediate(),mode=mode)
    def test_direct_staged_copy_and_reserved_space(self):
        (self.dest/'unrelated.txt').write_bytes(b'keep')
        before=self.zip.read_bytes();folder=self.preview('folder');direct=self.preview()
        self.assertGreater(direct.required_bytes,folder.required_bytes)
        result=self.a.execute(direct,direct.token,Immediate())
        self.assertEqual(Path(result['path']),self.dest)
        self.assertEqual((self.dest/'folder/file.txt').read_bytes(),b'a'*1536)
        self.assertEqual((self.dest/'readme.txt').read_bytes(),b'b'*1024)
        self.assertEqual((self.dest/'unrelated.txt').read_bytes(),b'keep')
        self.assertEqual(self.zip.read_bytes(),before);self.assertFalse(self.b.guard.writing)
        self.assertEqual(sorted(x.name for x in self.dest.iterdir()),['folder','readme.txt','unrelated.txt'])
        self.assertIn('ARCHIVE_DIRECT_COMMITTED',Path(result['log']).read_text())
    def test_direct_collision_casefold_and_no_merge(self):
        (self.dest/'FOLDER').mkdir()
        with self.assertRaisesRegex(mb.Unsafe,'já existe'):self.preview()
        self.assertEqual(list((self.dest/'FOLDER').iterdir()),[])
    def test_direct_rollback_owned_entries_and_preserve_source(self):
        (self.dest/'unrelated.txt').write_bytes(b'original')
        plan=self.preview();real=ar.digest
        def fail(f,task,phase,label,size):
            if phase=='Verificando arquivos...' and label=='readme.txt' and (self.dest/'readme.txt').exists():
                raise IOError('injected direct publish verify error')
            return real(f,task,phase,label,size)
        before=self.zip.read_bytes()
        with patch.object(ar,'digest',side_effect=fail):
            with self.assertRaises(IOError):self.a.execute(plan,plan.token,Immediate())
        self.assertFalse((self.dest/'readme.txt').exists())
        self.assertFalse((self.dest/'folder').exists())
        self.assertEqual((self.dest/'unrelated.txt').read_bytes(),b'original')
        self.assertEqual(self.zip.read_bytes(),before)
        self.assertTrue((self.dest/('.corvino-archive-stage-'+plan.id)/ar.MARKER).is_file())
        self.assertIn('ARCHIVE_ROLLBACK',next(self.b.logdir.glob('manager-*.jsonl')).read_text())
        self.assertFalse(self.b.guard.writing)
    def test_direct_existing_created_after_review(self):
        p=self.preview();(self.dest/'readme.txt').write_bytes(b'foreign')
        with self.assertRaises(mb.Unsafe):self.a.execute(p,p.token,Immediate())
        self.assertEqual((self.dest/'readme.txt').read_bytes(),b'foreign')
        self.assertFalse((self.dest/'folder').exists())
    def test_direct_reject_internal_hidden_path(self):
        with zipfile.ZipFile(self.zip,'w') as z:z.writestr('ports/Corvino/evil.sh',b'x')
        with self.assertRaises(mb.Unsafe):self.preview(dst='TF1',dest='')
        self.assertFalse((self.tf1/'ports').exists())
    def test_same_tf1_source_closed_before_guard(self):
        pth=self.tf1/'original.zip';pth.write_bytes(self.zip.read_bytes())
        plan=self.preview(src='TF1',source='original.zip',dest='dest')
        original=self.b.guard.write
        from contextlib import contextmanager
        @contextmanager
        def guard():
            # Assert no open descriptor of the TF1 source at unmount boundary.
            if Path('/proc/self/fd').exists():
                for f in Path('/proc/self/fd').iterdir():
                    try:self.assertNotEqual(os.readlink(f),str(pth))
                    except OSError:pass
            with original():yield
        with patch.object(self.b.guard,'write',guard):
            self.a.execute(plan,plan.token,Immediate())
        self.assertTrue((self.dest/'folder/file.txt').exists());self.assertTrue(pth.exists())
    def test_index_read_only_categories_card_platform_and_unicode(self):
        (self.tf2/'ports/Corvino/private.zip').write_bytes(b'x')
        (self.tf2/'.hidden').mkdir();(self.tf2/'.hidden/leak.zip').write_bytes(b'x')
        if hasattr(os,'symlink'):os.symlink(self.tf1/'psx',self.tf2/'link')
        index=sr.index_cards(self.b,('TF1','TF2'),Immediate())
        self.assertEqual([h.name for h in index.filter('noíte lunar','save','psx')],['Noite Lunar.srm'])
        self.assertEqual([h.name for h in index.filter('lunar','game','psx')],['Noite Lunar.chd'])
        indexed={h.relative:h for h in index.hits}
        self.assertIn('notes.txt',indexed)
        self.assertNotIn('ports/Corvino/private.zip',indexed)
        self.assertNotIn('.hidden/leak.zip',indexed)
        self.assertNotIn('link/Noite Lunar.srm',indexed)
        archives=index.filter(category='archive')
        self.assertEqual({h.name for h in archives},{'Moon.zip','plain.rar','seven.7z','split.part01.rar'})
        self.assertEqual(len([h for h in archives if h.supported]),1)
        one=sr.index_cards(self.b,('TF2',),Immediate())
        self.assertTrue(all(h.card=='TF2' for h in one.hits))
        with patch('manager_search.os.scandir',side_effect=AssertionError('keystroke touched disk')):
            self.assertEqual(len(index.filter('moon','archive')),1)
        self.assertFalse(self.b.guard.writing)
    def test_index_cancel_and_partial_limit(self):
        class Cancel(Immediate):
            def checkpoint(self):raise mb.Cancelled()
        with self.assertRaises(mb.Cancelled):sr.index_cards(self.b,('TF1',),Cancel())
        with patch.object(sr,'MAX_VISITED',2):
            result=sr.index_cards(self.b,('TF1','TF2'),Immediate())
        self.assertTrue(result.limited)
    @unittest.skipUnless(hasattr(os,'fork'),'requires isolated Linux child process')
    def test_hard_exit_leaves_durable_transaction_and_blocks_retry(self):
        # Real abrupt process termination (no Python exception cleanup). The
        # fixture contains no real mount or physical cards; fork inherits only fixtures.
        plan=self.preview();before=self.zip.read_bytes()
        class Kill(Immediate):
            def status(self,phase,*args):
                if phase=='Publicando arquivos...':os._exit(72)
        pid=os.fork()
        if pid==0:
            try:self.a.execute(plan,plan.token,Kill())
            except BaseException:os._exit(73)
            os._exit(74)
        _,status=os.waitpid(pid,0);self.assertEqual(os.WEXITSTATUS(status),72)
        stage=self.dest/(ar.STAGE_PREFIX+plan.id)
        self.assertTrue((stage/ar.MARKER).is_file())
        journal=json.loads((stage/ar.JOURNAL).read_text())
        self.assertEqual(journal['archive_sha256'],hashlib.sha256(before).hexdigest())
        self.assertEqual(journal['state'],'pending')
        self.assertEqual({x['path'] for x in journal['members']},{'folder/file.txt','readme.txt'})
        self.assertTrue((self.dest/'folder/file.txt').exists())
        self.assertEqual(self.zip.read_bytes(),before)
        self.a=ar.ArchiveBackend(self.b)
        with self.assertRaisesRegex(mb.Unsafe,'anterior pendente'):self.preview()
        with self.assertRaisesRegex(mb.Unsafe,'anterior pendente'):self.preview('folder',dest='dest/folder')
        self.assertTrue((stage/ar.JOURNAL).is_file())
    def test_malformed_zip_and_tar_refused_without_writes(self):
        for name,data in [('bad.zip',b'PK\x03\x04broken'),('bad.tar',b'invalid tar'*100),('bad.tgz',b'\x1f\x8b\x08broken')]:
            (self.src/name).write_bytes(data)
            with self.assertRaises((mb.Unsafe,ValueError,OSError,EOFError,zipfile.BadZipFile,tarfile.TarError)):
                self.preview(source='downloads/'+name)
            self.assertEqual(list(self.dest.iterdir()),[])
        self.assertFalse(self.b.guard.writing)
    def test_pending_marker_reserved_and_guarded(self):
        old=self.dest/'interrupted';old.mkdir();(old/ar.MARKER).write_text('incomplete')
        with self.assertRaisesRegex(mb.Unsafe,'anterior pendente'):self.preview(dest='dest/interrupted')
        with zipfile.ZipFile(self.zip,'w') as z:z.writestr(ar.JOURNAL,b'fake')
        with self.assertRaises(mb.Unsafe):self.preview()
    def test_dynamic_unknown_library_and_port_candidates(self):
        (self.tf1/'new-emulator').mkdir();(self.tf1/'new-emulator/unknown.rom').write_bytes(b'game')
        (self.tf2/'ports/Some Game.sh').write_bytes(b'script')
        (self.tf2/'ports/CORVINO_Update.sh').write_bytes(b'script')
        index=sr.index_cards(self.b,('TF1','TF2'),Immediate())
        self.assertIn('folder:new-emulator',index.platforms)
        self.assertEqual([h.name for h in index.filter(platform='folder:new-emulator',category='file')],['unknown.rom'])
        self.assertEqual([h.name for h in index.filter(category='port')],['Some Game.sh'])
        m=self.model();self.home(m,'search');m.key('DOWN');m.key('DOWN');m.key('Y');self.wait(m,'search_menu')
        self.assertIn('folder:new-emulator',m.search_platforms)
        while m.search_platforms[m.search_platform]!='folder:new-emulator':m.key('RIGHT')
        m.key('DOWN');m.key('A');self.wait(m,'search_keyboard');m.key('X')
        self.assertEqual([h.name for h in m.search_results],['unknown.rom'])
    def test_large_library_index_and_midscan_cancellation(self):
        for j in range(5):
            p=self.tf1/('library'+str(j));p.mkdir()
            for i in range(1000):(p/('Game-%04d.zip'%i)).touch()
        class MidCancel(Immediate):
            def __init__(self):self.count=0
            def checkpoint(self):
                self.count+=1
                if self.count>100:raise mb.Cancelled()
        with self.assertRaises(mb.Cancelled):sr.index_cards(self.b,('TF1','TF2'),MidCancel())
        t=time.monotonic();index=sr.index_cards(self.b,('TF1','TF2'),Immediate());elapsed=time.monotonic()-t
        self.assertFalse(index.limited);self.assertGreaterEqual(len(index.hits),5000)
        with patch('manager_search.os.scandir',side_effect=AssertionError('cache read')):
            answers=index.filter('game-0999','archive')
            self.assertEqual(len(answers),5)
        print('Synthetic 5000-entry scan: %.3fs'%elapsed)
    def model(self):
        m=LiveModel(self.b,fixture=True);self.wait(m,'home');return m
    def wait(self,m,target):
        end=time.monotonic()+10
        while time.monotonic()<end:
            m.tick()
            if m.screen=='error':self.fail(m.detail)
            if m.screen==target and m.task is None:return
            time.sleep(.002)
        self.fail('expected '+target+' got '+m.screen)
    def home(self,m,action):
        self.assertEqual(m.screen,'home')
        for _ in range(len(HOME_INDEX)+1):
            if m.cursor==HOME_INDEX[action]:break
            m.key('DOWN')
        m.key('A')
    def select_name(self,m,name,entries,offset=0):
        i=next(i for i,e in enumerate(entries) if e.name==name)+offset
        while m.cursor!=i:m.key('DOWN')
        m.key('A')
    def test_new_archive_navigation_direct(self):
        m=self.model();self.home(m,'archive');self.assertEqual(m.screen,'archive_entry')
        m.key('DOWN');m.key('A');self.assertEqual(m.screen,'archive_scan_card')
        m.key('A');self.wait(m,'archive_results')
        self.select_name(m,'Moon.zip',m.archive_results)
        self.assertEqual(m.screen,'archive_dest');m.key('A');self.wait(m,'archive_dest_browse')
        self.select_name(m,'dest',m.archive_entries,1);self.wait(m,'archive_dest_browse');m.key('X')
        self.assertEqual(m.screen,'archive_extract_mode');m.key('DOWN');m.key('A');self.wait(m,'archive_review')
        self.assertEqual(m.archive_plan.mode,'direct')
        m.key('START');self.assertEqual(m.screen,'archive_review')
        m.key('A');m.key('RIGHT');m.key('A');self.assertEqual(m.screen,'archive_armed')
        self.assertFalse((self.dest/'readme.txt').exists());m.key('START');self.wait(m,'archive_result')
        self.assertTrue((self.dest/'readme.txt').exists());self.assertTrue(self.zip.exists())
    def test_manual_main_menu_offers_default_new_folder(self):
        m=self.model();self.home(m,'archive');m.key('A');self.assertEqual(m.screen,'archive_source')
        m.key('A');self.wait(m,'archive_browse');self.select_name(m,'downloads',m.archive_entries);self.wait(m,'archive_browse')
        self.select_name(m,'Moon.zip',m.archive_entries);m.key('A');self.wait(m,'archive_dest_browse');m.key('X')
        self.assertEqual(m.screen,'archive_extract_mode');m.key('A');self.wait(m,'archive_review')
        self.assertEqual(m.archive_plan.mode,'folder')
        m.key('B');self.assertEqual(m.screen,'archive_extract_mode');self.assertFalse((self.tf1/'Moon-extracted').exists())
    def test_search_keyboard_filter_and_cache_no_startup_scan(self):
        actual=sr.index_cards
        with patch('manager_search.index_cards',wraps=actual) as scan:
            m=self.model();self.assertEqual(scan.call_count,0)
            self.home(m,'search');m.key('DOWN');m.key('RIGHT');m.key('RIGHT');m.key('RIGHT') # archive filter
            m.key('DOWN');m.key('DOWN');m.key('A');self.wait(m,'search_keyboard')
            self.assertEqual(scan.call_count,1)
            with patch('manager_search.os.scandir',side_effect=AssertionError('no card read while typing')):
                # M at row 1 col 4; O at row 1 col 6.
                m.key('DOWN')
                for _ in range(4):m.key('RIGHT')
                m.key('A');m.key('RIGHT');m.key('RIGHT');m.key('A');m.key('X')
                self.assertEqual(m.screen,'search_results')
                self.assertEqual([h.name for h in m.search_results],['Moon.zip'])
                m.key('A');self.assertEqual(m.screen,'search_detail')
                m.key('B');m.key('B');m.key('A');self.assertEqual(m.screen,'search_keyboard')
            self.assertEqual(scan.call_count,1)
            m.key('B');m.key('DOWN');m.key('A');self.wait(m,'search_keyboard')
            self.assertEqual(scan.call_count,2)
    def test_archive_listing_unsupported_details_and_english(self):
        class Recorder:
            def __init__(self):self.calls=[];self.fonts=json.loads((cg.ASSET_DIR/'glyphs.json').read_text(encoding='utf8'))
            def __getattr__(self,key):return lambda *a,**kw:None
            def measure(self,text,style='body'):
                glyphs=self.fonts[style]['glyphs'];return sum(glyphs.get(k,glyphs['?'])[4] for k in str(text))
            def text(self,x,y,text,*a,**kw):self.calls.append(str(text))
        m=self.model();v=LiveView(Recorder());m.language='en';self.home(m,'archive');v.draw(m)
        self.assertIn('LIST ARCHIVES',v.s.calls)
        m.key('DOWN');m.key('A');m.key('A');self.wait(m,'archive_results')
        self.select_name(m,'plain.rar',m.archive_results);self.assertEqual(m.screen,'archive_info');v.s.calls.clear();v.draw(m)
        self.assertIn('Extractor unavailable',v.s.calls);m.key('B');self.assertEqual(m.screen,'archive_results')
        m.key('Y');self.assertEqual(m.screen,'search_detail');v.s.calls.clear();v.draw(m)
        self.assertTrue(any('TF2:/downloads/plain.rar' in x for x in v.s.calls));m.key('B');m.key('EXIT');self.assertTrue(m.done)

if __name__=='__main__':unittest.main()
