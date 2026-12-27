# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
from contextlib import contextmanager, nullcontext
from pathlib import Path
import tempfile
import unittest
import corvino_transfer as c

class Reverse(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.a=Path(self.temp.name)/'TF2'
        self.b=Path(self.temp.name)/'TF1'
        for p in (self.a,self.b):
            (p/'n64').mkdir(parents=True)
        self.src=self.b/'n64'/'Demo.z64'
        self.src.write_bytes(b'synthetic data')
        self.save=self.b/'n64'/'Demo.srm'
        self.save.write_bytes(b'synthetic save')
        self.dst=self.a/'n64'/'Demo.z64'
        self.audit=[]
        self.events=[]
    def tearDown(self): self.temp.cleanup()
    def run_reverse(self,move,writer,**kw):
        return c.transfer(self.b,self.a,'n64',c.inventory(self.b/'n64','n64'),
                          move=move,source_writable=writer,reserve=0,audit=self.audit.append,**kw)
    def test_copy_does_not_remount_source(self):
        @contextmanager
        def forbidden():
            self.fail('COPY must not make TF1 writable')
            yield
        self.run_reverse(False,forbidden)
        self.assertEqual(self.src.read_bytes(),self.dst.read_bytes())
        self.assertTrue(self.save.exists())
    def test_move_remount_only_after_verified(self):
        @contextmanager
        def source_mount():
            self.assertTrue(any(x.startswith('DEST_VERIFIED') for x in self.audit))
            self.assertEqual(self.src.read_bytes(),self.dst.read_bytes())
            self.events.append('rw')
            try: yield
            finally: self.events.append('ro')
        self.run_reverse(True,source_mount)
        self.assertFalse(self.src.exists())
        self.assertEqual(self.events,['rw','ro'])
        self.assertEqual(self.dst.read_bytes(),b'synthetic data')
        self.assertEqual(self.save.read_bytes(),b'synthetic save')
    def test_reverse_mount_failure_keeps_source(self):
        @contextmanager
        def denied():
            raise OSError('TF1 mount rejected')
            yield
        with self.assertRaises(OSError): self.run_reverse(True,denied)
        self.assertTrue(self.src.exists())
        self.assertEqual(self.src.read_bytes(),self.dst.read_bytes())
    def test_reverse_corruption_before_delete_keeps_source(self):
        @contextmanager
        def corrupt():
            self.dst.write_bytes(b'bad')
            try: yield
            finally: self.events.append('ro')
        with self.assertRaisesRegex(IOError,'antes de remover'):
            self.run_reverse(True,corrupt)
        self.assertTrue(self.src.exists())
        self.assertEqual(self.events,['ro'])
    def test_reverse_insufficient_space_does_not_remount(self):
        @contextmanager
        def forbidden():
            self.fail('insufficient space must not remount')
            yield
        with self.assertRaisesRegex(ValueError,'insuficiente'):
            self.run_reverse(True,forbidden,free_bytes=1)
        self.assertTrue(self.src.exists())
        self.assertFalse(self.dst.exists())
    def test_reverse_conflict_does_not_remount(self):
        self.dst.write_bytes(b'other')
        @contextmanager
        def forbidden():
            self.fail('conflict must not remount')
            yield
        with self.assertRaisesRegex(ValueError,'Conflito'):
            self.run_reverse(True,forbidden)
        self.assertTrue(self.src.exists())
        self.assertEqual(self.dst.read_bytes(),b'other')
    def test_reverse_ui_copy(self):
        class Screen:
            h=25; w=54
            def __init__(self):self.frames=[]
            def show(self,x):self.frames.append(x)
        class Joy:
            def __init__(self):self.keys=iter(['DOWN','A','A','A','X','A','A','A','B','B'])
            def read(self): return next(self.keys)
        @contextmanager
        def forbidden():
            self.fail('reverse copy must not mount TF1 RW')
            yield
        screen=Screen()
        c.bidirectional_app(screen,Joy(),(self.a,self.b),lambda:None,forbidden,lambda:None,0,self.audit.append)
        self.assertTrue(self.src.exists() and self.dst.exists())
        self.assertTrue(any('TF1 > TF2' in x for x in screen.frames))
        self.assertTrue(any('SHA-256 OK' in x for x in screen.frames))
    def test_forward_after_direction_picker(self):
        self.src.unlink()
        self.dst.write_bytes(b'forward')
        class Screen:
            h=25; w=54
            def show(self,x):pass
        class Joy:
            def __init__(self):self.keys=iter(['A','A','A','X','A','A','A','B','B'])
            def read(self):return next(self.keys)
        c.bidirectional_app(Screen(),Joy(),(self.a,self.b),lambda:None,nullcontext,lambda:None,0,self.audit.append)
        self.assertEqual(self.src.read_bytes(),self.dst.read_bytes())
if __name__=='__main__':unittest.main()
