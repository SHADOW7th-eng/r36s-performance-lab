import unicodedata
#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino)
# Corvino Lab | Maintainer: Shadow | SPDX-License-Identifier: MIT
"""Corvino Manager graphical demonstration. No physical card operations."""
from pathlib import Path
import argparse, ctypes as C, json, os, struct, sys, time, zlib
from dataclasses import dataclass
W,H=640,480
ASSET_DIR=Path(__file__).resolve().parent/'assets'
BG=(9,9,17); PANEL=(19,16,32); PANEL2=(26,22,43); BORDER=(52,41,79)
WHITE=(244,241,250); MUTED=(173,163,195); PURPLE=(152,96,255); LILAC=(191,158,255)
GOLD=(255,204,109); GREEN=(105,217,179); RED=(255,128,143); DIM=(94,84,120)
RGBA32=0x16762004 if sys.byteorder=='little' else 0x16462004
class Rect(C.Structure):
    _fields_=[('x',C.c_int),('y',C.c_int),('w',C.c_int),('h',C.c_int)]
class SDL:
    def __init__(self,fullscreen=False):
        self.s=C.CDLL('libSDL2-2.0.so.0');s=self.s
        def bind(n,args,ret=C.c_int):
            f=getattr(s,n);f.argtypes=args;f.restype=ret;return f
        P=C.c_void_p;I=C.c_int;U=C.c_uint;B=C.c_uint8;R=C.POINTER(Rect)
        for n,args,ret in [
            ('SDL_Init',[U],I),('SDL_GetError',[],C.c_char_p),('SDL_Quit',[],None),
            ('SDL_CreateWindow',[C.c_char_p,I,I,I,I,U],P),('SDL_DestroyWindow',[P],None),
            ('SDL_CreateRenderer',[P,I,U],P),('SDL_DestroyRenderer',[P],None),
            ('SDL_RenderSetLogicalSize',[P,I,I],I),('SDL_SetRenderDrawColor',[P,B,B,B,B],I),
            ('SDL_RenderClear',[P],I),('SDL_RenderFillRect',[P,R],I),('SDL_RenderDrawRect',[P,R],I),
            ('SDL_RenderDrawLine',[P,I,I,I,I],I),('SDL_RenderPresent',[P],None),
            ('SDL_CreateTexture',[P,U,I,I,I],P),('SDL_UpdateTexture',[P,R,P,I],I),
            ('SDL_SetTextureBlendMode',[P,I],I),('SDL_SetTextureColorMod',[P,B,B,B],I),
            ('SDL_SetTextureAlphaMod',[P,B],I),('SDL_RenderCopy',[P,P,R,R],I),
            ('SDL_DestroyTexture',[P],None),('SDL_RenderReadPixels',[P,R,U,P,I],I),
            ('SDL_PollEvent',[P],I),('SDL_PushEvent',[P],I),('SDL_NumJoysticks',[],I),
            ('SDL_JoystickNameForIndex',[I],C.c_char_p),('SDL_JoystickOpen',[I],P),
            ('SDL_JoystickNumButtons',[P],I),('SDL_JoystickGetButton',[P,I],B),
            ('SDL_JoystickUpdate',[],None),('SDL_JoystickClose',[P],None),('SDL_ShowCursor',[I],I)]:
            bind(n,args,ret)
        self.window=self.r=self.j=None;self.textures=[]
        if s.SDL_Init(0x20|0x200):raise RuntimeError(self.err())
        try:
            flags=0x4 | (0x1001 if fullscreen else 0)
            self.window=s.SDL_CreateWindow(b'Corvino Manager',0x2fff0000,0x2fff0000,W,H,flags)
            if not self.window:raise RuntimeError('SDL video: '+self.err())
            self.r=s.SDL_CreateRenderer(self.window,-1,1)
            if not self.r:self.r=s.SDL_CreateRenderer(self.window,-1,0)
            if not self.r:raise RuntimeError('SDL renderer: '+self.err())
            if s.SDL_RenderSetLogicalSize(self.r,W,H):raise RuntimeError(self.err())
            s.SDL_ShowCursor(0)
            self.fonts=json.loads((ASSET_DIR/'glyphs.json').read_text(encoding='utf-8'))
            self.atlas=self.texture('glyphs.rgba.z',1024,1024)
            self.raven=self.texture('raven.rgba.z',192,192)
            for k in range(s.SDL_NumJoysticks()):
                if s.SDL_JoystickNameForIndex(k)==b'play_joystick':
                    j=s.SDL_JoystickOpen(k)
                    if j and s.SDL_JoystickNumButtons(j)>=18:self.j=j;break
                    if j:s.SDL_JoystickClose(j)
            self.previous=set()
        except BaseException:self.close();raise
    def err(self):return self.s.SDL_GetError().decode('utf-8','replace')
    def texture(self,name,w,h):
        b=zlib.decompress((ASSET_DIR/name).read_bytes())
        if len(b)!=w*h*4:raise ValueError('asset size mismatch')
        t=self.s.SDL_CreateTexture(self.r,RGBA32,0,w,h)
        if not t:raise RuntimeError(self.err())
        self.textures.append(t);raw=C.create_string_buffer(b)
        if self.s.SDL_UpdateTexture(t,None,raw,w*4):raise RuntimeError(self.err())
        self.s.SDL_SetTextureBlendMode(t,1);return t
    def color(self,c):self.s.SDL_SetRenderDrawColor(self.r,*c,255)
    def clear(self,c=BG):self.color(c);self.s.SDL_RenderClear(self.r)
    def fill(self,x,y,w,h,c):
        if w<=0 or h<=0:return
        self.color(c);self.s.SDL_RenderFillRect(self.r,C.byref(Rect(int(x),int(y),int(w),int(h))))
    def outline(self,x,y,w,h,c):
        self.color(c);self.s.SDL_RenderDrawRect(self.r,C.byref(Rect(int(x),int(y),int(w),int(h))))
    def line(self,x,y,x2,y2,c):
        self.color(c);self.s.SDL_RenderDrawLine(self.r,int(x),int(y),int(x2),int(y2))
    def panel(self,x,y,w,h,fill=PANEL,border=BORDER):
        self.fill(x,y,w,h,fill);self.outline(x,y,w,h,border)
    def emblem(self,x,y,size):self.s.SDL_RenderCopy(self.r,self.raven,None,C.byref(Rect(x,y,size,size)))
    def measure(self,text,style='body'):
        glyphs=self.fonts[style]['glyphs'];return sum(glyphs.get(k,glyphs['?'])[4] for k in unicodedata.normalize('NFC',str(text)))
    def text(self,x,y,text,style='body',color=WHITE,maxw=None,align='left'):
        text=unicodedata.normalize('NFC',str(text));glyphs=self.fonts[style]['glyphs']
        if maxw is not None and self.measure(text,style)>maxw:
            while text and self.measure(text+'…',style)>maxw:text=text[:-1]
            text+='…'
        if align=='right':x-=self.measure(text,style)
        elif align=='center':x-=self.measure(text,style)//2
        self.s.SDL_SetTextureColorMod(self.atlas,*color)
        for char in text:
            gx,gy,gw,gh,adv=glyphs.get(char,glyphs['?'])
            self.s.SDL_RenderCopy(self.r,self.atlas,C.byref(Rect(gx,gy,gw,gh)),C.byref(Rect(x,y,gw,gh)));x+=adv
    def event_keys(self):
        keys=[];buf=C.create_string_buffer(56)
        ky={1073741906:'UP',1073741905:'DOWN',1073741904:'LEFT',1073741903:'RIGHT',
            13:'A',32:'A',27:'B',8:'B',ord('a'):'A',ord('b'):'B',ord('x'):'X',ord('y'):'Y',
            1073741912:'A',ord('s'):'START',9:'EXIT'}
        while self.s.SDL_PollEvent(buf):
            typ=struct.unpack_from('=I',buf.raw)[0]
            if typ==0x100:keys.append('WINDOW_CLOSE')
            elif typ==0x300 and not buf.raw[13]:
                sym=struct.unpack_from('=i',buf.raw,20)[0]
                if sym in ky:keys.append(ky[sym])
        if self.j:
            mapping={14:'UP',15:'DOWN',16:'LEFT',17:'RIGHT',0:'A',1:'B',2:'X',3:'Y',8:'EXIT',9:'START'}
            self.s.SDL_JoystickUpdate()
            pressed={i for i in mapping if self.s.SDL_JoystickGetButton(self.j,i)}
            if pressed-self.previous:keys.append(mapping[min(pressed-self.previous)])
            self.previous=pressed
        return keys
    def png(self,path):
        raw=C.create_string_buffer(W*H*4)
        if self.s.SDL_RenderReadPixels(self.r,None,RGBA32,raw,W*4):raise RuntimeError(self.err())
        rows=b''.join(b'\x00'+raw.raw[y*W*4:(y+1)*W*4] for y in range(H))
        def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
        path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows,7))+chunk(b'IEND',b''))
    def present(self):self.s.SDL_RenderPresent(self.r)
    def close(self):
        if self.j:self.s.SDL_JoystickClose(self.j);self.j=None
        for t in self.textures:self.s.SDL_DestroyTexture(t)
        self.textures=[]
        if self.r:self.s.SDL_DestroyRenderer(self.r);self.r=None
        if self.window:self.s.SDL_DestroyWindow(self.window);self.window=None
        self.s.SDL_Quit()
