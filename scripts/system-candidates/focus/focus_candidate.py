#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""NEW manual-focus candidate; default preflight only. No physical validation."""
import argparse, hashlib, json, os, pathlib, pwd, re, shutil, stat, subprocess, sys, time
P=pathlib.Path
FRONT="emulationstation.service"
UNIT="corvino-manual-focus-candidate.service"
RUN=P("/run/corvino-manual-focus-candidate")
ROOT=P("/roms")
TF1=P("/mnt/corvino-tf1")
USER="ark"
UID=GID=1002
TOKEN="TEST-MANUAL-FOCUS"
class Stop(RuntimeError):pass
def need(ok,msg):
    if not ok:raise Stop(msg)
def run(*a):return subprocess.check_output(a,text=True,stderr=subprocess.STDOUT,timeout=20).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def regular(p):
    s=p.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and p.resolve()==p.absolute(),"Unsafe file "+str(p));return s
def plain(p):
    need(p.is_dir() and not p.is_symlink() and p.resolve()==p.absolute(),"Unsafe directory "+str(p))
def show(unit):
    out=run("systemctl","show",unit)
    return dict(v.split("=",1) for v in out.splitlines() if "=" in v)
def board():
    b=P("/proc/device-tree/compatible").read_bytes().split(b"\0")
    need(b"rockchip,rk3326" in b,"Only RK3326 candidate")
def validate_cards():
    for p,src,opt in [(ROOT,"/dev/mmcblk2p1","rw"),(TF1,"/dev/mmcblk1p3","ro")]:
        plain(p)
        need(run("findmnt","-rn","-o","SOURCE","--mountpoint",str(p))==src,"Wrong card identity "+str(p))
        need(opt in run("findmnt","-rn","-o","OPTIONS","--mountpoint",str(p)).split(","),"Unexpected mount options")
        need(run("findmnt","-rn","-o","TARGET","-S",src)==str(p),"Multiple mounts")
    need(run("systemctl","is-active","corvino-dualsd.service")=="active","DualSD service unavailable")
def front_identity(active=True):
    d=show(FRONT)
    need(d.get("Id")==FRONT and d.get("LoadState")=="loaded","Exact frontend service not verified")
    need(d.get("NeedDaemonReload")=="no","Frontend config changed")
    f=P(d.get("FragmentPath",""));st=regular(f)
    need(st.st_uid==0 and not (stat.S_IMODE(st.st_mode)&0o022),"Untrusted frontend unit")
    need(f.name==FRONT and f.parent in (P("/etc/systemd/system"),P("/lib/systemd/system"),P("/usr/lib/systemd/system")),"Unexpected frontend unit location")
    need(not d.get("DropInPaths"),"Frontend has unreviewed drop-ins")
    need(d.get("KillMode")=="control-group","Frontend KillMode unsupported")
    for k in ("ConsistsOf","BoundBy","PropagatesStopTo","RequiredBy","RequisiteOf","OnFailure"):
        need(not d.get(k),"Frontend stop propagation not reviewed: "+k)
    need(not d.get("ExecStop") and not d.get("ExecStopPost"),"Frontend stop hooks not reviewed")
    if active:
        need(d.get("ActiveState")=="active" and d.get("SubState")=="running","Frontend not running")
        pid=int(d.get("MainPID","0"));need(pid>1,"No frontend MainPID")
        p=P("/proc")/str(pid)
        exe=(p/"exe").resolve()
        need(exe.name in ("emulationstation","emulationstation-dev"),"Frontend MainPID is not ES")
        need(p.stat().st_uid==UID,"Frontend not owned by ark")
        cg=d.get("ControlGroup","");need(cg and any(line.split(":")[-1].strip()==cg for line in (p/"cgroup").read_text().splitlines()),"Frontend cgroup mismatch")
    return {"fragment":str(f),"sha256":sha(f)}
def es_pids():
    out=[]
    for p in P("/proc").iterdir():
        if not p.name.isdigit():continue
        try:
            if (p/"comm").read_text().strip() in ("emulationstatio","emulationstation"):out.append(int(p.name))
        except OSError:pass
    return out
def validate_launcher(path):
    p=P(path)
    need(p.is_absolute() and p.parent==ROOT/"ports" and p.suffix==".sh" and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._()+-]{0,120}\.sh",p.name),"Choose a trusted existing game launcher directly in /roms/ports")
    need(not re.search(r"(?i)corvino|install|update|config|settings|tools|test|debug|hub",p.name),"Maintenance and Hub launchers not eligible")
    s=regular(p);need(0<s.st_size<=1024*1024 and s.st_uid==UID,"Invalid game launcher owner/size")
    need(p.stat().st_dev==ROOT.stat().st_dev,"Launcher on other filesystem")
    return {"path":str(p),"sha256":sha(p)}
def preflight(path):
    board();validate_cards()
    u=pwd.getpwnam(USER);need(u.pw_uid==UID and u.pw_gid==GID and u.pw_dir=="/home/ark","Unexpected normal user")
    for exe in ("systemd-run","systemctl","findmnt","runuser","python3","bash"):
        need(shutil.which(exe),"Missing tool: "+exe)
    need(not P("/usr/local/share/corvino-auto-focus").exists(),"Existing automatic Focus present; do not layer another implementation")
    f=front_identity()
    need(len(es_pids())==1,"Expected exactly one frontend process")
    return {"front":f,"game":validate_launcher(path)}
