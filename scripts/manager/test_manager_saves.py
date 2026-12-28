#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
import os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
if not hasattr(os,"sync"):os.sync=lambda:None
import corvino_transfer as ct
import manager_backend as mb
import manager_saves as ms
class Saves(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="corvino-saves-fixture-");self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.tf1=self.base/"TF1";self.tf2=self.base/"TF2"
        for card in (self.tf1,self.tf2):
            for k in ("psx","n64","dreamcast"):(card/k).mkdir(parents=True)
        (self.tf2/"ports"/"Corvino"/"logs").mkdir(parents=True)
        self.a=self.tf1/"psx";self.b=self.tf2/"psx"
        self.rom="Game (USA).chd";self.save="Game (USA).srm";self.state="Game (USA).state2"
        (self.a/self.rom).write_bytes(b"rom");(self.a/self.save).write_bytes(b"save");(self.a/self.state).write_bytes(b"state")
        (self.a/"shared.srm").write_bytes(b"shared")
        for n in ("validate_mounts","tf1_write"):
            p=patch.object(ct,n,side_effect=AssertionError("hardware prohibited"));p.start();self.addCleanup(p.stop)
        self.engine=mb.Backend.fixture(self.base);self.s=ms.SaveBackend(self.engine)
    def task(self,fn,ok=True):
        t=mb.Task(fn);t.thread.join(20);self.assertFalse(t.thread.is_alive());r=t.poll()
        if ok:self.assertFalse(r.error,r.error);return r.value
        self.assertTrue(r.error);return r.error
    def games(self,card="TF1",kind="psx"):return self.task(lambda t:self.s.inventory(card,kind,t))
    def plan(self,scope="game+saves",action="copy",card="TF1",ok=True):
        games=self.games(card)
        return self.task(lambda t:self.s.preview(card,"psx",action,games,scope,t),ok)
    def runplan(self,p,ok=True,token=None):return self.task(lambda t:self.s.execute(p,token if token is not None else p.token,t),ok)
    def test_copy_combined(self):
        p=self.plan();self.assertEqual({(e.name,e.role) for e in p.entries},{(self.rom,"ROM"),(self.save,"SAVE"),(self.state,"SAVE")})
        r=self.runplan(p);self.assertEqual(r["files"],3)
        for n in (self.rom,self.save,self.state):self.assertEqual((self.a/n).read_bytes(),(self.b/n).read_bytes())
        self.assertFalse((self.b/"shared.srm").exists())
    def test_move_combined_tf1(self):
        p=self.plan(action="move");r=self.runplan(p)
        self.assertTrue(all(not (self.a/n).exists() for n in (self.rom,self.save,self.state)))
        self.assertEqual((self.b/self.save).read_bytes(),b"save");self.assertTrue((self.a/"shared.srm").exists())
        log=Path(r["log"]).read_text();self.assertLess(log.index("ALL_DESTINATIONS_VERIFIED"),log.index("SOURCE_REMOVE_BEGIN"))
        self.assertFalse(self.engine.guard.writing)
    def test_move_saves_only_reverse(self):
        for n in (self.rom,self.save,self.state):(self.b/n).write_bytes((self.a/n).read_bytes())
        (self.a/self.save).unlink();(self.a/self.state).unlink()
        p=self.plan(scope="saves",action="move",card="TF2")
        self.assertEqual(len(p.rom_proof),1);self.assertEqual(len(p.entries),2)
        self.runplan(p);self.assertTrue((self.a/self.rom).exists());self.assertTrue((self.b/self.rom).exists())
        self.assertEqual((self.a/self.save).read_bytes(),b"save");self.assertFalse((self.b/self.save).exists())
    def test_saves_only_requires_matching_rom(self):
        self.plan(scope="saves",ok=False)
        (self.b/self.rom).write_bytes(b"different");self.plan(scope="saves",ok=False)
        self.assertFalse((self.b/self.save).exists())
    def test_conflicting_save_never_overwritten(self):
        (self.b/self.save).write_bytes(b"other")
        self.plan(ok=False);self.assertEqual((self.b/self.save).read_bytes(),b"other")
    def test_identical_save_no_rewrite(self):
        (self.b/self.save).write_bytes(b"save");p=self.plan()
        self.assertEqual(next(e for e in p.entries if e.name==self.save).outcome,"identical")
        self.runplan(p);self.assertEqual((self.b/self.save).read_bytes(),b"save")
    def test_stale_same_size_bytes(self):
        p=self.plan();q=self.a/self.save;st=q.stat();q.write_bytes(b"DIFF");os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns))
        self.runplan(p,False);self.assertFalse((self.b/self.rom).exists());self.assertEqual(q.read_bytes(),b"DIFF")
    def test_midcopy_failure_source_intact(self):
        p=self.plan(action="move");old=self.s._copy_exclusive
        def fail(a,b,e,t,made):
            old(a,b,e,t,made)
            if e.name==self.save:raise OSError("fixture fault")
        with patch.object(self.s,"_copy_exclusive",side_effect=fail):self.runplan(p,False)
        for n in (self.rom,self.save,self.state):self.assertTrue((self.a/n).exists());self.assertFalse((self.b/n).exists())
    def test_wrong_token_and_cancellation(self):
        p=self.plan();self.runplan(p,False,token="invalid");p=self.plan();self.s.cancel(p);self.runplan(p,False)
        self.assertFalse((self.b/self.rom).exists())
    def test_dreamcast_shared_vmu_excluded(self):
        f=self.tf1/"dreamcast";(f/"Shenmue.chd").write_bytes(b"rom")
        for n in ("Shenmue.srm","Shenmue.sav","vmu_save_A1.bin","Shenmue.vmu"):(f/n).write_bytes(b"shared")
        self.assertEqual(self.games(kind="dreamcast"),())
        (f/"Shenmue.state").write_bytes(b"state")
        self.assertEqual(len(self.games(kind="dreamcast")),1)
        self.assertEqual(ms.game_saves(f,self.games(kind="dreamcast"),"dreamcast")[("Shenmue.chd",)],("Shenmue.state",))
    def test_ambiguous_same_stem(self):
        f=self.tf1/"n64";(f/"Duplicated.z64").write_bytes(b"x");(f/"Duplicated.n64").write_bytes(b"y");(f/"Duplicated.srm").write_bytes(b"save")
        self.assertEqual(self.games(kind="n64"),())
    def test_unmatched_display_name_blocked(self):
        (self.a/self.save).unlink();(self.a/self.state).unlink();(self.a/"Game.srm").write_bytes(b"unknown region")
        self.assertEqual(self.games(),())
    def test_destination_conflict_after_preview(self):
        p=self.plan();(self.b/self.save).write_bytes(b"new");self.runplan(p,False)
        self.assertEqual((self.b/self.save).read_bytes(),b"new")
if __name__=="__main__":unittest.main(verbosity=2)