@dataclass
class Card:
    label:str
    total:int
    free:int
    state:str
@dataclass(frozen=True)
class Game:
    name:str
    size:int
    files:int=1
CARDS=(Card('TF1',65536,1714,'PROTEGIDO'),Card('TF2',32768,547,'GRAVÁVEL'))
LIB={
 'PlayStation':[Game('Aventura Lunar',228),Game('Corrida Noturna',160),Game('Crônicas do Eclipse',312),
                Game('Dino Lab',184,2),Game('Estação 404',268),Game('Fantasma de Névoa',102),Game('Guardião Sombrio',149),
                Game('Heróis de Lúmen',330),Game('Ilha Perdida',219)],
 'Nintendo 64':[Game('Rally Demo',16),Game('Explorador 64',32),Game('Torneio Retro',8)],
 'NES':[Game('Aventura de 8 Bits',1),Game('Puzzle Estelar',1),Game('Labirinto',1)],
 'SNES':[Game('Mundo de Cristal',2),Game('Guardião 16-bit',4)],
 'Game Boy Advance':[Game('Jornada Portátil',4),Game('Batalha de Pixel',8)],
 'Ports':[Game('Minetest (dados estáticos)',94,12806)]}
ACTIONS=[('COPIAR','Duplicar jogos entre cartões','copy'),('MOVER','Transferir e liberar espaço','move'),
         ('EXCLUIR','Selecionar jogos, preservar saves','delete')]
