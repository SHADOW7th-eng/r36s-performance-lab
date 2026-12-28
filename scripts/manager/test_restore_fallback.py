#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Mock FUSE rename rejection; all filesystem data is synthetic, no hardware mounts."""
import os
# Windows adapter only for import: fixture sync is already intentionally no-op.
if not hasattr(os,"sync"):os.sync=lambda:None
from pathlib import Path
import json, tempfile, unittest
from unittest.mock import patch
import corvino_delete as cd
import corvino_transfer as ct
import manager_backend as mb

def fuse_rename(a,b):
    if b.parent.name=="files":
        if b.exists():raise FileExistsError(b)
        os.rename(a,b)
    else:raise cd.RenameUnsupported("mock FUSE RENAME_NOREPLACE unsupported")

class RestoreFallback(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="corvino-restore-fallback-")
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.tf1=self.root/"TF1";self.tf2=self.root/"TF2"
        for card in (self.tf1,self.tf2):(card/"psx").mkdir(parents=True)
        (self.tf2/"ports"/"Corvino"/"logs").mkdir(parents=True)
        self.folder=self.tf1/"psx";self.original={"Adventure (Disc 1).chd":b"A"*8193,"Adventure (Disc 2).chd":b"B"*4097}
        for n,b in self.original.items():(self.folder/n).write_bytes(b)
        (self.folder/"Adventure.srm").write_bytes(b"save")
        for n in ("validate_mounts","tf1_write"):
            q=patch.object(ct,n,side_effect=AssertionError("hardware access forbidden"));q.start();self.addCleanup(q.stop)
        q=patch.object(cd,"_rename",side_effect=fuse_rename);q.start();self.addCleanup(q.stop)
        # Windows has no POSIX dir_fd unlink; fixture-only, no hardware access.
        if os.name=="nt":
            q=patch.object(cd,"_unlink",side_effect=lambda p:p.unlink());q.start();self.addCleanup(q.stop)
        self.b=mb.Backend.fixture(self.root);self.d=self.b.delete
        plan=self.b.delete.preview("TF1","psx",self.d.inventory("TF1","psx"),"trash")
        self.tx=self.d.commit(plan,plan.token)["transaction"];self.staged=self.tf1/cd.STAGE/self.tx/"files"
    def state(self):return json.loads((self.staged.parent/"manifest.json").read_text(encoding="ascii"))["state"]
    def check_original(self,root):
        for n,b in self.original.items():self.assertEqual((root/n).read_bytes(),b)
    def plan(self):return self.d.preview_restore("TF1",self.tx)
    def run_backend(self,p):
        task=mb.Task(lambda t:self.b.execute_restore(p,t));task.thread.join(15)
        self.assertFalse(task.thread.is_alive());return task.poll()
    def test_success_manager_entry_point(self):
        p=self.plan();r=self.run_backend(p);self.assertFalse(r.error,r.error)
        self.check_original(self.folder);self.assertFalse(self.staged.exists());self.assertEqual(self.state(),"restored")
        self.assertEqual((self.folder/"Adventure.srm").read_bytes(),b"save")
        self.assertFalse(self.b.guard.writing)
        log=next(self.b.logdir.glob("delete-restore-*.jsonl")).read_text()
        self.assertLess(log.index("ALL_RESTORED_VERIFIED"),log.index("TRASH_REMOVE_BEGIN"))
    def test_conflict_during_copy_preserves_all_trash(self):
        p=self.plan()
        def progress(msg):
            if msg=="Copiando da lixeira Adventure (Disc 2).chd":
                (self.folder/"Adventure (Disc 2).chd").write_bytes(b"intruder")
        with self.assertRaises(cd.UnsafeDelete):self.d.restore(p,p.token,progress)
        self.check_original(self.staged);self.assertEqual(self.state(),"trash")
        self.assertFalse((self.folder/"Adventure (Disc 1).chd").exists())
        self.assertEqual((self.folder/"Adventure (Disc 2).chd").read_bytes(),b"intruder")
    def test_copy_error_rolls_back_and_keeps_originals(self):
        p=self.plan();old=self.d._restore_content_check
        def fail(path,e,identity=None,progress=lambda _:None):
            if path.name.endswith("(Disc 2).chd"):raise OSError("simulated verification error")
            return old(path,e,identity,progress)
        with patch.object(self.d,"_restore_content_check",side_effect=fail):
            with self.assertRaises(OSError):self.d.restore(p,p.token)
        self.check_original(self.staged);self.assertEqual(self.state(),"trash")
        self.assertTrue(all(not (self.folder/n).exists() for n in self.original))
    def test_cleanup_error_never_rolls_back_verified_destination(self):
        p=self.plan();old=cd._unlink
        def fail(path):
            if path.parent==self.staged and path.name.endswith("(Disc 2).chd"):raise OSError("simulated cut")
            return old(path)
        with patch.object(cd,"_unlink",side_effect=fail):
            with self.assertRaises(OSError):self.d.restore(p,p.token)
        self.check_original(self.folder);self.assertEqual(self.state(),"restored_cleanup_pending")
        self.assertTrue((self.staged/"Adventure (Disc 2).chd").exists())
    def test_insufficient_space_preserves_trash(self):
        p=self.plan()
        with patch.object(cd.shutil,"disk_usage",return_value=type("D",(),{"free":0})()):
            with self.assertRaises(cd.UnsafeDelete):self.d.restore(p,p.token)
        self.check_original(self.staged);self.assertEqual(self.state(),"trash")
    def test_bad_token_no_copy(self):
        p=self.plan()
        with self.assertRaises(cd.UnsafeDelete):self.d.restore(p,"wrong")
        self.check_original(self.staged);self.assertTrue(all(not (self.folder/n).exists() for n in self.original))
if __name__=="__main__":unittest.main(verbosity=2)
