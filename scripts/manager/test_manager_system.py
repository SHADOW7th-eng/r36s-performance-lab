#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
import hashlib,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
if not hasattr(os,"sync"):os.sync=lambda:None
import manager_backend as mb
import manager_system as ms
import corvino_transfer as ct
class SystemTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="corvino-system-fixture-");self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.tf1=self.base/"TF1";self.tf2=self.base/"TF2";self.tf1.mkdir()
        self.logs=self.tf2/"ports"/"Corvino"/"logs";self.logs.mkdir(parents=True);self.sys=self.base/"fake-system";self.sys.mkdir()
        for n in ("validate_mounts","tf1_write"):
            p=patch.object(ct,n,side_effect=AssertionError("hardware prohibited"));p.start();self.addCleanup(p.stop)
        self.b=mb.Backend.fixture(self.base);self.s=ms.SystemTools.fixture(self.b,self.sys)
        self.log=self.logs/"focus-test.log";self.log.write_bytes(b"line 1\nSTOP: ES ainda ativo\n\x1b[31mred\n")
    def task(self,fn,ok=True):
        t=mb.Task(fn);t.thread.join(10);self.assertFalse(t.thread.is_alive());r=t.poll()
        if ok:self.assertFalse(r.error,r.error);return r.value
        self.assertTrue(r.error);return r.error
    def file(self,rel,data):
        p=self.sys/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return p
    def infos(self):return self.task(self.s.logs)
    def preview(self):return self.task(lambda t:self.s.preview_export(self.infos(),t))
    def test_diagnostics_read_only(self):
        self.file("proc/meminfo",b"MemTotal: 959336 kB\nMemAvailable: 191532 kB\nSwapTotal: 393212 kB\nSwapFree: 391932 kB\n")
        self.file("proc/swaps",b"Filename Type Size Used Priority\n/dev/zram0 partition 393212 1280 100\n")
        self.file("sys/block/zram0/disksize",b"402653184\n")
        self.file("proc/vmstat",b"oom_kill 2\n")
        self.file("sys/class/thermal/thermal_zone0/type",b"cpu\n");self.file("sys/class/thermal/thermal_zone0/temp",b"55000\n")
        d=self.task(self.s.diagnostics);rows=dict(d.rows)
        self.assertEqual(rows["Temp cpu"],"55.0 C");self.assertEqual(rows["ZRAM capacidade"],"384.0 MiB")
        self.assertEqual(rows["OOM desde boot"],"2");self.assertIn("STOP",d.focus_status)
        self.assertIn("TF1 livre",rows);self.assertFalse((self.logs/"exports").exists())
    def test_focus_installed_not_active(self):
        self.file("usr/local/share/corvino-auto-focus/launch.sh",b"# CORVINO_TELEMETRY_V1\n# CORVINO_WAIT_ES_V2\n")
        entries=[]
        for n in ("AltSDL","n64","dreamcast","ppsspp"):
            rel="usr/local/bin/"+n+".sh";data=n.encode();self.file(rel,data);entries.append(hashlib.sha256(data).hexdigest()+"  /"+rel)
        self.file("usr/local/share/corvino-auto-focus/installed.sha256",("\n".join(entries)+"\n").encode())
        d=self.task(self.s.diagnostics);self.assertIn("Instalado V2",d.focus_status);self.assertIn("nao confirmado",d.focus_status)
        self.file("usr/local/bin/n64.sh",b"changed")
        self.assertIn("nao conferem",self.task(self.s.diagnostics).focus_status)
    def test_inactive_missing_data(self):
        d=self.task(self.s.diagnostics);self.assertEqual(dict(d.rows)["ZRAM swap"],"Indisponivel")
    def test_view_sanitized(self):
        v=self.task(lambda t:self.s.read_log(self.infos()[0],t))
        self.assertNotIn("\x1b"," ".join(v.lines));self.assertIn("?[31mred",v.lines);self.assertEqual(v.sha256,hashlib.sha256(self.log.read_bytes()).hexdigest())
    def test_log_whitelist(self):
        (self.logs/"password.txt").write_text("no")
        (self.logs/"manager-x.sh").write_text("no")
        self.assertEqual([x.name for x in self.infos()],[self.log.name])
    def test_export_exact_verified_bytes(self):
        p=self.preview();r=self.task(lambda t:self.s.export(p,p.token,t));q=Path(r["written"][0])
        self.assertEqual(q.read_bytes(),self.log.read_bytes());self.assertEqual(q.parent.parent,self.logs/"exports")
        self.assertTrue(self.log.exists());self.task(lambda t:self.s.export(p,p.token,t),False)
    def test_stale_log_rejected(self):
        p=self.preview();self.log.write_bytes(b"changed")
        self.task(lambda t:self.s.export(p,p.token,t),False);self.assertFalse((self.logs/"exports").exists())
    def test_wrong_token_no_write(self):
        p=self.preview();self.task(lambda t:self.s.export(p,"incorrect",t),False);self.assertFalse((self.logs/"exports").exists())
    def test_destination_no_overwrite(self):
        p=self.preview();dest=self.logs/"exports"/p.id;dest.mkdir(parents=True);(dest/self.log.name).write_bytes(b"existing")
        self.task(lambda t:self.s.export(p,p.token,t),False);self.assertEqual((dest/self.log.name).read_bytes(),b"existing")
    def test_binary_rejected(self):
        self.log.write_bytes(b"binary\x00")
        self.task(lambda t:self.s.read_log(self.infos()[0],t),False)
        self.task(lambda t:self.s.preview_export(self.infos(),t),False)
    def test_path_traversal_rejected(self):
        x=ms.LogInfo("../focus-test.log",0,0)
        self.task(lambda t:self.s.read_log(x,t),False)
    def test_inbox_import_fixed_text(self):
        inbox=self.logs/"inbox";inbox.mkdir();(inbox/"support.txt").write_bytes(b"hello")
        (inbox/"run.sh").write_bytes(b"ignored")
        items=self.task(lambda t:self.s.logs(t,"inbox"));self.assertEqual([x.name for x in items],["support.txt"])
        p=self.task(lambda t:self.s.preview_import(items,t));r=self.task(lambda t:self.s.import_logs(p,p.token,t))
        q=Path(r["written"][0]);self.assertEqual(q.parent,self.logs);self.assertTrue(q.name.startswith("imported-"));self.assertEqual(q.read_bytes(),b"hello")
        self.assertTrue((inbox/"support.txt").exists())
        self.assertIn(q.name,[x.name for x in self.infos()])
    def test_view_bounded(self):
        self.log.write_text("x"*1000+"\n"+"line\n"*400)
        v=self.task(lambda t:self.s.read_log(self.infos()[0],t));self.assertTrue(v.truncated);self.assertLessEqual(len(v.lines),300)
if __name__=="__main__":unittest.main(verbosity=2)