class Model:
    def __init__(self):
        self.cards=[Card(c.label,c.total,c.free,c.state) for c in CARDS]
        self.catalog=[{k:list(v) for k,v in LIB.items()},
                      {'PlayStation':[], 'Nintendo 64':[Game('Pista Veloz',32)], 'NES':[],
                       'SNES':[Game('Caverna Demo',2)],'Game Boy Advance':[Game('Viagem Portátil',4)],'Ports':[]}]
        self.screen='home';self.cursor=0;self.action='copy';self.source=0;self.system='PlayStation'
        self.selected=set();self.done=False;self.phase=0;self.started=0;self.phase_started=0
        self.result='';self.origin_cursor=0
    @property
    def src(self):return self.cards[self.source]
    @property
    def dst(self):return self.cards[1-self.source]
    @property
    def games(self):return self.catalog[self.source][self.system]
    @property
    def systems(self):return [k for k,v in self.catalog[self.source].items() if v]
    @property
    def conflicts(self):
        if self.action=='delete':return []
        destnames={g.name.casefold() for g in self.catalog[1-self.source].get(self.system,[])}
        return [g.name for g in self.selected_games if g.name.casefold() in destnames]
    @property
    def blocked(self):return self.action!='delete' and (bool(self.conflicts) or self.size+128>self.dst.free)
    @property
    def selected_games(self):return [self.games[i] for i in sorted(self.selected)]
    @property
    def size(self):return sum(g.size for g in self.selected_games)
    @property
    def count(self):return len(self.selected)
    @property
    def files(self):return sum(g.files for g in self.selected_games)
    @property
    def action_label(self):return {'copy':'Copiar','move':'Mover','delete':'Excluir'}[self.action]
    def goto(self,s,now=0,cursor=0):
        self.screen=s;self.cursor=cursor
        if s in ('scan','progress'):self.phase=0;self.started=now;self.phase_started=now
    def shift(self,key,n):
        if n<=0:return
        old=self.cursor
        if key=='UP':self.cursor=(old-1)%n
        elif key=='DOWN':self.cursor=(old+1)%n
        elif key=='LEFT':self.cursor=max(0,old-6)
        elif key=='RIGHT':self.cursor=min(n-1,old+6)
    def phase_list(self):
        if self.screen=='scan':
            return [('Lendo estrutura dos cartões',None,1.1),('Identificando bibliotecas',len(LIB),3.1),
                    ('Organizando lista de jogos',len(LIB),1.2)]
        if self.action=='delete':
            return [('Verificando arquivos selecionados',self.files,2.9),('Validando proteção dos saves',None,1.3),
                    ('Simulando remoção confirmada',self.files,2.2),('Sincronizando sistema',None,1.6)]
        return [('Gerando manifesto SHA-256',self.files,2.2),('Simulando transferência',max(1,self.size),3.7),
                ('Verificando integridade SHA-256',self.files,2.7),('Sincronizando e restaurando proteção',None,1.8)]
    def progress(self,now):
        steps=self.phase_list()
        if self.phase>=len(steps):return ('Concluído',1,1,1.0,len(steps),len(steps))
        name,total,duration=steps[self.phase];f=max(0,min(1,(now-self.phase_started)/duration))
        return name,(int(f*total) if total is not None else None),total,f,self.phase+1,len(steps)
    def tick(self,now):
        if self.screen not in ('scan','progress'):return
        steps=self.phase_list()
        while self.phase<len(steps) and now-self.phase_started>=steps[self.phase][2]:
            self.phase_started+=steps[self.phase][2];self.phase+=1
        if self.phase<len(steps):return
        if self.screen=='scan':self.goto('systems',now)
        else:
            chosen=list(self.selected_games);amount=self.size
            self.completed=(self.count,amount,self.files)
            if self.action!='delete':
                self.dst.free=max(0,self.dst.free-amount)
                target=self.catalog[1-self.source].setdefault(self.system,[])
                target.extend(chosen);target.sort(key=lambda g:g.name.casefold())
            if self.action!='copy':
                self.src.free=min(self.src.total,self.src.free+amount)
                self.catalog[self.source][self.system]=[g for g in self.games if g not in chosen]
            self.result={'copy':'Cópia simulada concluída','move':'Movimentação simulada concluída','delete':'Exclusão simulada concluída'}[self.action]
            self.goto('done',now)
    def key(self,key,now):
        s=self.screen
        if key in ('WINDOW_CLOSE','EXIT'):
            if s!='progress':self.done=True
            return
        if s=='home':
            self.shift(key,len(ACTIONS))
            if key=='A':self.origin_cursor=self.cursor;self.action=ACTIONS[self.cursor][2];self.goto('direction',now)
        elif s=='direction':
            self.shift(key,2)
            if key=='B':self.goto('home',now,self.origin_cursor)
            elif key=='A':self.source=self.cursor;self.goto('scan',now)
        elif s=='scan':
            if key=='B':self.goto('direction',now,self.source)
        elif s=='systems':
            self.shift(key,len(self.systems))
            if key=='B':self.goto('direction',now,self.source)
            elif key=='A' and self.systems:self.system=self.systems[self.cursor];self.selected=set();self.goto('games',now)
        elif s=='games':
            self.shift(key,len(self.games))
            if key=='B':self.goto('systems',now,self.systems.index(self.system))
            elif key=='A':
                if self.cursor in self.selected:self.selected.remove(self.cursor)
                else:self.selected.add(self.cursor)
            elif key in ('X','START') and self.selected:self.game_cursor=self.cursor;self.goto('confirm',now)
        elif s=='confirm':
            if key in ('LEFT','RIGHT','UP','DOWN'):self.cursor=1-self.cursor
            if key=='B' or (key in ('A','X','START') and self.cursor==0):self.goto('games',now,self.game_cursor)
            elif key in ('A','X','START') and self.cursor==1 and not self.blocked:self.goto('progress',now)
        elif s=='done':
            if key in ('A','B','START'):self.selected=set();self.goto('home',now,self.origin_cursor)
