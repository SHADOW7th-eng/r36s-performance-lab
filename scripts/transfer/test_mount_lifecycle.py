# Copyright (c) 2026 Shadow (SHADOW7th-eng)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
import unittest
from unittest.mock import patch
from contextlib import ExitStack
from pathlib import Path
import subprocess
import tempfile
import corvino_transfer as c
class MountTest(unittest.TestCase):
    def simulated(self,probe_error=False,mount_error=False,busy=False,targets=None):
        events=[]; state={"mode":"ro","source":"/dev/mmcblk1p3"}
        def run(args,check=True):
            if args[0]=="umount":
                events.append("umount:"+state["mode"])
                if busy:raise subprocess.CalledProcessError(32,args)
                state.update(mode=None,source=None)
            elif args[0]=="mount":
                mode=args[4].split(",")[0]
                events.append("mount:"+mode)
                if mode=="rw" and mount_error:raise subprocess.CalledProcessError(32,args)
                state.update(mode=mode,source="/dev/mmcblk1p3")
            return None
        def probe():
            events.append("probe")
            if probe_error:raise OSError(5,"Input/output")
        stack=ExitStack()
        stack.enter_context(patch.object(c,"validate_mounts",lambda:None))
        stack.enter_context(patch.object(c,"mounted_source",lambda p:state["source"]))
        stack.enter_context(patch.object(c,"mount_field",lambda p,f:state["mode"]))
        stack.enter_context(patch.object(c,"sync",lambda:events.append("sync")))
        stack.enter_context(patch.object(c,"write_probe",probe))
        stack.enter_context(patch.object(c.subprocess,"run",side_effect=run))
        stack.enter_context(patch.object(c.subprocess,"check_output",return_value=targets or str(c.TF1)+"\n"))
        return stack,state,events
    def test_fresh_mount_order(self):
        stack,state,events=self.simulated()
        with stack:
            with c.tf1_write():events.append("copy")
        self.assertEqual(events,["umount:ro","mount:rw","probe","copy","sync","umount:rw","mount:ro"])
        self.assertEqual(state["mode"],"ro")
    def test_probe_failure_restores_ro(self):
        stack,state,events=self.simulated(probe_error=True)
        with stack:
            with self.assertRaises(OSError):
                with c.tf1_write():self.fail("must not copy")
        self.assertEqual(state["mode"],"ro")
        self.assertIn("mount:ro",events)
    def test_mount_failure_restores_ro(self):
        stack,state,events=self.simulated(mount_error=True)
        with stack:
            with self.assertRaises(subprocess.CalledProcessError):
                with c.tf1_write():self.fail("must not copy")
        self.assertEqual(state["mode"],"ro")
    def test_busy_mount_preserved(self):
        stack,state,events=self.simulated(busy=True)
        with stack:
            with self.assertRaises(subprocess.CalledProcessError):
                with c.tf1_write():self.fail("must not copy")
        self.assertEqual(state["mode"],"ro")
        self.assertNotIn("mount:rw",events)
    def test_multiple_mounts_rejected(self):
        stack,state,events=self.simulated(targets=str(c.TF1)+"\n/other\n")
        with stack:
            with self.assertRaises(RuntimeError):
                with c.tf1_write():self.fail("must not copy")
        self.assertEqual(events,[])
    def test_select_exits_menu(self):
        class Screen:
            h=25;w=54
            def show(self,x):pass
        class Joy:
            def read(self):return "EXIT"
        with self.assertRaises(c.UserExit):
            c.pick(Screen(),Joy(),"test","",["A"])
if __name__=="__main__":unittest.main()
