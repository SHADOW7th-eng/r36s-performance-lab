#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""Render actual native entrypoint/screens in synthetic fixtures. Never mount cards."""
import os,time,tempfile,zipfile,json
from pathlib import Path
from manager_native import LiveModel,LiveView,HOME_INDEX
from manager_backend import Backend
from manager_settings import LANGUAGES
from manager_i18n import tr,Raw
from corvino_manager_gui import SDL
OUT=Path(__file__).resolve().parent.parent.parent/'out-feedback';OUT.mkdir(exist_ok=True)
class Audit(LiveView):
    def __init__(self,s):super().__init__(s);self.issues=set();self.frame=''
    def text(self,x,y,value,style='body',*args,**kwargs):
        out=tr(self.language,value);maxw=kwargs.get('maxw')
        width=self.s.measure(out,style);align=kwargs.get('align','left')
        room=(640-x if align=='left' else x if align=='right' else 2*min(x,640-x))
        limit=min(room,maxw) if maxw is not None else room
        if width>limit and not isinstance(value,Raw):
            self.issues.add((self.language,self.frame,str(value),out,style,width,limit))
        return super().text(x,y,value,style,*args,**kwargs)
def wait(m,target):
    end=time.monotonic()+8
    while time.monotonic()<end:
        m.tick()
        if m.screen=='error':raise RuntimeError(m.detail)
        if m.screen==target and m.task is None:return
        time.sleep(.003)
    raise RuntimeError('Timeout '+target+': '+m.screen)
def home(m,action):
    m.goto('home')
    for _ in range(8):
        if m.cursor==HOME_INDEX[action]:break
        m.key('DOWN')
    m.key('A')
def frame(m,v,s,name,save=True):
    v.frame=name;v.draw(m,time.monotonic())
    if save:s.png(OUT/(m.language+'-'+name+'.png'))
    s.present()
def fixture(root):
    (root/'TF1/psx').mkdir(parents=True);(root/'TF2/ports/Corvino/logs').mkdir(parents=True)
    (root/'TF2/downloads').mkdir();(root/'TF1/dest').mkdir()
    (root/'TF1/psx/Đường Việt.chd').write_bytes(b'GAME');(root/'TF1/psx/Đường Việt.srm').write_bytes(b'SAVE')
    (root/'TF2/ports/Corvino/logs/manager-sample.log').write_text('fixture line')
    with zipfile.ZipFile(root/'TF2/downloads/Moon.zip','w') as z:z.writestr('example.txt',b'example')
    (root/'TF2/downloads/plain.rar').write_bytes(b'unsupported')
def one(lang,s,v):
    with tempfile.TemporaryDirectory(prefix='corvino-feedback-preview-') as td:
        r=Path(td);fixture(r);b=Backend.fixture(r);m=LiveModel(b,fixture=True);wait(m,'home');m.language=lang
        shot=lambda name,save=True:frame(m,v,s,name,save)
        shot('home');m.cursor=HOME_INDEX['archive'];shot('home-extract',False)
        for theme in ('purple','cyber','red','contrast'):
            m.theme=theme;shot('theme-'+theme,lang=='pt')
        m.theme='purple';home(m,'settings');shot('settings');m.key('A');shot('language')
        m.key('B');m.key('DOWN');m.key('A');shot('theme-menu',False)
        home(m,'search');shot('search');m.key('DOWN');m.key('DOWN');m.key('A');shot('search-platform')
        m.key('DOWN');m.key('A');wait(m,'search_keyboard');shot('keyboard');m.key('X');shot('search-results');m.key('A')
        if m.screen=='search_detail':shot('search-detail')
        home(m,'archive');shot('extract');m.key('DOWN');m.key('A');shot('archive-card',False);m.key('A');wait(m,'archive_results');shot('archives')
        m.cursor=next(i for i,vv in enumerate(m.archive_results) if vv.name=='plain.rar');m.key('A');shot('unsupported');m.key('B')
        m.cursor=next(i for i,vv in enumerate(m.archive_results) if vv.name=='Moon.zip');m.key('A');shot('destination',False);m.key('A');wait(m,'archive_dest_browse')
        m.cursor=next(i for i,vv in enumerate(m.archive_entries,1) if vv.name=='dest');m.key('A');wait(m,'archive_dest_browse');shot('destination-folders',False)
        m.key('X');shot('extract-mode');m.key('DOWN');m.key('A');wait(m,'archive_review');shot('archive-review')
        m.key('A');shot('archive-confirm',False);m.key('RIGHT');m.key('A');shot('archive-armed');m.key('START');wait(m,'archive_result');shot('archive-result')
        home(m,'copy');shot('direction');m.key('A');wait(m,'systems');shot('systems',False)
        m.key('A');wait(m,'games');shot('games');m.key('RIGHT');shot('sort',False);m.key('B');m.key('A');m.key('LEFT');m.key('A');wait(m,'review');shot('review')
        m.key('A');shot('confirm',False);m.key('RIGHT');m.key('A');shot('armed');m.key('START');wait(m,'result');shot('result')
        m.goto('error');m.detail='Unsafe: Extração anterior pendente. Consulte os logs; não apague o estágio.';m.job='archive_execute';m.failed_critical=True;shot('error')
        home(m,'saves');shot('saves')
        home(m,'settings');m.key('DOWN');m.key('DOWN');m.key('A');shot('system')
        m.key('DOWN');m.key('A');wait(m,'system_logs');shot('logs',False)
        if m.system_logs:m.key('A');wait(m,'system_view');shot('log-view',False)
if __name__=='__main__':
    s=SDL();v=Audit(s)
    try:
        for lang in LANGUAGES:one(lang,s,v)
    finally:s.close()
    (OUT/'width-audit.json').write_text(json.dumps(sorted(v.issues),ensure_ascii=False,indent=2))
    print('Rendered seven locales; overflow candidates:',len(v.issues))
