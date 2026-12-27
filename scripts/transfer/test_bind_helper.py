# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
import json,os,subprocess,tempfile,unittest
from pathlib import Path
from minetest_relocation import HELPER,ASSETS

FAKE='''#!/usr/bin/env python3
import sys,os,json
from pathlib import Path
s=Path(os.environ['MOCK_STATE']); state=json.loads(s.read_text())
cmd=Path(sys.argv[0]).name; a=sys.argv[1:]; target=a[-1]; name=Path(target).name
data=Path(os.environ['MOCK_DATA']); base=Path(os.environ['MOCK_BASE'])
mounts=state['mounts']
def save(): s.write_text(json.dumps(state))
if cmd=='findmnt':
 field=a[a.index('-o')+1]
 if field=='SOURCE':
  print('/dev/mmcblk2p1' if target==str(base.parent.parent) else '/dev/mmcblk1p3')
 elif field=='OPTIONS':
  print(mounts.get(name,{}).get('mode','ro'))
 else:sys.exit(1)
elif cmd=='mountpoint':
 sys.exit(0 if name in mounts else 1)
elif cmd=='stat':
 if os.environ.get('FAIL_STAT')==name: sys.exit(1)
 if target.startswith(str(data)):print('44:'+name)
 elif name in mounts:print(mounts[name]['id'])
 else:print('22:'+name)
elif cmd=='mount':
 if '--bind' in a:
  if os.environ.get('FAIL_MOUNT')==name:sys.exit(32)
  mounts[name]={'mode':'ro','id':'44:'+name}
 else:
  if os.environ.get('FAIL_REMOUNT')==name:sys.exit(32)
  mounts[name]['mode']='ro'
 save()
elif cmd=='umount':
 mounts.pop(name);save()
else:sys.exit(1)
'''
class BindHelper(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.root=Path(self.tmp.name); self.tf2=self.root/'tf2';self.tf1=self.root/'tf1'
  self.base=self.tf2/'ports'/'minetest';self.data=self.tf1/'corvino-data'/'minetest'
  for n in ASSETS:
   (self.base/n).mkdir(parents=True);(self.data/n).mkdir(parents=True)
  self.log=self.root/'mount.log';self.state=self.root/'state.json'
  self.state.write_text(json.dumps({'mounts':{}}))
  self.bin=self.root/'bin';self.bin.mkdir()
  (self.bin/'fake').write_text(FAKE);(self.bin/'fake').chmod(0o755)
  for cmd in ('findmnt','mountpoint','stat','mount','umount'):
   (self.bin/cmd).symlink_to(self.bin/'fake')
  self.script=self.root/'helper.sh'
  self.script.write_text(HELPER.replace('/roms/ports/Corvino/logs/minetest-mount.log',str(self.log)).replace('/mnt/corvino-tf1',str(self.tf1)).replace('/roms',str(self.tf2)))
  self.env=dict(os.environ,PATH=str(self.bin)+':'+os.environ['PATH'],MOCK_STATE=str(self.state),MOCK_BASE=str(self.base),MOCK_DATA=str(self.data))
 def tearDown(self):self.tmp.cleanup()
 def run_helper(self,arg,**env):return subprocess.run(['bash',str(self.script),arg],env=dict(self.env,**env)).returncode
 def mounts(self):return json.loads(self.state.read_text())['mounts']
 def test_bind_unbind_does_not_use_ROOT_column(self):
  self.assertEqual(self.run_helper('mount'),0)
  self.assertEqual(set(self.mounts()),set(ASSETS))
  self.assertEqual(self.run_helper('unmount'),0)
  self.assertEqual(self.mounts(),{})
 def test_foreign_mount_is_not_unmounted(self):
  state={'mounts':{'bin':{'mode':'ro','id':'foreign'}}}
  self.state.write_text(json.dumps(state));self.assertNotEqual(self.run_helper('mount'),0)
  self.assertEqual(self.mounts(),state['mounts'])
 def test_mount_failure_rolls_back_owned(self):
  self.assertNotEqual(self.run_helper('mount',FAIL_MOUNT='games'),0)
  self.assertEqual(self.mounts(),{})
  self.assertIn('ERROR',self.log.read_text())
 def test_stat_failure_cannot_fake_owned(self):
  self.state.write_text(json.dumps({'mounts':{'bin':{'mode':'ro','id':'foreign'}}}))
  self.assertNotEqual(self.run_helper('mount',FAIL_STAT='bin'),0)
  self.assertEqual(self.mounts()['bin']['id'],'foreign')
if __name__=='__main__': unittest.main()
