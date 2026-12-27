# Copyright (c) 2026 Shadow (SHADOW7th-eng)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from contextlib import contextmanager
from corvino_transfer import *
class Lab(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.a=Path(self.tmp.name)/"TF2"
        self.b=Path(self.tmp.name)/"TF1"
        (self.a/"psx").mkdir(parents=True)
        (self.b/"psx").mkdir(parents=True)
    def tearDown(self):self.tmp.cleanup()
    def add(self,name,data=b"fake rom"):
        p=self.a/"psx"/name;p.write_bytes(data);return p
    def game(self):return inventory(self.a/"psx","psx")
    def run_transfer(self,**kw):
        return transfer(self.a,self.b,"psx",self.game(),move=kw.pop("move",True),reserve=0,**kw)
    def test_single_move(self):
        p=self.add("Game.chd")
        save=self.add("Game.srm",b"save")
        self.assertEqual(self.run_transfer(),8)
        self.assertFalse(p.exists())
        self.assertEqual((self.b/"psx"/p.name).read_bytes(),b"fake rom")
        self.assertEqual(save.read_bytes(),b"save")
    def test_copy(self):
        p=self.add("Game.chd")
        self.run_transfer(move=False)
        self.assertTrue(p.exists())
    def test_multidisc(self):
        self.add("Saga (Disc 1).chd");self.add("Saga (Disc 2).chd")
        self.add("Saga.m3u",b"Saga (Disc 1).chd\nSaga (Disc 2).chd\n")
        g=self.game();self.assertEqual(len(g),1);self.assertEqual(len(g[0].files),3)
        self.run_transfer();self.assertEqual(len(list((self.b/"psx").iterdir())),3)
    def test_cue_associations(self):
        self.add("Game.cue",b'FILE "track 1.bin" BINARY\n')
        self.add("track 1.bin")
        self.assertEqual(len(self.game()[0].files),2)
    def test_invalid_descriptor(self):
        self.add("Bad.m3u",b"../other.chd\n")
        self.add("Missing.cue",b'FILE "not here.bin" BINARY')
        self.assertEqual(self.game(),[])
    def test_disk_space(self):
        p=self.add("Game.chd")
        with self.assertRaisesRegex(ValueError,"insuficiente"):self.run_transfer(free_bytes=1)
        self.assertTrue(p.exists());self.assertFalse((self.b/"psx"/p.name).exists())
    def test_identical_duplicate(self):
        p=self.add("Game.chd")
        (self.b/"psx"/p.name).write_bytes(p.read_bytes())
        self.run_transfer()
        self.assertFalse(p.exists())
    def test_conflict(self):
        p=self.add("Game.chd")
        q=self.b/"psx"/p.name;q.write_bytes(b"other")
        with self.assertRaisesRegex(ValueError,"Conflito"):self.run_transfer()
        self.assertTrue(p.exists());self.assertEqual(q.read_bytes(),b"other")
    def test_partial_failure_keeps_all_sources(self):
        p=self.add("A.chd");q=self.add("B.chd")
        original=copy_verified
        def crash(a,b,h,progress):
            if a.name=="B.chd":raise IOError("simulated")
            return original(a,b,h,progress)
        with patch("corvino_transfer.copy_verified",side_effect=crash):
            with self.assertRaises(IOError):self.run_transfer()
        self.assertTrue(p.exists() and q.exists())
    def test_recheck_after_readonly(self):
        p=self.add("A.chd")
        @contextmanager
        def rw():
            yield
            (self.b/"psx"/p.name).write_bytes(b"corrupted")
        with self.assertRaisesRegex(IOError,"verificacao final"):
            self.run_transfer(writable=rw)
        self.assertTrue(p.exists())
    def test_symlink_not_listed(self):
        p=self.add("real")
        (self.a/"psx"/"fake.chd").symlink_to(p)
        self.assertEqual(self.game(),[])
    def test_ui_selection_and_move(self):
        self.add("A.chd");self.add("B.chd")
        class FakeScreen:
            w=54;h=25
            def __init__(self):self.frames=[]
            def show(self,s):self.frames.append(s)
        class FakeJoy:
            def __init__(self):self.keys=iter(["A","A","DOWN","A","X","DOWN","A","A","A","B"])
            def read(self):return next(self.keys)
        screen=FakeScreen()
        app(screen,FakeJoy(),(self.a,self.b),lambda:None,nullcontext,lambda:None,0)
        self.assertTrue((self.b/"psx"/"A.chd").exists())
        self.assertTrue((self.b/"psx"/"B.chd").exists())
        self.assertTrue(any("SHA-256 OK" in f for f in screen.frames))
    def test_cancel_ui_no_changes(self):
        p=self.add("A.chd")
        class FakeScreen:
            w=54;h=25
            def show(self,s):pass
        class FakeJoy:
            def __init__(self):self.keys=iter(["A","A","X","DOWN","A","B","B"])
            def read(self):return next(self.keys)
        app(FakeScreen(),FakeJoy(),(self.a,self.b),lambda:None,nullcontext,lambda:None,0)
        self.assertTrue(p.exists())
        self.assertEqual(list((self.b/"psx").iterdir()),[])
if __name__=="__main__":unittest.main(verbosity=2)
