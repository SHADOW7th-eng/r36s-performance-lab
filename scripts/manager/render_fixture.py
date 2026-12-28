#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Render integration frames from temporary files, never a physical card."""
import tempfile,time
from pathlib import Path
from manager_backend import Backend
from manager_native import LiveModel,LiveView
from corvino_manager_gui import SDL
P=Path(__file__).resolve().parent
(P/'screenshots').mkdir(exist_ok=True)
def wait(m,screen):
    end=time.monotonic()+8
    while time.monotonic()<end:
        m.tick()
        if m.screen==screen and m.task is None:return
        if m.screen=='error':raise RuntimeError(m.detail)
        time.sleep(.004)
    raise RuntimeError('Timeout '+screen)
with tempfile.TemporaryDirectory(prefix='corvino-render-fixture-') as d:
    r=Path(d)
    for k in ('TF1','TF2'):(r/k/'psx').mkdir(parents=True)
    (r/'TF2'/'ports'/'Corvino'/'logs').mkdir(parents=True)
    # Small mock byte patterns, not copyrighted game data.
    (r/'TF1'/'psx'/'Aventura Lunar.chd').write_bytes(b'A'*(256*1024))
    (r/'TF1'/'psx'/'Aventura Lunar.srm').write_bytes(b'SAVE')
    (r/'TF2'/'psx'/'Corrida Noturna.chd').write_bytes(b'B'*(128*1024))
    s=SDL();v=LiveView(s);b=Backend.fixture(r);m=LiveModel(b,fixture=True)
    def shot(name):v.draw(m,time.monotonic());s.png(P/'screenshots'/name);s.present()
    try:
        wait(m,'home');shot('01-menu-integrado.png')
        m.key('DOWN');m.key('DOWN');m.key('A');m.key('A');wait(m,'systems')
        m.key('A');wait(m,'games');m.key('A');m.key('LEFT');m.key('A');m.key('DOWN');m.key('A');wait(m,'review')
        shot('02-revisao-exata.png')
        m.key('A');m.key('RIGHT');m.key('A');shot('03-confirmacao-final.png')
        m.key('START');wait(m,'result');shot('04-conclusao.png')
        assert (r/'TF1'/'psx'/'Aventura Lunar.srm').exists()
        assert not (r/'TF1'/'psx'/'Aventura Lunar.chd').exists()
    finally:s.close()
print('4 integration PNGs rendered from verified isolated fixture flow.')
