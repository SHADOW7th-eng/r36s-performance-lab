# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
from pathlib import Path
from contextlib import nullcontext
import tempfile,unittest
from unittest.mock import patch
import corvino_transfer as c
class Screen:
    w=54;h=25
    def __init__(self):self.frames=[]
    def show(self,s):self.frames.append(s)
class Keys:
    def __init__(self,seq):self.keys=iter(seq)
    def read(self):return next(self.keys)
class Lazy(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.a=Path(self.tmp.name)/'TF2';self.b=Path(self.tmp.name)/'TF1'
        self.b.mkdir()
        for sub,name in [('psx','A.chd'),('n64','B.z64'),('nes','C.nes')]:
            (self.a/sub).mkdir(parents=True);(self.a/sub/name).write_bytes(b'synthetic')
    def tearDown(self):self.tmp.cleanup()
    def test_platform_discovery_without_full_inventory(self):
        with patch.object(c,'inventory',wraps=c.inventory) as inv:
            screen=Screen()
            c.app(screen,Keys(['B']),(self.a,self.b),lambda:None,nullcontext,lambda:None,0)
            inv.assert_not_called()
            self.assertTrue(any('Analisando biblioteca' in f for f in screen.frames))
    def test_only_selected_platform_and_cached_on_back(self):
        with patch.object(c,'inventory',wraps=c.inventory) as inv:
            c.app(Screen(),Keys(['A','B','A','B','B']),(self.a,self.b),lambda:None,nullcontext,lambda:None,0)
            self.assertEqual(inv.call_count,1)
            self.assertEqual(inv.call_args.args[1],'psx')
    def test_missing_references_are_not_selectable(self):
        (self.a/'psx'/'A.chd').unlink();(self.a/'psx'/'Bad.cue').write_text('FILE "missing.bin" BINARY')
        screen=Screen()
        c.app(screen,Keys(['A','B','B']),(self.a,self.b),lambda:None,nullcontext,lambda:None,0)
        self.assertTrue(any('Nenhum jogo valido' in f for f in screen.frames))
    def test_stale_after_preview_is_still_rejected(self):
        g=c.inventory(self.a/'psx','psx');(self.a/'psx'/'A.chd').unlink()
        with self.assertRaisesRegex(ValueError,'Selecao mudou'):
            c.transfer(self.a,self.b,'psx',g,move=True,reserve=0)
    def test_unrecognized_files_not_platform_candidates(self):
        (self.a/'psx'/'A.chd').unlink();(self.a/'psx'/'A.srm').write_bytes(b'save')
        self.assertFalse(c.has_rom_candidates(self.a/'psx','psx'))
if __name__=='__main__':unittest.main()
