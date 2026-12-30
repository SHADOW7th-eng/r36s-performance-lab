# Copyright (c) 2026 Shadow (ShadCorvino) · Corvino Lab · MIT
import contextlib
import io
import json
import unittest
from unittest.mock import patch
from dualsd_audit import audit, main, parse_mountinfo, Live

BASE = """21 1 179:3 / /mnt/corvino-tf1 ro,nosuid - exfat /dev/mmcblk1p3 ro,uid=1002,gid=1002
22 1 179:9 / /roms rw,nosuid - vfat /dev/mmcblk2p1 rw,uid=1002,gid=1002
"""
class Fixture:
    def __init__(self, text=BASE):
        self.text=text
        self.active=True
        self.blocks={"/dev/mmcblk1p3":("179:3","3","mmcblk1"),"/dev/mmcblk2p1":("179:9","1","mmcblk2")}
        self.dirs={"/mnt/corvino-tf1":(1002,1002,"179:3"),"/roms":(1002,1002,"179:9")}
    def mounts(self): return parse_mountinfo(self.text)
    def block(self, source): return self.blocks[source]
    def directory(self, path): return self.dirs[path]
    def service(self): return self.active

class AuditTests(unittest.TestCase):
    def test_normal(self): self.assertEqual(audit(Fixture())["status"],"PROFILE_MATCH")
    def test_main(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(main(["--json"], Fixture()),0)
        self.assertEqual(json.loads(out.getvalue())["status"],"PROFILE_MATCH")
    def test_fuse(self):
        f=Fixture(BASE.replace("179:3","0:31").replace("exfat /dev","fuseblk /dev"))
        f.dirs["/mnt/corvino-tf1"]=(1002,1002,"0:31")
        r=audit(f)
        self.assertEqual(r["status"],"PROFILE_MATCH")
        self.assertTrue(r["notices"])
    def stop(self, f): self.assertEqual(audit(f)["status"],"STOP")
    def test_wrong_source(self): self.stop(Fixture(BASE.replace("/dev/mmcblk2p1","/dev/mmcblk0p1")))
    def test_wrong_partition(self):
        f=Fixture(); f.blocks["/dev/mmcblk1p3"]=("179:3","2","mmcblk1"); self.stop(f)
    def test_wrong_parent(self):
        f=Fixture(); f.blocks["/dev/mmcblk1p3"]=("179:3","3","mmcblk0"); self.stop(f)
    def test_missing_block(self):
        f=Fixture()
        with patch.object(f,"block",side_effect=FileNotFoundError): self.stop(f)
    def test_wrong_mount_dev(self): self.stop(Fixture(BASE.replace("179:9","179:10")))
    def test_wrong_mode(self): self.stop(Fixture(BASE.replace("ro,nosuid","rw,nosuid")))
    def test_wrong_backing_mode(self): self.stop(Fixture(BASE.replace("ro,uid=", "rw,uid=")))
    def test_root_owned(self):
        f=Fixture(); f.dirs["/roms"]=(0,0,"179:9"); self.stop(f)
    def test_bad_gid(self): self.stop(Fixture(BASE.replace("gid=1002","gid=0")))
    def test_missing_uid_tf2(self):
        f=Fixture(BASE.replace("rw,uid=1002,gid=1002","rw,gid=1002")); self.stop(f)
    def test_wrong_fs(self): self.stop(Fixture(BASE.replace("vfat","ext4")))
    def test_absent_mount(self): self.stop(Fixture(BASE.splitlines()[0]))
    def test_stacked(self): self.stop(Fixture(BASE+BASE.splitlines()[0]+"\n"))
    def test_alternate_same_source(self): self.stop(Fixture(BASE+"23 1 0:32 / /alt ro - fuseblk /dev/mmcblk1p3 ro\n"))
    def test_alternate_alias_same_dev(self): self.stop(Fixture(BASE+"23 1 179:3 / /alt ro - exfat /dev/alias ro\n"))
    def test_nested(self): self.stop(Fixture(BASE+"23 1 0:32 / /roms/psx rw - tmpfs tmpfs rw\n"))
    def test_bind_root(self): self.stop(Fixture(BASE.replace("179:3 / /mnt","179:3 /psx /mnt")))
    def test_service(self):
        f=Fixture(); f.active=False; self.stop(f)
    def test_service_timeout(self):
        import subprocess
        f=Fixture()
        with patch.object(f,"service",side_effect=subprocess.TimeoutExpired("fixed",5)): self.stop(f)
    def test_malformed_mountinfo(self): self.stop(Fixture("bogus"))
    def test_symlink_directory(self):
        f=Fixture()
        with patch.object(f,"directory",side_effect=ValueError): self.stop(f)
    def test_refuse_unknown_arguments(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            main(["--repair","--source","/dev/sda"],Fixture())
        self.assertEqual(e.exception.code,2)
    def test_mountinfo_escape(self):
        m=parse_mountinfo(r"23 1 179:3 / /some\040path ro - exfat /dev/mmcblk1p3 ro")[0]
        self.assertEqual(m["target"],"/some path")
    def test_live_service_only_fixed_read_command(self):
        from subprocess import CompletedProcess
        with patch("dualsd_audit.subprocess.run",return_value=CompletedProcess([],0,"active\n","")) as run:
            self.assertTrue(Live().service())
            self.assertEqual(run.call_args.args[0],["/bin/systemctl","is-active","corvino-dualsd.service"])

if __name__=="__main__": unittest.main()
