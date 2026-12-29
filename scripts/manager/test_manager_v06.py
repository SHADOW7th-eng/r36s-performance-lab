# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""Controller feedback/localization regression, verified against synthetic cards."""
import json,re,unicodedata,unittest
from unittest.mock import patch
import test_manager_v05 as base
import manager_native as n
import manager_backend as mb
import manager_search as sr
import manager_settings as ms
import manager_themes as th
import corvino_manager_gui as cg
from manager_i18n import WORDS,LOCALES,Raw,tr,LOCAL_PATTERNS
class Tests(unittest.TestCase):
    setUp=base.Fixture.setUp
    model=base.Fixture.model
    wait=base.Fixture.wait
    home=base.Fixture.home
    def test_home_visual_navigation(self):
        m=self.model()
        self.assertEqual(m.cursor,n.HOME_INDEX['copy'])
        for a in ('move','delete','restore','archive'):
            m.key('DOWN');self.assertEqual(m.cursor,n.HOME_INDEX[a])
        m.key('RIGHT');self.assertEqual(m.cursor,n.HOME_INDEX['search'])
        m.key('UP');self.assertEqual(m.cursor,n.HOME_INDEX['settings'])
        m.key('UP');self.assertEqual(m.cursor,n.HOME_INDEX['saves'])
        m.key('LEFT');self.assertEqual(m.cursor,n.HOME_INDEX['copy'])
        m.key('EXIT');self.assertTrue(m.done)
    def test_a_cycles_platform_without_read_and_y_discovers(self):
        (self.tf1/'new-library').mkdir();(self.tf1/'new-library/test.rom').write_bytes(b'x')
        with patch.object(sr,'index_cards',wraps=sr.index_cards) as scan:
            m=self.model();self.home(m,'search')
            m.key('DOWN');m.key('DOWN');m.key('A');self.assertEqual(m.screen,'search_menu')
            self.assertEqual(scan.call_count,0);self.assertEqual(m.search_platform,1)
            m.key('LEFT');self.assertEqual(m.search_platform,0)
            m.key('Y');self.wait(m,'search_menu')
            self.assertEqual(scan.call_count,1);self.assertIn('folder:new-library',m.search_platforms)
    def test_all_language_choices_persist_instantly(self):
        m=self.model()
        for lang in ms.LANGUAGES:
            self.home(m,'settings');m.key('A');self.assertEqual(m.screen,'language')
            for _ in range(len(ms.LANGUAGES)):
                if ms.LANGUAGES[m.cursor]==lang:break
                m.key('DOWN')
            m.key('A');self.assertEqual(m.language,lang);self.wait(m,'settings')
            if lang!='pt':self.assertEqual(ms.load(self.b),lang)
            m.key('B');self.assertEqual(m.screen,'home')
    def test_translation_key_template_glyph_coverage(self):
        font=json.loads((cg.ASSET_DIR/'glyphs.json').read_text(encoding='utf8'))
        for lang,words in LOCALES.items():
            self.assertFalse(set(WORDS)-set(words),lang)
            for _,key in LOCAL_PATTERNS:
                self.assertIn(key,words)
                self.assertEqual(sorted(re.findall(r'\{\d+\}',key)),sorted(re.findall(r'\{\d+\}',words[key])))
            missing=set(''.join(unicodedata.normalize('NFC',v) for v in words.values()))-set(font['small']['glyphs'])
            self.assertFalse(missing,(lang,missing))
            self.assertEqual(tr(lang,Raw('Mover')),'Mover')
            self.assertNotEqual(tr(lang,'PERMANENTE: sem desfazer!'),'PERMANENTE: sem desfazer!')
            self.assertIn('123',tr(lang,'Destino: 123 MiB livres'))
    def test_russian_keyboard_and_latin_toggle(self):
        (self.tf2/'Привет.txt').write_bytes(b'p')
        m=self.model();m.language='ru';self.home(m,'search')
        m.key('DOWN');m.key('DOWN');m.key('DOWN');m.key('A');self.wait(m,'search_keyboard')
        for char in 'ПРИВЕТ':
            i=m.keys().index(char);m.cursor=i;m.key('A')
        self.assertEqual(m.search_edit,'ПРИВЕТ')
        m.cursor=m.keys().index('LATIN');m.key('A');self.assertIn('A',m.keys())
        m.cursor=m.keys().index('CYRILLIC');m.key('A');self.assertIn('Ё',m.keys())
        m.key('X');self.assertEqual([h.name for h in m.search_results],['Привет.txt'])
    def test_vietnamese_accent_insensitive(self):
        (self.tf2/'Đường Việt.txt').write_bytes(b'p')
        index=sr.index_cards(self.b,('TF2',),base.Immediate())
        self.assertEqual([h.name for h in index.filter('DUONG VIET')],['Đường Việt.txt'])
    def test_action_colors_distinct_and_contrast(self):
        def lum(rgb):
            c=[v/255 for v in rgb];c=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c]
            return sum(a*b for a,b in zip(c,(.2126,.7152,.0722)))
        for theme in th.NAMES:
            pal=th.palette(theme);ac=th.action_colors(theme)
            colors=[ac[a] for a in ('copy','move','delete','restore','archive')]
            self.assertEqual(len(set(colors)),5)
            r=ac['delete'];self.assertGreater(r[0],r[1]);self.assertGreater(r[0],r[2])
            for c in colors:
                for bg in ('PANEL','PANEL2'):
                    self.assertGreaterEqual((lum(c)+.05)/(lum(pal[bg])+.05),4.5)
if __name__=='__main__':unittest.main()
