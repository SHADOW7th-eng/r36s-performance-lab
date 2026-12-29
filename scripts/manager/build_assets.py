# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Build lightweight assets. Pillow and fonts are build-only."""
from PIL import Image, ImageFont, ImageDraw
from pathlib import Path
import sys
import json,zlib
D=Path(__file__).parent/'assets'; D.mkdir(exist_ok=True)
fontdir=Path('/usr/share/fonts/truetype/dejavu')
chars=''.join(dict.fromkeys(''.join(chr(i) for i in range(32,127))+''.join(chr(i) for i in range(0xA0,0x100))+'Ёё'+''.join(chr(i) for i in range(0x410,0x450))+'ĂăĐđĨĩŨũƠơƯưŒœ'+''.join(chr(i) for i in range(0x1EA0,0x1EFA))+'–—↔→←↑↓…•✓×’'))
specs={'small':('DejaVuSansCondensed.ttf',13),'body':('DejaVuSansCondensed.ttf',17),
       'bodybold':('DejaVuSansCondensed-Bold.ttf',17),'heading':('DejaVuSansCondensed-Bold.ttf',23),
       'title':('DejaVuSans-Bold.ttf',27)}
atlas=Image.new('RGBA',(1024,1024),(255,255,255,0))
meta={}; x=y=2; lineh=0
for style,(name,size) in specs.items():
    f=ImageFont.truetype(str(fontdir/name),size)
    asc,desc=f.getmetrics(); gh=asc+desc+3;glyphs={}
    for char in chars:
        advance=round(f.getlength(char));bbox=f.getbbox(char,anchor='lt')
        cellw=max(advance+3,bbox[2]-bbox[0]+3,3)
        if x+cellw>1024:x=2;y+=lineh+2;lineh=0
        if y+gh>1024:raise RuntimeError('atlas overflow')
        draw=ImageDraw.Draw(atlas)
        draw.text((x+1,y+1+asc),char,font=f,fill=(255,255,255,255),anchor='ls')
        glyphs[char]=[x,y,cellw,gh,advance]
        x+=cellw+1;lineh=max(lineh,gh)
    meta[style]={'height':gh,'glyphs':glyphs}
(D/'glyphs.json').write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
(D/'glyphs.rgba.z').write_bytes(zlib.compress(atlas.tobytes(),9))
if '--glyphs-only' in sys.argv:sys.exit(0)
scale=3; W=192;H=192
im=Image.new('RGBA',(W*scale,H*scale),(0,0,0,0));g=ImageDraw.Draw(im)
def ell(box,fill=None,outline=None,width=1):g.ellipse(tuple(v*scale for v in box),fill=fill,outline=outline,width=width*scale)
def poly(points,fill,outline=None):g.polygon([(int(x*scale),int(y*scale)) for x,y in points],fill=fill,outline=outline)
for r in range(91,71,-1):
    alpha=int((92-r)*3.4)
    ell((96-r,96-r,96+r,96+r),outline=(145,62,230,alpha),width=1)
ell((20,20,172,172),fill=(14,10,26,255),outline=(129,66,218,255),width=2)
ell((25,25,167,167),outline=(50,31,80,255),width=1)
for sign in (-1,1):
    def P(points,color): poly([(96+sign*x,y) for x,y in points],color)
    P([(0,62),(28,54),(63,36),(84,24),(78,53),(66,75),(80,77),(56,100),(68,110),(44,129),(25,151),(12,144),(0,158)],(6,7,14,255))
    P([(23,61),(66,42),(72,39),(51,74),(26,89)],(57,37,94,255))
    P([(22,90),(60,78),(43,103),(21,116)],(33,23,57,255))
    P([(18,120),(44,109),(29,136),(13,144)],(43,29,69,255))
    P([(9,146),(21,139),(12,165),(0,175)],(19,13,35,255))
poly([(64,57),(82,45),(96,50),(110,45),(128,57),(129,83),(119,108),(96,145),(73,108),(63,83)],(4,6,13,255))
poly([(64,57),(82,45),(96,50),(82,72),(67,78)],(62,39,104,255))
poly([(128,57),(110,45),(96,50),(110,72),(125,78)],(51,33,86,255))
poly([(69,78),(84,72),(95,83),(80,93)],(225,166,58,255))
poly([(123,78),(108,72),(97,83),(112,93)],(225,166,58,255))
poly([(76,79),(84,77),(90,83),(81,87)],(255,223,132,255))
poly([(116,79),(108,77),(102,83),(111,87)],(255,223,132,255))
poly([(96,82),(111,96),(96,130),(81,96)],(21,21,30,255))
poly([(96,82),(96,130),(81,96)],(72,49,108,255))
poly([(96,130),(103,112),(96,151),(89,112)],(6,7,13,255))
im=im.resize((W,H),Image.Resampling.LANCZOS)
(D/'raven.rgba.z').write_bytes(zlib.compress(im.tobytes(),9));im.save(D/'raven.png')
