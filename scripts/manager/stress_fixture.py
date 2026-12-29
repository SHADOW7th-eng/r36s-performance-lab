# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""Additional Linux-only synthetic stress matrix; never touches physical cards."""
import io,os,tempfile,zipfile,tarfile,time,statistics,resource,unittest
from pathlib import Path
from unittest.mock import patch
import manager_backend as mb,manager_archive as ar,manager_search as sr
class Task:
 def __init__(self):self.n=0;self.critical=False
 def checkpoint(self):self.n+=1
 def status(self,*a):pass
 def seal(self):self.critical=True
def setup(root):
 (root/'TF1/dest').mkdir(parents=True);(root/'TF2/ports/Corvino/logs').mkdir(parents=True)
 b=mb.Backend.fixture(root);return b,ar.ArchiveBackend(b)
class RootAudit(unittest.TestCase):
 def test_unsafe_name_matrix(self):
  cases=[['../escape.txt'],['/abs.txt'],['C:/abs.txt'],['bad\\path.txt'],['CON'],['NUL.txt'],['dir/trailing.'],['trailing '],['ctrl\x01.txt'],['foo','foo/bar.txt'],['Cafe\u0301.txt','Café.txt'],['FILE.txt','file.txt'],['a/.corvino-incomplete'],['dir//x'],['A/x','a/y'],['x/../../y']]
  for names in cases:
   with self.subTest(names=names),tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);b,a=setup(p);f=p/'TF2/case.zip'
    with zipfile.ZipFile(f,'w') as z:
     for n in names:z.writestr(n,b'x')
    before=f.read_bytes()
    with self.assertRaises((mb.Unsafe,zipfile.BadZipFile,UnicodeError,ValueError)):a.preview('TF2','case.zip','TF1','dest',Task(),mode='direct')
    self.assertEqual(list((p/'TF1/dest').iterdir()),[]);self.assertEqual(f.read_bytes(),before);self.assertFalse(b.guard.writing)
 def test_tar_special_matrix(self):
  for typ in [tarfile.SYMTYPE,tarfile.LNKTYPE,tarfile.FIFOTYPE,tarfile.CHRTYPE,tarfile.BLKTYPE]:
   with self.subTest(typ=typ),tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);b,a=setup(p);f=p/'TF2/case.tar'
    with tarfile.open(f,'w') as t:
     i=tarfile.TarInfo('bad');i.type=typ;i.linkname='../x';t.addfile(i)
     j=tarfile.TarInfo('good');j.size=1;t.addfile(j,io.BytesIO(b'x'))
    with self.assertRaises(mb.Unsafe):a.preview('TF2','case.tar','TF1','dest',Task())
    self.assertEqual(list((p/'TF1/dest').iterdir()),[]);self.assertFalse(b.guard.writing)
 def test_corrupted_crc_keeps_source_both_modes(self):
  for mode in ['folder','direct']:
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);b,a=setup(p);f=p/'TF2/case.zip';data=b'ORIGINAL PAYLOAD bytes'
    with zipfile.ZipFile(f,'w',zipfile.ZIP_STORED) as z:z.writestr('data.txt',data)
    f.write_bytes(f.read_bytes().replace(data,b'CORRUPTED PAYLOADbytes',1))
    before=f.read_bytes();plan=a.preview('TF2','case.zip','TF1','dest',Task(),mode=mode)
    with self.assertRaises((zipfile.BadZipFile,mb.Unsafe,ValueError)):a.execute(plan,plan.token,Task())
    self.assertEqual(f.read_bytes(),before);self.assertFalse((p/'TF1/dest/data.txt').exists());self.assertFalse(b.guard.writing)
    stages=list((p/'TF1/dest').iterdir());self.assertEqual(len(stages),1);self.assertTrue((stages[0]/ar.MARKER).is_file())
 def test_large_library_and_queries(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);b,a=setup(p)
   for c in ['TF1','TF2']:
    for folder in ['nes','snes','psx','n64','psp','dreamcast','ports','newplatform']:
     d=p/c/folder;d.mkdir(exist_ok=True)
     for i in range(1250):(d/f'Game_{i:04}.zip').touch()
   st=time.perf_counter();idx=sr.index_cards(b,('TF1','TF2'),Task());scan=time.perf_counter()-st
   self.assertEqual(len(idx.hits),20000);self.assertFalse(idx.limited)
   delays=[]
   with patch('manager_search.os.scandir',side_effect=AssertionError('key read disk')):
    for q in ['game','game 0123','0005','game_0101']*10:
     st=time.perf_counter();idx.filter(q,'archive','all');delays.append(time.perf_counter()-st)
   print('20,000 archive entries cloud scan %.3fs; median query %.3fms; max %.3fms; peak RSS %d KiB'%(scan,statistics.median(delays)*1000,max(delays)*1000,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
if __name__=='__main__':unittest.main(verbosity=2)
