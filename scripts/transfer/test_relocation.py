# Copyright (c) 2026 Shadow (SHADOW7th-eng)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
import unittest,tempfile
from pathlib import Path
from contextlib import nullcontext
from minetest_relocation import *
class TestRelocation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.a=Path(self.tmp.name)/"TF2"
        self.b=Path(self.tmp.name)/"TF1"
        self.b.mkdir()
        self.base=self.a/"ports"/"minetest"
        for n in ASSETS:
            d=self.base/n;d.mkdir(parents=True)
            (d/("luanti" if n=="bin" else "sample")).write_bytes(b"fake")
        (self.base/"worlds").mkdir()
        (self.base/"worlds"/"save").write_bytes(b"save")
        (self.base/"minetest.conf").write_text("viewing_range = 32")
        (self.a/"ports"/"Corvino").mkdir()
        self.launch=self.a/"ports"/"Minetest.sh"
        self.launch.write_text("# CORVINO: native input init\n")
    def tearDown(self):self.tmp.cleanup()
    def copy(self,**kw):
        return transfer_assets(self.a,self.b,nullcontext,lambda:None,lambda:None,reserve=0,**kw)
    def test_copy_no_delete(self):
        m=self.copy()
        self.assertEqual(len(m),7)
        self.assertTrue((self.base/"bin"/"luanti").exists())
        verify_tree(self.b/"corvino-data"/"minetest",m)
    def test_space_guard(self):
        with self.assertRaisesRegex(ValueError,"insuficiente"):self.copy(free_bytes=1)
        self.assertTrue((self.base/"bin"/"luanti").exists())
    def test_destination_conflict(self):
        self.copy()
        (self.b/"corvino-data"/"minetest"/"bin"/"luanti").write_bytes(b"bad")
        with self.assertRaises(IOError):self.copy()
        self.assertTrue((self.base/"bin"/"luanti").exists())
    def test_commit_preserves_world(self):
        m=self.copy()
        def fake_install(launcher,backup,manifest):
            verify_tree(self.b/"corvino-data"/"minetest",manifest)
            self.assertTrue(backup.exists())
            launcher.write_text("# wrapper")
        commit_relocation(self.a,m,fake_install,lambda:None)
        self.assertEqual((self.base/"worlds"/"save").read_bytes(),b"save")
        self.assertTrue((self.base/"minetest.conf").exists())
        self.assertFalse((self.base/"bin"/"luanti").exists())
        self.assertEqual(self.launch.read_text(),"# wrapper")
    def test_failed_mount_rolls_back(self):
        m=self.copy()
        old=self.launch.read_bytes()
        def bad(*args):raise IOError("simulated mount fail")
        with self.assertRaises(IOError):
            commit_relocation(self.a,m,bad,lambda:None)
        self.assertEqual(self.launch.read_bytes(),old)
        self.assertTrue((self.base/"bin"/"luanti").exists())
        self.assertEqual((self.base/"worlds"/"save").read_bytes(),b"save")
        verify_tree(self.b/"corvino-data"/"minetest",m)
    def test_shell_syntax(self):
        for s in (HELPER,WRAPPER):
            subprocess.run(["bash","-n"],input=s,text=True,check=True)
if __name__=="__main__":unittest.main()