def runtime():
    plain(RUN);s=RUN.stat();need(s.st_uid==0 and stat.S_IMODE(s.st_mode)==0o700,"Untrusted runtime directory")
def read_state():
    runtime();p=RUN/"state.json";s=regular(p);need(s.st_uid==0 and s.st_size<8192,"Unsafe state")
    d=json.loads(p.read_text());need(set(d)=={"front","game"},"Unknown state");return d
def write_exclusive(p,b,mode=0o600):
    fd=os.open(str(p),os.O_CREAT|os.O_EXCL|os.O_WRONLY,mode)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def recover(api=None):
    api=api or Real()
    if not api.marker():
        api.cleanup();return
    state=api.state()
    need(api.identity(False)==state["front"],"Frontend identity changed; restore manually")
    api.start_front()
    need(api.identity(True)==state["front"],"Frontend restore not verified")
    api.clear_marker();api.cleanup()
    print("FRONTEND_RESTORED",flush=True)
def worker(api=None):
    api=api or Real()
    state=api.state()
    need(api.stoppost_ready(),"Recovery hook not verified")
    need(api.preflight(state["game"]["path"])==state,"Preflight changed")
    api.mark() # Durable intent before ever stopping frontend.
    api.stop_front()
    need(api.front_stopped(),"Frontend still active; game not launched")
    need(api.game(state["game"]["path"])==state["game"],"Launcher changed")
    rc=api.launch(state["game"]["path"])
    print("GAME_RC="+str(rc),flush=True)
    # Actual systemd ExecStopPost runs after worker/game cgroup terminates.
    return rc
class Real:
    def state(self):return read_state()
    def identity(self,active):return front_identity(active)
    def preflight(self,path):return preflight(path)
    def game(self,path):return validate_launcher(path)
    def marker(self):
        runtime();p=RUN/"restore-needed";return p.exists() and regular(p).st_uid==0 and p.read_bytes()==b"restore\n"
    def mark(self):runtime();write_exclusive(RUN/"restore-needed",b"restore\n")
    def clear_marker(self):(RUN/"restore-needed").unlink()
    def cleanup(self):
        runtime()
        names={p.name for p in RUN.iterdir()}
        need(names=={"focus_candidate.py","state.json"},"Unexpected runtime files; leave for inspection")
        for n in sorted(names):
            p=RUN/n;need(regular(p).st_uid==0,"Unsafe cleanup file");p.unlink()
        RUN.rmdir()
    def stoppost_ready(self):
        d=show(UNIT);x=d.get("ExecStopPost","")
        return str(RUN/"focus_candidate.py") in x and "--internal-restore" in x and d.get("KillMode")=="control-group"
    def stop_front(self):subprocess.run(["systemctl","stop",FRONT],check=True,timeout=30)
    def front_stopped(self):return show(FRONT).get("ActiveState")=="inactive" and not es_pids()
    def start_front(self):subprocess.run(["systemctl","start",FRONT],check=True,timeout=30)
    def launch(self,path):
        # Only the selected shell script, never a root game process.
        cmd=["runuser","-u",USER,"--","/usr/bin/env","-i","HOME=/home/ark","USER=ark","LOGNAME=ark","PATH=/usr/local/bin:/usr/bin:/bin","LANG=C.UTF-8","/bin/bash",path]
        return subprocess.run(cmd,cwd=str(ROOT/"ports")).returncode
def begin(path,expected):
    need(os.geteuid()==0,"Explicit root invocation required")
    state=preflight(path)
    need(state["game"]["sha256"]==expected,"Launcher SHA differs from preflight")
    need(show(UNIT).get("LoadState")=="not-found","Candidate unit already exists; inspect first")
    need(not RUN.exists() and not RUN.is_symlink(),"Old runtime exists; inspect before retry")
    RUN.mkdir(mode=0o700)
    source=P(__file__).resolve();regular(source)
    write_exclusive(RUN/"focus_candidate.py",source.read_bytes(),0o600)
    write_exclusive(RUN/"state.json",json.dumps(state,sort_keys=True).encode())
    py="/usr/bin/python3";need(P(py).exists(),"Expected Python absent")
    script=str(RUN/"focus_candidate.py")
    # Transient systemd unit independent of ES; no installed services/boot edits.
    cmd=["systemd-run","--collect","--unit="+UNIT,"--property=Type=exec","--property=KillMode=control-group",
         "--property=RuntimeMaxSec=1800","--property=TimeoutStopSec=40",
         "--property=ExecStopPost="+py+" "+script+" --internal-restore",
         py,script,"--internal-worker"]
    subprocess.run(cmd,check=True)
    print("Transient unit requested; inspect journal for GAME_RC and FRONTEND_RESTORED.")
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--launcher");p.add_argument("--run",action="store_true");p.add_argument("--confirm");p.add_argument("--sha256")
    p.add_argument("--recover",action="store_true");p.add_argument("--internal-worker",action="store_true");p.add_argument("--internal-restore",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.run or a.recover or a.internal_worker or a.internal_restore:
            raise Stop("Real mode disabled: reference hardware profile and recovery validation pending")
        need(a.launcher,"Provide a game launcher path for read-only preflight")
        print(json.dumps(preflight(a.launcher),indent=2))
        return 0
    except (Stop,OSError,ValueError,subprocess.SubprocessError) as e:print("STOP:",e,file=sys.stderr);return 1
if __name__=="__main__":raise SystemExit(main())
