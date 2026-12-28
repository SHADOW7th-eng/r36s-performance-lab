# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Four software palettes; no extra assets, packages or video driver changes."""
KEYS=('BG','PANEL','PANEL2','BORDER','WHITE','MUTED','PURPLE','LILAC','GOLD','GREEN','RED','DIM')
PALETTES={
'purple':((9,9,17),(19,16,32),(26,22,43),(52,41,79),(244,241,250),(173,163,195),(152,96,255),(191,158,255),(255,204,109),(105,217,179),(255,128,143),(94,84,120)),
'cyber':((3,12,18),(5,25,35),(7,39,48),(19,84,96),(230,251,253),(152,201,211),(13,212,240),(93,238,248),(255,224,95),(110,249,155),(255,102,146),(72,112,123)),
'red':((19,5,9),(34,13,18),(52,19,26),(110,43,54),(251,241,241),(211,174,179),(225,73,91),(255,155,164),(255,209,113),(130,225,166),(255,116,129),(120,72,77)),
'contrast':((0,0,0),(13,13,13),(29,29,29),(148,148,148),(255,255,255),(223,223,223),(255,221,0),(255,234,110),(255,221,0),(91,255,144),(255,104,104),(180,180,180)),
}
NAMES={'purple':'Corvino Purple','cyber':'Cyber Neon','red':'Dark Red','contrast':'High Contrast'}
def palette(theme):return dict(zip(KEYS,PALETTES.get(theme,PALETTES['purple'])))
