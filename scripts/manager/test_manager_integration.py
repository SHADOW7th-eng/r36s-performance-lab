#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Run actual transfer/deletion code on temporary fixture roots only."""
from pathlib import Path
import os, tempfile, time, unittest, threading, subprocess, sys
from unittest.mock import patch
from contextlib import contextmanager
import corvino_transfer as ct
import manager_backend as mb
from manager_native import LiveModel,LiveView
from corvino_manager_gui import SDL

class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='corvino-manager-fixture-')
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.tf1=self.base/'TF1';self.tf2=self.base/'TF2'
        for p in (self.tf1,self.tf2):
            (p/'psx').mkdir(parents=True)
            (p/'n64').mkdir()
        (self.tf2/'ports'/'Corvino'/'logs').mkdir(parents=True)
        (self.tf1/'psx'/'Aventura Lunar.chd').write_bytes(b'A'*(32768+11))
        (self.tf1/'psx'/'Aventura Lunar.srm').write_bytes(b'SAVE_A')
        (self.tf2/'psx'/'Corrida Noturna.chd').write_bytes(b'B'*(65536+7))
        (self.tf2/'psx'/'Corrida Noturna.srm').write_bytes(b'SAVE_B')
        # No physical mount calls should ever occur in fixtures.
        self.no_mount=patch.object(ct,'validate_mounts',side_effect=AssertionError('HARDWARE ACCESS FORBIDDEN IN FIXTURE'))
        self.no_writer=patch.object(ct,'tf1_write',side_effect=AssertionError('REAL MOUNT FORBIDDEN IN FIXTURE'))
        self.no_mount.start();self.no_writer.start()
        self.addCleanup(self.no_mount.stop);self.addCleanup(self.no_writer.stop)
        self.b=mb.Backend.fixture(self.base)
    def wait(self,m,screen,timeout=120):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            m.tick()
            if m.screen==screen and m.task is None:return
            if m.screen=='error':self.fail(m.detail)
            time.sleep(.003)
        self.fail(f'UI timeout: wanted {screen}, got {m.screen}')
    def model(self):
        m=LiveModel(self.b,fixture=True)
        self.addCleanup(lambda: m.task.thread.join() if m.task is not None else None)
        self.wait(m,'home');return m
    def choose(self,m,action,source):
        for _ in range(action):m.key('DOWN')
        m.key('A')
        for _ in range(source):m.key('DOWN')
        m.key('A')
        self.wait(m,'systems');self.assertEqual(m.systems,('psx',))
        m.key('A');self.wait(m,'games');self.assertEqual(len(m.games),1)
        m.key('A');m.key('LEFT');m.key('A')
    def confirm(self,m):
        self.wait(m,'review')
        m.key('START');self.assertEqual(m.screen,'review')
        m.key('X');self.assertEqual(m.screen,'review');m.key('A');self.assertEqual(m.screen,'confirm')
        m.key('START');self.assertEqual(m.screen,'confirm')
        m.key('X');self.assertEqual(m.screen,'confirm')
        m.key('RIGHT');m.key('A');self.assertEqual(m.screen,'armed')
        m.key('A');self.assertEqual(m.screen,'armed')
        m.key('START');self.wait(m,'result')
    def test_menu_immediate_startup_no_scan(self):
        entered=threading.Event();release=threading.Event()
        def slow():
            entered.set();release.wait(3);return self.b
        m=LiveModel(backend_factory=slow,fixture=True)
        self.assertTrue(entered.wait(1));self.assertEqual(m.screen,'home')
        self.assertTrue(m.booting)
        m.key('A');self.assertEqual(m.screen,'busy')
        release.set();self.wait(m,'direction')
        self.assertFalse(m.system_cache);self.assertFalse(m.game_cache)
    def test_language_save_and_reopen(self):
        from manager_i18n import tr,Raw
        m=self.model();path=self.b.logdir/'manager-settings.json'
        self.assertFalse(path.exists())
        for _ in range(6):m.key('DOWN')
        m.key('A');m.key('A');m.key('DOWN');m.key('A')
        self.assertEqual(m.language,'en');self.wait(m,'settings')
        self.assertTrue(path.exists());self.assertEqual(self.model().language,'en')
        self.assertEqual(tr('en','5 jogos • Esquerda: ir a Continuar'),'5 games • Left: go to Continue')
        self.assertEqual(tr('en',Raw('Mover')),'Mover')
        m.key('EXIT');self.assertTrue(m.done)
    def test_result_waits_for_input_and_restore_navigation(self):
        m=self.model();self.choose(m,2,1)
        m.key('A');self.wait(m,'review')
        cap=m.cards
        # Stub only final I/O result on systems without Linux directory operations.
        def finish(p,t):
            t.seal();return {'action':'delete','mode':'trash','files':1,'bytes':65543,'capacity':cap}
        with patch.object(self.b,'execute_delete',side_effect=finish):
            self.confirm(m)
        for _ in range(100):m.tick()
        self.assertFalse(m.done);self.assertEqual(m.screen,'result')
        m.key('A')
        for _ in range(3):m.key('DOWN')
        m.key('A');m.key('DOWN')
        with patch.object(self.b,'trash',return_value=(('synthetic','psx',65543),)):
            m.key('A');self.wait(m,'trash')
        self.assertEqual(m.transactions[0][0],'synthetic')
        m.key('EXIT');self.assertTrue(m.done)
    def open_save_flow(self,m,choice,source=0):
        for _ in range(5):m.key('DOWN')
        m.key('A');self.assertEqual(m.screen,'saves')
        for _ in range(choice):m.key('DOWN')
        m.key('A');self.assertEqual(m.screen,'direction')
        for _ in range(source):m.key('DOWN')
        m.key('A');self.wait(m,'systems')
        self.assertIn('psx',m.systems)
        while m.systems[m.cursor]!='psx':m.key('DOWN')
        m.key('A');self.wait(m,'games')
        self.assertEqual(len(m.games),1)
        m.key('A');m.key('LEFT');m.key('A')
    def test_save_manager_all_actions(self):
        for choice in range(4):
            with self.subTest(choice=choice):
                if choice:self.setUp()
                dst=self.tf2/'psx';src=self.tf1/'psx'
                # Save-only requires the identical ROM on destination.
                if choice>=2:(dst/'Aventura Lunar.chd').write_bytes((src/'Aventura Lunar.chd').read_bytes())
                m=self.model();self.open_save_flow(m,choice);self.wait(m,'review')
                p=m.plan
                self.assertEqual(p.scope,'game+saves' if choice<2 else 'saves')
                self.assertEqual(p.action,'copy' if choice%2==0 else 'move')
                self.assertIn('SAVE',{e.role for e in p.entries})
                self.assertEqual('ROM' in {e.role for e in p.entries},choice<2)
                self.confirm(m)
                self.assertTrue((dst/'Aventura Lunar.srm').is_file())
                self.assertEqual((src/'Aventura Lunar.srm').exists(),choice%2==0)
                self.assertEqual((src/'Aventura Lunar.chd').exists(),choice!=1)
                self.assertEqual(m.outcome['scope'],p.scope)
                self.assertFalse(m.done)
    def test_save_only_requires_identical_rom_and_cancel(self):
        m=self.model();self.open_save_flow(m,2);self.wait(m,'error')
        self.assertFalse((self.tf2/'psx'/'Aventura Lunar.srm').exists())
        m.key('A');self.open_save_flow(m,0);self.wait(m,'review')
        p=m.plan;m.key('B');self.assertNotIn(p.id,m.save_backend.pending)
        self.assertFalse((self.tf2/'psx'/'Aventura Lunar.srm').exists())
    def test_save_view_english_and_portuguese(self):
        import json
        import corvino_manager_gui as cg
        class Recorder:
            def __init__(self):self.calls=[];self.fonts=json.loads((cg.ASSET_DIR/'glyphs.json').read_text(encoding='utf8'))
            def __getattr__(self,key):return lambda *a,**kw:None
            def measure(self,text,style='body'):
                glyphs=self.fonts[style]['glyphs'];return sum(glyphs.get(k,glyphs['?'])[4] for k in str(text))
            def text(self,x,y,text,style='body',color=cg.WHITE,maxw=None,align='left'):
                self.calls.append((str(text),y,style,maxw))
        r=Recorder();v=LiveView(r);m=self.model()
        for _ in range(5):m.key('DOWN')
        m.key('A')
        for lang,expected in [('pt','GERENCIAR SAVES'),('en','MANAGE SAVES')]:
            m.language=lang;r.calls.clear();v.draw(m);texts={a[0] for a in r.calls}
            self.assertIn(expected,texts);self.assertNotIn('X',texts)
        m.key('B');m.goto('home');self.open_save_flow(m,0);self.wait(m,'review')
        m.language='en';r.calls.clear();v.draw(m);texts={a[0] for a in r.calls}
        self.assertIn('COPY GAME + SAVES',texts)
        self.assertIn('Save: Aventura Lunar.srm',texts)
        self.assertTrue(any(x.startswith('Required space:') for x in texts))
        m.key('A');m.key('RIGHT');m.key('A');r.calls.clear();v.draw(m)
        self.assertIn('PRESS START TO CONFIRM',{a[0] for a in r.calls})
        m.key('EXIT')
        self.assertTrue(m.done)
    def test_theme_live_switch_persistence_and_language(self):
        import json, manager_themes as th
        from manager_i18n import tr
        m=self.model();path=self.b.logdir/'manager-settings.json';self.assertFalse(path.exists())
        self.assertEqual(m.theme,'purple')
        for _ in range(6):m.key('DOWN')
        m.key('A');m.key('DOWN');m.key('A');self.assertEqual(m.screen,'theme')
        for target in ('cyber','red','contrast','purple'):
            desired=list(th.NAMES).index(target)
            while m.cursor!=desired:m.key('DOWN')
            m.key('A');self.assertEqual(m.theme,target);self.wait(m,'settings')
            self.assertEqual(self.model().theme,target)
            self.assertEqual(json.loads(path.read_text())['theme'],target)
            m.key('A')  # selected Theme remains active
        m.key('B');m.key('UP');m.key('A');m.key('DOWN');m.key('A');self.wait(m,'settings')
        reopened=self.model();self.assertEqual(reopened.language,'en');self.assertEqual(reopened.theme,'purple')
        self.assertEqual(tr('en','ESCOLHER TEMA'),'CHOOSE THEME')
        self.assertEqual(len({th.palette(t)['PURPLE'] for t in th.NAMES}),4)
    def test_sort_preserves_marked_files_and_x_review(self):
        src=self.tf1/'psx'
        (src/'Zebra.chd').write_bytes(b'Z'*70000);(src/'Beta.chd').write_bytes(b'B'*100)
        now=time.time();os.utime(src/'Aventura Lunar.chd',(now-100,now-100))
        os.utime(src/'Beta.chd',(now-20,now-20));os.utime(src/'Zebra.chd',(now-50,now-50))
        m=self.model();m.key('A');m.key('A');self.wait(m,'systems');m.key('A');self.wait(m,'games')
        self.assertEqual([g.name for g in m.games],sorted(g.name for g in m.games))
        m.key('X');self.assertEqual(m.screen,'games') # nothing selected
        m.key('A');m.key('DOWN');m.key('A')
        original={g.files for g in m.selected}
        m.key('RIGHT');self.assertEqual(m.screen,'sort')
        m.key('DOWN');m.key('A');self.assertEqual(m.sort_mode,'size')
        self.assertEqual([g.size for g in m.games],sorted((g.size for g in m.games),reverse=True))
        self.assertEqual({g.files for g in m.selected},original)
        m.key('RIGHT');m.key('DOWN');m.key('A');self.wait(m,'games')
        self.assertEqual(m.sort_mode,'modified')
        self.assertEqual([Path(g.files[0]).stem for g in m.games],['Beta','Zebra','Aventura Lunar'])
        self.assertEqual({g.files for g in m.selected},original)
        m.key('X');self.wait(m,'review')
        self.assertEqual({e.name for e in m.plan.entries},{n for group in original for n in group})
        m.key('START');self.assertEqual(m.screen,'review')
        m.key('B');m.key('EXIT');self.assertTrue(m.done)
    def test_system_tools_lazy_diagnostics_refresh_and_read_only(self):
        import manager_system as ms
        fake=self.base/'system';(fake/'proc').mkdir(parents=True)
        mem=fake/'proc'/'meminfo';mem.write_text('MemTotal: 960000 kB\nMemAvailable: 128000 kB\n',encoding='utf8')
        calls=[]
        def factory(b):calls.append(b);return ms.SystemTools.fixture(b,fake,'Foco nao confirmado')
        m=LiveModel(self.b,fixture=True,system_factory=factory);self.wait(m,'home')
        self.assertEqual(calls,[]);self.assertFalse((self.b.logdir/'exports').exists())
        for _ in range(6):m.key('DOWN')
        m.key('A');m.key('DOWN');m.key('DOWN');m.key('A')
        self.assertEqual(m.screen,'system');self.assertEqual(calls,[])
        m.key('A');self.wait(m,'system_diag');self.assertEqual(len(calls),1)
        self.assertEqual(dict(m.system_report.rows)['RAM disponivel'],'125.0 MiB')
        mem.write_text('MemTotal: 960000 kB\nMemAvailable: 256000 kB\n',encoding='utf8')
        m.key('A');self.wait(m,'system_diag')
        self.assertEqual(dict(m.system_report.rows)['RAM disponivel'],'250.0 MiB')
        self.assertFalse((self.b.logdir/'exports').exists())
        m.key('B');m.key('EXIT');self.assertTrue(m.done)
    def test_system_log_view_and_explicit_export(self):
        import manager_system as ms
        fake=self.base/'system';fake.mkdir()
        log=self.b.logdir/'focus-test.log';data=b'line 1\nSTOP: ES ainda ativo\n\x1b[31mred\n';log.write_bytes(data)
        (self.b.logdir/'secret.txt').write_text('do not list',encoding='utf8')
        m=LiveModel(self.b,fixture=True,system_factory=lambda b:ms.SystemTools.fixture(b,fake));self.wait(m,'home')
        for _ in range(6):m.key('DOWN')
        m.key('A');m.key('DOWN');m.key('DOWN');m.key('A');m.key('DOWN');m.key('A');self.wait(m,'system_logs')
        self.assertEqual([i.name for i in m.system_logs],['focus-test.log'])
        m.key('A');self.wait(m,'system_view')
        self.assertNotIn(chr(27),' '.join(m.system_view.lines))
        self.assertFalse((self.b.logdir/'exports').exists())
        m.key('B');m.key('B');m.key('DOWN');m.key('A');self.wait(m,'system_logs')
        m.key('X');self.assertEqual(m.screen,'system_logs')
        m.key('A');m.key('X');self.wait(m,'system_review')
        m.key('START');self.assertEqual(m.screen,'system_review')
        m.key('A');m.key('START');self.assertEqual(m.screen,'system_confirm')
        m.key('RIGHT');m.key('A');self.assertEqual(m.screen,'system_armed')
        self.assertFalse((self.b.logdir/'exports').exists())
        m.key('A');self.assertEqual(m.screen,'system_armed')
        m.key('START');self.wait(m,'system_result')
        out=Path(m.system_outcome['path']);self.assertEqual(out.parent,self.b.logdir/'exports')
        self.assertEqual((out/log.name).read_bytes(),data);self.assertEqual(log.read_bytes(),data)
        self.assertFalse(m.done);m.tick();self.assertEqual(m.screen,'system_result')
        m.key('EXIT');self.assertTrue(m.done)
    def test_gui_copy_actual_engine(self):
        m=self.model();self.choose(m,0,0)
        self.wait(m,'review')
        self.assertEqual([e.name for e in m.plan.entries],['Aventura Lunar.chd'])
        self.assertFalse((self.tf2/'psx'/'Aventura Lunar.chd').exists())
        self.confirm(m)
        a=self.tf1/'psx'/'Aventura Lunar.chd';b=self.tf2/'psx'/'Aventura Lunar.chd'
        self.assertEqual(a.read_bytes(),b.read_bytes())
        self.assertEqual((a.with_suffix('.srm')).read_bytes(),b'SAVE_A')
        self.assertFalse(b.with_suffix('.srm').exists())
        log=Path(m.outcome['log']).read_text()
        self.assertIn('DEST_VERIFIED',log);self.assertIn('DONE bytes=',log)
        self.assertFalse(self.b.guard.writing)
    def test_gui_move_reverse_actual_engine(self):
        m=self.model();self.choose(m,1,1);self.confirm(m)
        self.assertFalse((self.tf2/'psx'/'Corrida Noturna.chd').exists())
        self.assertEqual((self.tf1/'psx'/'Corrida Noturna.chd').read_bytes(),b'B'*(65536+7))
        self.assertEqual((self.tf2/'psx'/'Corrida Noturna.srm').read_bytes(),b'SAVE_B')
        self.assertIn('SOURCE_REMOVED',Path(m.outcome['log']).read_text())
    def test_gui_move_tf1_protected_simulated_writer(self):
        m=self.model();self.choose(m,1,0);self.confirm(m)
        self.assertFalse((self.tf1/'psx'/'Aventura Lunar.chd').exists())
        self.assertEqual((self.tf2/'psx'/'Aventura Lunar.chd').read_bytes(),b'A'*(32768+11))
        self.assertEqual((self.tf1/'psx'/'Aventura Lunar.srm').read_bytes(),b'SAVE_A')
        self.assertFalse(self.b.guard.writing)
    def test_gui_permanent_delete_requires_a_then_start(self):
        m=self.model();self.choose(m,2,0);self.assertEqual(m.screen,'mode')
        m.key('DOWN');m.key('A');self.wait(m,'review')
        self.assertTrue((self.tf1/'psx'/'Aventura Lunar.chd').exists())
        self.confirm(m)
        self.assertEqual(m.outcome['mode'],'permanent')
        self.assertFalse((self.tf1/'psx'/'Aventura Lunar.chd').exists())
        self.assertEqual((self.tf1/'psx'/'Aventura Lunar.srm').read_bytes(),b'SAVE_A')
        self.assertTrue((self.tf2/'psx'/'Corrida Noturna.chd').exists())
        self.assertFalse(self.b.guard.writing)
    def test_gui_trash_then_restore(self):
        m=self.model();self.choose(m,2,1);self.assertEqual(m.screen,'mode')
        m.key('A');self.confirm(m)
        self.assertEqual(m.outcome['mode'],'trash')
        for _ in range(10):m.tick();self.assertEqual(m.screen,'result');self.assertFalse(m.done)
        self.assertFalse((self.tf2/'psx'/'Corrida Noturna.chd').exists())
        self.assertTrue((self.tf2/'psx'/'Corrida Noturna.srm').exists())
        m.key('A')
        for _ in range(3):m.key('DOWN')
        m.key('A');m.key('DOWN');m.key('A');self.wait(m,'trash');self.assertEqual(len(m.transactions),1)
        m.key('A');self.confirm(m)
        self.assertEqual(m.outcome['action'],'restore')
        self.assertEqual((self.tf2/'psx'/'Corrida Noturna.chd').read_bytes(),b'B'*(65536+7))
    def test_review_cancel_consumes_plan_without_writes(self):
        m=self.model();self.choose(m,0,0);self.wait(m,'review');p=m.plan
        m.key('A');m.key('RIGHT');m.key('A');self.assertEqual(m.screen,'armed')
        m.key('B');m.key('B');m.key('B');self.assertEqual(m.screen,'games')
        self.assertNotIn(p.id,self.b._pending)
        self.assertFalse((self.tf2/'psx'/'Aventura Lunar.chd').exists())
    def test_stale_plan_fails_before_write(self):
        m=self.model();self.choose(m,0,0);self.wait(m,'review')
        (self.tf1/'psx'/'Aventura Lunar.chd').write_bytes(b'changed')
        m.key('A');m.key('RIGHT');m.key('A');m.key('START')
        self.wait(m,'error');self.assertFalse((self.tf2/'psx'/'Aventura Lunar.chd').exists())
    def test_destination_conflict_fails_without_overwrite(self):
        m=self.model();self.choose(m,0,0);self.wait(m,'review')
        target=self.tf2/'psx'/'Aventura Lunar.chd';target.write_bytes(b'new')
        m.key('A');m.key('RIGHT');m.key('A');m.key('START')
        self.wait(m,'error');self.assertEqual(target.read_bytes(),b'new')
    def test_fixture_refuses_symlink_platform_and_logs(self):
        target=self.tf1/'n64';target.rmdir();target.symlink_to(self.tf2/'n64',target_is_directory=True)
        with self.assertRaises(mb.Unsafe):self.b._folder('TF1','n64')
    def test_move_rejects_known_cross_library_reference(self):
        m=self.model();m.key('DOWN');m.key('A');m.key('A');self.wait(m,'systems')
        m.key('A');self.wait(m,'games')
        (self.tf1/'n64'/'external.m3u').write_text('../psx/Aventura Lunar.chd\n')
        m.key('A');m.key('LEFT');m.key('A');self.wait(m,'error')
        self.assertTrue((self.tf1/'psx'/'Aventura Lunar.chd').exists())
        self.assertFalse((self.tf2/'psx'/'Aventura Lunar.chd').exists())
    def test_move_rejects_changed_bytes_even_same_size_mtime(self):
        m=self.model();self.choose(m,1,0);self.wait(m,'review')
        p=self.tf1/'psx'/'Aventura Lunar.chd';st=p.stat();p.write_bytes(b'Z'*st.st_size)
        os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
        m.key('A');m.key('RIGHT');m.key('A');m.key('START');self.wait(m,'error')
        self.assertTrue(p.exists());self.assertFalse((self.tf2/'psx'/'Aventura Lunar.chd').exists())
    def test_progress_real_counters(self):
        selected=tuple(ct.inventory(self.tf1/'psx','psx'))
        def get(fn):
            t=mb.Task(fn);end=time.monotonic()+8
            events=[]
            while time.monotonic()<end:
                try:
                    while True:events.append(t.events.get_nowait())
                except Exception as e:
                    from queue import Empty
                    if not isinstance(e,Empty):raise
                r=t.poll()
                if r is not None:
                    self.assertFalse(r.error,r.error);return r.value,events
                time.sleep(.002)
            self.fail('worker stalled')
        plan,_=get(lambda t:self.b.preview_transfer('TF1','psx','copy',selected,t))
        _,events=get(lambda t:self.b.execute_transfer(plan,t))
        self.assertTrue(any(s.phase=='Gerando SHA-256' and s.completed==s.total==1 for s in events))
        self.assertTrue(any(s.phase=='Verificando destino' and s.completed==s.total==1 for s in events))
        self.assertTrue(any(s.phase=='Sincronizando dados' and s.total is None for s in events))
        self.assertTrue(all(s.total is None or 0<=s.completed<=s.total for s in events))
    def test_worker_ui_responsive_cancel_before_seal(self):
        m=self.model();gate=threading.Event();entered=threading.Event()
        wrote=[]
        def slow(t):
            t.status('Lendo...');entered.set();gate.wait(3);t.seal();wrote.append(True);return None
        m.start('scan',slow,'Analisando...','systems','direction')
        self.assertTrue(entered.wait(2));m.tick();self.assertEqual(m.screen,'busy')
        m.key('B');self.assertTrue(m.cancel_notice);gate.set()
        self.wait(m,'direction');self.assertFalse(wrote)
    def test_worker_cancel_rejected_after_seal(self):
        gate=threading.Event();entered=threading.Event()
        def work(t):t.seal();entered.set();gate.wait(3);return 'done'
        task=mb.Task(work);self.assertTrue(entered.wait(2))
        self.assertFalse(task.cancel());gate.set()
        task.thread.join(3);self.assertEqual(task.poll().value,'done')
    def test_sdl_live_frames(self):
        sdl=SDL();self.addCleanup(sdl.close);v=LiveView(sdl)
        m=self.model();v.draw(m);sdl.present()
        self.choose(m,2,0);v.draw(m);sdl.present();m.key('DOWN');m.key('A')
        self.wait(m,'review');v.draw(m);sdl.present();m.key('A');m.key('RIGHT');m.key('A')
        v.draw(m);sdl.present();m.key('START');self.wait(m,'result')
        v.draw(m);sdl.present()
        # Capture via SDL renderer, to isolated fixture file only.
        v.draw(m);sdl.png(self.base/'frame.png')
        self.assertTrue((self.base/'frame.png').read_bytes().startswith(b'\x89PNG'))
