#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
import unittest,tempfile,subprocess,sys
from pathlib import Path
from unittest.mock import patch
import focus_candidate as f
class Fake:
    def __init__(self):
        self.calls=[];self.marked=False;self.ready=True;self.active=True;self.rc=0;self.stopped=True
        self.data={"front":{"fragment":"/mock/frontend","sha256":"abc"},"game":{"path":"/roms/ports/Trusted Game.sh","sha256":"def"}}
    def state(self):return self.data
    def stoppost_ready(self):return self.ready
    def preflight(self,p):return self.data
    def mark(self):self.marked=True;self.calls.append("mark")
    def marker(self):return self.marked
    def stop_front(self):self.calls.append("stop");self.active=False
    def front_stopped(self):return self.stopped
    def game(self,p):return self.data["game"]
    def launch(self,p):self.calls.append("game");return self.rc
    def identity(self,active):return self.data["front"]
    def start_front(self):self.calls.append("restore");self.active=True
    def clear_marker(self):self.marked=False;self.calls.append("cleared")
    def cleanup(self):self.calls.append("cleanup")
class Test(unittest.TestCase):
    def test_default_preflight_only(self):
        with patch.object(f,"preflight",return_value={}) as r,patch.object(f,"begin") as b:
            self.assertEqual(f.main(["--launcher","/roms/ports/Test.sh"]),0);r.assert_called_once();b.assert_not_called()
    def test_wrong_confirmation(self):
        with patch.object(f,"begin") as b:self.assertEqual(f.main(["--launcher","/roms/ports/Test.sh","--run"]),1);b.assert_not_called()
    def test_all_real_cli_modes_blocked(self):
        args=[
            ["--run","--launcher","/roms/ports/Game.sh","--confirm",f.TOKEN,"--sha256","a"*64],
            ["--recover","--confirm",f.TOKEN],
            ["--internal-worker"],["--internal-restore"]]
        with patch.object(f,"begin") as b,patch.object(f,"recover") as r,patch.object(f,"worker") as w,patch.object(f,"preflight") as pre:
            for argv in args:self.assertEqual(f.main(argv),1)
            b.assert_not_called();r.assert_not_called();w.assert_not_called();pre.assert_not_called()
        for argv in args:
            x=subprocess.run([sys.executable,str(Path(f.__file__).resolve())]+argv,capture_output=True,text=True)
            self.assertEqual(x.returncode,1);self.assertIn("Real mode disabled",x.stderr)
    def test_wrong_environment(self):
        with patch.object(f,"preflight",side_effect=f.Stop("Wrong card")):
            self.assertEqual(f.main(["--launcher","/roms/ports/Test.sh"]),1)
    def test_success_and_restore(self):
        a=Fake();self.assertEqual(f.worker(a),0);self.assertEqual(a.calls,["mark","stop","game"])
        f.recover(a);self.assertEqual(a.calls,["mark","stop","game","restore","cleared","cleanup"])
    def test_failed_game_restores(self):
        a=Fake();a.rc=134;self.assertEqual(f.worker(a),134);f.recover(a);self.assertTrue(a.active)
    def test_signal_simulated_restore(self):
        a=Fake()
        def killed(p):raise KeyboardInterrupt
        a.launch=killed
        with self.assertRaises(KeyboardInterrupt):f.worker(a)
        f.recover(a);self.assertTrue(a.active)
    def test_hook_missing_does_not_stop(self):
        a=Fake();a.ready=False
        with self.assertRaises(f.Stop):f.worker(a)
        self.assertEqual(a.calls,[])
    def test_front_refuses_to_stop(self):
        a=Fake();a.stopped=False
        with self.assertRaises(f.Stop):f.worker(a)
        self.assertNotIn("game",a.calls);f.recover(a);self.assertTrue(a.active)
    def test_recovery_identity_changed(self):
        a=Fake();a.marked=True;a.identity=lambda active:{"bad":True}
        with self.assertRaises(f.Stop):f.recover(a)
        self.assertTrue(a.marked);self.assertNotIn("restore",a.calls)
    def test_recovery_without_marker_no_start(self):
        a=Fake();f.recover(a);self.assertEqual(a.calls,["cleanup"])
    def test_game_path_stale(self):
        a=Fake();a.game=lambda x:{"path":"changed"}
        with self.assertRaises(f.Stop):f.worker(a)
        self.assertNotIn("game",a.calls);f.recover(a)
    def test_real_game_command_normal_user(self):
        with patch("subprocess.run") as run:
            run.return_value.returncode=0
            self.assertEqual(f.Real().launch("/roms/ports/Trusted Game.sh"),0)
            args=run.call_args.args[0]
            self.assertEqual(args[:4],["runuser","-u","ark","--"])
            self.assertEqual(args[-2:],["/bin/bash","/roms/ports/Trusted Game.sh"])
    def test_transient_unit_command_mock(self):
        with tempfile.TemporaryDirectory() as t,patch.object(f,"RUN",Path(t)/"run"),patch("os.geteuid",return_value=0),patch.object(f,"preflight",return_value=Fake().data),patch.object(f,"show",return_value={"LoadState":"not-found"}),patch("subprocess.run") as run:
            f.begin("/roms/ports/Trusted Game.sh","def")
            cmd=run.call_args.args[0]
            self.assertEqual(cmd[:3],["systemd-run","--collect","--unit="+f.UNIT])
            self.assertTrue(any(x.startswith("--property=ExecStopPost=") and x.endswith("--internal-restore") for x in cmd))
            self.assertIn("--property=KillMode=control-group",cmd)
            self.assertEqual((f.RUN/"state.json").exists(),True)
    def test_restore_failure_preserves_marker(self):
        a=Fake();a.marked=True
        def fail():raise OSError("mock restore failure")
        a.start_front=fail
        with self.assertRaises(OSError):f.recover(a)
        self.assertTrue(a.marked);self.assertNotIn("cleanup",a.calls)
if __name__=="__main__":unittest.main(verbosity=2)