class View:
    def __init__(self,sdl):self.s=sdl
    def text(self,*args,**kwargs):self.s.text(*args,**kwargs)
    def pill(self,x,y,w,text,col):
        self.s.panel(x,y,w,20,(28,22,43),col);self.text(x+w//2,y+1,text,'small',col,align='center')
    def draw(self,m,now=0):
        s=self.s;s.clear()
        for y in range(0,H,4):
            q=int(6*(1-y/H));s.fill(0,y,W,4,(9+q,9+q//3,17+q*2))
        s.emblem(12,6,64);self.text(76,11,'CORVINO','title',WHITE);self.text(76,41,'M A N A G E R   /   R36S','small',LILAC)
        self.pill(496,16,126,'DEMONSTRAÇÃO',GOLD);s.line(16,72,624,72,BORDER)
        self.card(16,80,m.cards[0],m.source==0 and m.screen!='home')
        self.card(326,80,m.cards[1],m.source==1 and m.screen!='home')
        if m.screen=='home':self.home(m)
        elif m.screen=='direction':self.direction(m)
        elif m.screen=='systems':self.systems(m)
        elif m.screen=='games':self.games(m)
        elif m.screen=='confirm':self.confirm(m)
        elif m.screen in ('scan','progress'):self.progress(m,now)
        elif m.screen=='done':self.done(m)
        self.footer(m)
    def card(self,x,y,c,active):
        s=self.s;s.panel(x,y,298,73,PANEL2 if active else PANEL,LILAC if active else BORDER)
        self.text(x+10,y+5,c.label,'heading',WHITE)
        self.text(x+287,y+8,c.state,'small',GREEN if c.label=='TF1' else MUTED,align='right')
        self.text(x+10,y+32,f'{c.free:,} MiB livres'.replace(',','.'),'bodybold',GREEN)
        self.text(x+287,y+34,f'{c.total//1024} GiB total','small',MUTED,align='right')
        s.fill(x+11,y+57,276,7,DIM);used=round(276*(c.total-c.free)/c.total)
        s.fill(x+11,y+57,used,7,PURPLE);s.fill(x+11+used,y+57,276-used,7,GREEN)
    def section(self,title,subtitle=''):
        self.text(16,161,title,'heading')
        if subtitle:self.text(16,190,subtitle,'small',MUTED,maxw=607)
    def row(self,x,y,w,h,label,subtitle,selected=False,mark=False,kind=None,tag=None):
        s=self.s;fill=PANEL2 if selected else PANEL
        s.panel(x,y,w,h,fill,PURPLE if selected else BORDER)
        if selected:s.fill(x,y,4,h,PURPLE)
        col=RED if kind=='delete' else WHITE;px=x+13
        if kind:self.icon(px,y+(h-20)//2,kind,RED if kind=='delete' else LILAC);px+=34
        if mark is not False:
            s.outline(px,y+(h-15)//2,15,15,LILAC if selected else DIM)
            if mark=='yes':
                s.fill(px+2,y+(h-15)//2+2,11,11,GREEN)
                s.line(px+3,y+(h-15)//2+7,px+6,y+(h-15)//2+10,BG)
                s.line(px+6,y+(h-15)//2+10,px+11,y+(h-15)//2+3,BG)
            px+=24
        right=106 if tag else 12
        self.text(px,y+3 if subtitle else y+(h-22)//2,label,'bodybold',col,maxw=x+w-px-right)
        if subtitle:self.text(px,y+24,subtitle,'small',MUTED,maxw=x+w-px-right)
        if tag:self.text(x+w-12,y+(h-22)//2,tag,'small',GREEN,align='right')
    def icon(self,x,y,kind,c):
        s=self.s
        if kind=='copy':s.outline(x+5,y,14,15,c);s.outline(x,y+5,14,15,c)
        elif kind=='move':
            s.line(x,y+10,x+20,y+10,c);s.line(x+13,y+3,x+20,y+10,c);s.line(x+13,y+17,x+20,y+10,c)
        else:
            s.outline(x+4,y+6,13,14,c);s.line(x,y+3,x+21,y+3,c);s.line(x+7,y,x+14,y,c)
            s.line(x+9,y+9,x+9,y+16,c);s.line(x+13,y+9,x+13,y+16,c)
    def home(self,m):
        self.section('GERENCIAR JOGOS','Escolha uma operação')
        for i,(name,desc,kind) in enumerate(ACTIONS):self.row(16,213+i*66,386,56,name,desc,m.cursor==i,kind=kind)
        self.s.panel(414,213,210,188,PANEL,BORDER);self.s.emblem(465,215,108)
        self.text(519,330,'CORVINO LAB','bodybold',GOLD,align='center')
        self.text(519,355,'SHA-256 • Saves protegidos','small',MUTED,align='center',maxw=195)
        self.text(519,377,'Nenhuma alteração real','small',GREEN,align='center')
    def direction(self,m):
        delete=m.action=='delete';self.section('ESCOLHER CARTÃO' if delete else 'ESCOLHER DIREÇÃO',m.action_label+' jogos')
        for i in range(2):
            src=m.cards[i];dst=m.cards[1-i]
            self.row(16,217+i*78,608,64,src.label if delete else src.label+'  →  '+dst.label,
                     'Origem da exclusão' if delete else f'Destino: {dst.free} MiB livres',m.cursor==i,kind=m.action)
        self.text(20,387,'A seleção será revisada antes de executar.','small',GREEN)
    def systems(self,m):
        self.section('BIBLIOTECAS',f'{m.src.label}  /  {m.action_label} jogos')
        for i,system in enumerate(m.systems):
            games=m.catalog[m.source][system]
            self.row(16,213+i*32,608,29,system,None,m.cursor==i,tag=f'{len(games)} '+('jogo' if len(games)==1 else 'jogos'))
        if not m.systems:self.text(24,230,'Nenhum jogo elegível neste cartão.','body',MUTED)
    def games(self,m):
        self.section(m.system.upper(),f'{m.src.label}  /  {m.action_label}  •  {m.count} selecionado(s)  •  {m.size} MiB')
        visible=6;top=min(max(0,m.cursor-visible//2),max(0,len(m.games)-visible))
        for row,i in enumerate(range(top,min(top+visible,len(m.games)))):
            g=m.games[i];self.row(16,214+row*30,608,28,g.name,None,m.cursor==i,mark='yes' if i in m.selected else 'no',tag=f'{g.size} MiB')
        self.text(20,402,f'{len(m.games)} jogos na biblioteca. X ou START revisa a seleção.','small',MUTED,maxw=604)
    def confirm(self,m):
        delete=m.action=='delete';blocked=m.blocked
        self.section({'copy':'CONFIRMAR CÓPIA?','move':'CONFIRMAR MOVIMENTAÇÃO?','delete':'CONFIRMAR EXCLUSÃO?'}[m.action],
                     f'{m.src.label}'+('' if delete else ' → '+m.dst.label)+'  •  '+f'{m.count} jogo(s) / {m.size} MiB')
        s=self.s;s.panel(16,213,608,160,PANEL,RED if delete else BORDER)
        self.text(28,221,f'{m.files} arquivo(s) selecionado(s)','bodybold',RED if delete else WHITE)
        for i,g in enumerate(m.selected_games[:2]):self.text(30,248+i*20,'• '+g.name,'small',MUTED,maxw=560)
        if m.count>2:self.text(30,289,f'+ {m.count-2} outro(s)','small',MUTED)
        self.text(28,311,'Saves, BIOS e configurações ficam preservados.','small',GREEN)
        warning='Confirmação explícita para excluir.' if delete else 'Mover só remove a origem após a verificação.' if m.action=='move' else 'Os originais ficam no cartão de origem.'
        self.text(28,333,warning,'small',GOLD)
        if blocked:self.text(28,352,'Conflito no destino: nenhum arquivo será sobrescrito.' if m.conflicts else 'Espaço insuficiente, incluindo reserva de 128 MiB.','small',RED)
        for i,label in enumerate(['CANCELAR','CONFIRMAR']):
            x=16+i*308;s.panel(x,382,300,40,PANEL2 if m.cursor==i else PANEL,RED if i==1 and delete and m.cursor==i else PURPLE if m.cursor==i else BORDER)
            self.text(x+150,389,label,'bodybold',DIM if i==1 and blocked else RED if i==1 and delete else WHITE,align='center')
    def progress(self,m,now):
        scan=m.screen=='scan';name,current,total,f,stage,n=m.progress(now)
        self.section('ANALISANDO BIBLIOTECA...' if scan else m.action_label.upper()+' JOGOS',
                     'Aguarde: preparando lista de sistemas' if scan else 'Operação simulada • Não desligue durante uma operação real')
        s=self.s;s.panel(16,213,608,198,PANEL,BORDER);self.text(28,225,f'ETAPA {stage} DE {n}','small',LILAC)
        self.text(28,250,name,'bodybold',WHITE,maxw=580);x=29;y=286;w=582;s.fill(x,y,w,20,(35,28,56))
        if total is None:
            length=100;offset=int((now*135)%(w+length))-length;left=max(0,offset);right=min(w,offset+length)
            if right>left:s.fill(x+left,y,right-left,20,PURPLE)
            self.text(29,312,'Processando… sem estimativa nesta etapa','small',MUTED)
        else:
            s.fill(x,y,w*current//max(1,total),20,PURPLE)
            self.text(611,312,f'{100*current//max(1,total)}%','bodybold',GOLD,align='right')
            unit=' sistemas' if scan else ' MiB' if 'transferência' in name else ' itens'
            self.text(29,315,f'{current} / {total}{unit}','small',MUTED)
        for i in range(n):
            ww=(582-5*(n-1))//n;s.fill(29+i*(ww+5),354,ww,7,GREEN if i<stage-1 else PURPLE if i==stage-1 else DIM)
        self.text(29,376,'B: cancelar a análise' if scan else 'Aguarde a conclusão. Controles bloqueados.','small',GREEN if scan else GOLD)
    def done(self,m):
        self.section('OPERAÇÃO CONCLUÍDA','Resultado de demonstração: nenhum arquivo real foi alterado')
        s=self.s;s.panel(16,214,608,197,PANEL,GREEN);self.text(320,232,'OK','title',GREEN,align='center')
        self.text(320,279,m.result,'heading',WHITE,align='center',maxw=578)
        count,size,files=m.completed;self.text(320,315,f'{count} jogo(s) • {size} MiB • {files} arquivo(s)','body',MUTED,align='center')
        self.text(320,353,'Saves preservados na simulação.','bodybold',GREEN,align='center')
        self.text(320,383,'Pressione A para voltar ao menu.','small',MUTED,align='center')
    def footer(self,m):
        s=self.s;s.line(16,433,624,433,BORDER)
        controls={'home':[('A','Abrir'),('↑↓','Navegar'),('SELECT','Sair')],
                  'direction':[('A','Escolher'),('B','Voltar'),('SELECT','Sair')],
                  'systems':[('A','Abrir'),('B','Voltar'),('SELECT','Sair')],
                  'games':[('A','Marcar'),('X/START','Revisar'),('B','Voltar'),('SELECT','Sair')],
                  'confirm':[('A','Escolher'),('B','Cancelar'),('SELECT','Sair')],
                  'scan':[('B','Cancelar'),('SELECT','Sair')],'progress':[],
                  'done':[('A','Menu'),('SELECT','Sair')]}[m.screen]
        x=18
        for key,label in controls:
            ww=max(23,self.s.measure(key,'small')+10);s.panel(x,444,ww,22,PANEL2,BORDER)
            self.text(x+ww//2,446,key,'small',GOLD,align='center')
            x+=ww+5;self.text(x,446,label,'small',MUTED);x+=self.s.measure(label,'small')+15
        if m.screen=='progress':self.text(18,446,'DEMONSTRAÇÃO / Nenhum cartão real está sendo modificado.','small',GOLD)
        else:self.text(623,446,'v0.1 GUI','small',DIM,align='right')
def self_test(sdl,out):
    out.mkdir(parents=True,exist_ok=True);m=Model();v=View(sdl)
    sdl.event_keys()
    for keycode,expected in ((1073741905,'DOWN'),(13,'A'),(ord('x'),'X'),(9,'EXIT')):
        event=bytearray(56);struct.pack_into('=I',event,0,0x300);struct.pack_into('=i',event,20,keycode)
        assert sdl.s.SDL_PushEvent(C.create_string_buffer(bytes(event)))==1
        assert expected in sdl.event_keys()
    def shot(name,now=0):v.draw(m,now);sdl.png(out/name);sdl.present()
    def key(k,t=0):m.key(k,t)
    shot('01-menu.png');key('A');assert m.screen=='direction';key('A');assert m.screen=='scan'
    m.tick(2.5);shot('02-analisando-biblioteca.png',2.5);key('B');assert m.screen=='direction'
    key('A',3);m.tick(10);assert m.screen=='systems';key('A');assert m.screen=='games'
    key('A');key('DOWN');key('A');assert m.count==2 and m.size==388;shot('03-selecao.png')
    key('X');assert m.screen=='confirm' and m.cursor==0;key('A');assert m.screen=='games' and m.count==2
    key('X');key('RIGHT');key('A',10);assert m.screen=='progress' and m.cards[1].free==547
    key('EXIT');key('B');assert not m.done and m.screen=='progress';m.tick(14.5);shot('04-progresso.png',14.5)
    m.tick(19.1);shot('07-sincronizacao.png',19.1);m.tick(30)
    assert m.screen=='done' and m.cards[1].free==159 and len(m.catalog[1]['PlayStation'])==2
    shot('05-resultado.png');key('A');assert m.screen=='home'
    key('DOWN');key('DOWN');key('A');key('DOWN');key('A',40);m.tick(47);key('A');key('A');key('X')
    assert m.action=='delete' and m.screen=='confirm';shot('06-exclusao.png')
    key('A');assert m.screen=='games';key('X');key('RIGHT');key('A',50);m.tick(70)
    assert m.screen=='done' and m.cards[1].free==387 and m.cards[0].free==1714 and len(m.catalog[1]['PlayStation'])==1
    m=Model();m.cards[1].free=10;m.key('A',0);m.key('A',0);m.tick(9);m.key('A',0);m.key('A',0)
    m.key('X',0);m.key('RIGHT',0);m.key('A',0);assert m.screen=='confirm';m.key('EXIT',0);assert m.done
    m=Model();m.cards[1].free=1024;m.key('DOWN',0);m.key('A',0);m.key('DOWN',0);m.key('A',0);m.tick(10)
    m.key('A',10);m.key('A',10);m.key('X',10);m.key('RIGHT',10);m.key('A',10);m.tick(40)
    assert m.screen=='done' and m.cards[1].free==1056 and not m.catalog[1]['Nintendo 64']
    assert any(g.name=='Pista Veloz' for g in m.catalog[0]['Nintendo 64'])
    m=Model();m.catalog[1]['PlayStation'].append(m.catalog[0]['PlayStation'][0])
    m.key('A',0);m.key('A',0);m.tick(10);m.key('A',10);m.key('A',10);m.key('X',10);m.key('RIGHT',10);m.key('A',10)
    assert m.screen=='confirm' and m.conflicts==['Aventura Lunar']
    print('PASS: real SDL renderer + 7 frames; keyboard SDL, scan/cancel, copy, reverse move, capacity/conflict guards, explicit delete, EXIT guarded.')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true')
    p.add_argument('--screenshot-dir',type=Path,default=Path('screenshots'));p.add_argument('--fullscreen',action='store_true')
    p.add_argument('--demo',action='store_true');args=p.parse_args()
    if not (args.demo or args.self_test):p.error('Specify --demo or --self-test')
    sdl=SDL(fullscreen=args.fullscreen)
    try:
        if args.self_test:self_test(sdl,args.screenshot_dir);return
        m=Model();v=View(sdl);start=time.monotonic();dirty=True;next_frame=0.0
        while not m.done:
            now=time.monotonic()-start;keys=sdl.event_keys();old=m.screen
            for key in keys:m.key(key,now)
            m.tick(now)
            if dirty or keys or old!=m.screen or (m.screen in ('scan','progress') and now>=next_frame):
                v.draw(m,now);sdl.present();next_frame=now+.1;dirty=False
            time.sleep(.045)
    finally:sdl.close()
if __name__=='__main__':main()