class GuardTests(unittest.TestCase):
    def test_cli_requires_both_flags(self):
        r=subprocess.run([sys.executable,'manager_native.py','--real'],capture_output=True,text=True)
        self.assertEqual(r.returncode,2);self.assertIn('both required',r.stderr)
    def test_device_guard_rejects_alias_or_wrong_options(self):
        with patch.object(ct,'validate_mounts'),patch('manager_backend.plain_dir'):
            def targets(*a,**k):
                command=a[0]
                if 'TARGET' not in command:return ''
                if '-S' not in command:return '/roms\n/mnt/corvino-tf1\n'
                return '/mnt/corvino-tf1\n' if command[-1]=='/dev/mmcblk1p3' else '/roms\n'
            with patch.object(ct,'mount_field',side_effect=lambda p,f:'ro' if p==ct.TF1 else 'rw'),patch('manager_backend.subprocess.check_output',side_effect=targets):
                g=mb.DeviceGuard()
                self.assertFalse(g.writing)
            with patch.object(ct,'mount_field',return_value='rw'),patch('manager_backend.subprocess.check_output',side_effect=targets):
                with self.assertRaises(mb.Unsafe):mb.DeviceGuard()
            def alt(*a,**k):return targets(*a,**k)+'/alias\n'
            with patch.object(ct,'mount_field',side_effect=lambda p,f:'ro' if p==ct.TF1 else 'rw'),patch('manager_backend.subprocess.check_output',side_effect=alt):
                with self.assertRaises(mb.Unsafe):mb.DeviceGuard()
if __name__=='__main__':unittest.main(verbosity=2)
