#!/usr/bin/env python3
"""Read-only device-specific DualSD audit. No mount, probe write or installer."""
# Copyright (c) 2026 Shadow (ShadCorvino) · Corvino Lab · MIT
import argparse
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

PROFILE = (
    ("TF1", "/dev/mmcblk1p3", "/mnt/corvino-tf1", "3", "ro", ("exfat", "fuseblk", "fuse.exfat")),
    ("TF2", "/dev/mmcblk2p1", "/roms", "1", "rw", ("vfat",)),
)
SERVICE = "corvino-dualsd.service"
OWNER = (1002, 1002)


def unescape(value):
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), value)


def parse_mountinfo(text):
    entries = []
    for line in text.splitlines():
        left, sep, right = line.partition(" - ")
        a, b = left.split(), right.split()
        if not sep or len(a) < 6 or len(b) != 3 or not re.fullmatch(r"\d+:\d+", a[2]):
            raise ValueError("Invalid mountinfo")
        entries.append(dict(dev=a[2], root=unescape(a[3]), target=unescape(a[4]),
                            flags=a[5].split(","), fs=b[0], source=unescape(b[1]),
                            superflags=b[2].split(",")))
    return entries


class Live:
    """Only reads fixed proc/sys paths, stat metadata and systemd status."""
    def mounts(self):
        return parse_mountinfo(Path("/proc/self/mountinfo").read_text())

    def block(self, source):
        p = Path(source)
        s = p.lstat()
        if not stat.S_ISBLK(s.st_mode) or p.resolve() != p:
            raise ValueError("Expected physical block device")
        dev = "%s:%s" % (os.major(s.st_rdev), os.minor(s.st_rdev))
        sysfs = Path("/sys/class/block") / p.name
        if (sysfs / "dev").read_text().strip() != dev:
            raise ValueError("sysfs device number mismatch")
        parent = sysfs.resolve().parent.name
        return dev, (sysfs / "partition").read_text().strip(), parent

    def directory(self, path):
        p = Path(path)
        s = p.lstat()
        if not stat.S_ISDIR(s.st_mode) or p.resolve() != p:
            raise ValueError("Expected canonical directory")
        return s.st_uid, s.st_gid, "%s:%s" % (os.major(s.st_dev), os.minor(s.st_dev))

    def service(self):
        r = subprocess.run(["/bin/systemctl", "is-active", SERVICE],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           timeout=5, check=False, env={"PATH":"/usr/bin:/bin", "LC_ALL":"C"})
        return r.returncode == 0 and r.stdout.strip() == "active"


def audit(probe):
    issues, notices, cards = [], [], []
    try:
        mounts = probe.mounts()
    except (ValueError, OSError) as exc:
        return dict(status="STOP", cards=[], issues=["mountinfo unavailable or malformed"], notices=[], service=False)
    for role, source, target, partition, mode, fs_types in PROFILE:
        card = dict(role=role, expected_source=source, expected_target=target, expected_mode=mode)
        cards.append(card)
        prefix = role + ": "
        try:
            dev, part, parent = probe.block(source)
            if part != partition or parent != source.rsplit("/", 1)[1].rsplit("p", 1)[0]:
                raise ValueError("Partition role mismatch")
            card["block_dev"] = dev
        except (OSError, ValueError):
            issues.append(prefix + "expected block partition not verified")
            continue
        matches = [m for m in mounts if m["target"] == target]
        if len(matches) != 1:
            issues.append(prefix + "missing or stacked mount at expected path")
            continue
        m = matches[0]
        card.update(filesystem=m["fs"], source=m["source"], mount_flags=m["flags"], super_flags=m["superflags"])
        if m["source"] != source or m["root"] != "/":
            issues.append(prefix + "unexpected mount source or non-root bind")
        if m["fs"] not in fs_types:
            issues.append(prefix + "filesystem not supported by reviewed profile")
        # FUSE uses a virtual device number, not the block partition number.
        if m["fs"] in ("fuseblk", "fuse.exfat"):
            notices.append(prefix + "FUSE source string and physical partition verified separately; kernel backing device identity not proven")
        elif m["dev"] != dev:
            issues.append(prefix + "mount device number differs from block partition")
        opposite = "rw" if mode == "ro" else "ro"
        if mode not in m["flags"] or opposite in m["flags"]:
            issues.append(prefix + "unexpected VFS mount mode")
        if mode not in m["superflags"] or opposite in m["superflags"]:
            issues.append(prefix + "unexpected filesystem backing mode")
        alternatives = [x for x in mounts if x is not m and
                        (x["source"] == source or x["dev"] in (dev, m["dev"])) ]
        if alternatives or any(x["target"].startswith(target + "/") for x in mounts):
            issues.append(prefix + "alternate mounts or nested mounts detected")
        try:
            uid, gid, ddev = probe.directory(target)
            card.update(owner_uid=uid, owner_gid=gid)
            if (uid, gid) != OWNER:
                issues.append(prefix + "mount root ownership is not 1002:1002")
            if ddev != m["dev"]:
                issues.append(prefix + "mount directory device number mismatch")
        except (OSError, ValueError):
            issues.append(prefix + "mount root not verified")
        opts = m["flags"] + m["superflags"]
        for key in ("uid", "gid"):
            values = [v.split("=", 1)[1] for v in opts if v.startswith(key + "=")]
            if values and any(v != "1002" for v in values):
                issues.append(prefix + "unexpected " + key + " mount option")
            elif not values:
                if role == "TF2":
                    issues.append(prefix + "missing " + key + " mount option")
                else:
                    notices.append(prefix + key + " mount option not exposed; root stat used, not a write test")
    try:
        active = probe.service()
    except (OSError, subprocess.SubprocessError):
        active = False
    if not active:
        issues.append("corvino-dualsd.service not verified active")
    return dict(status="STOP" if issues else "PROFILE_MATCH", cards=cards, issues=issues,
                notices=notices, service=active)


PT = {
    "PROFILE_MATCH": "Perfil conhecido encontrado (somente leitura). Nenhuma gravação testada.",
    "STOP": "Interrompido: perfil ausente, inesperado ou não verificável. Nada alterado.",
}
EN = {
    "PROFILE_MATCH": "Known profile found (read-only audit). Write access was not tested.",
    "STOP": "Stopped: profile missing, unexpected or unverifiable. Nothing changed.",
}


def main(argv=None, probe=None):
    parser = argparse.ArgumentParser(description="Corvino DualSD read-only candidate")
    parser.add_argument("--lang", choices=("pt", "en"), default="pt")
    parser.add_argument("--json", action="store_true", help="Machine-readable evidence and result")
    args = parser.parse_args(argv)
    result = audit(probe if probe is not None else Live())
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("CORVINO DUALSD AUDIT - CANDIDATE")
        print((PT if args.lang == "pt" else EN)[result["status"]])
        for card in result["cards"]:
            print(json.dumps(card, ensure_ascii=False))
        for issue in result["issues"]:
            print("STOP:", issue)
        for notice in result["notices"]:
            print("INFO:", notice)
        print("Service active:", result["service"])
    return 0 if result["status"] == "PROFILE_MATCH" else 2


if __name__ == "__main__":
    sys.exit(main())
