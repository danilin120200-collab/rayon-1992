import unittest
from pathlib import Path
import hud
import adapt_existing
import startup

src=(Path(__file__).resolve().parents[2]/'Rayon1992/SourceArt/Block16.dsl').read_text('utf-8-sig')

class GameIntegration(unittest.TestCase):
    def test_native(self):
        for profile in ('player','qa'):
            s=hud.make(src,profile)
            self.assertNotIn('r.PostProcessAAQuality',s)
            self.assertIn('NativeSave17S',s)
            self.assertIn('NativeHideMini17S',s)
            self.assertEqual(s.count('GameplayStatics.SaveGameToSlot'),src.count('GameplayStatics.SaveGameToSlot')+1)
            self.assertEqual(s.count('GameplayStatics.LoadGameFromSlot'),src.count('GameplayStatics.LoadGameFromSlot'))
            self.assertEqual(s.count('GameplayStatics.SetGamePaused'),2)
            self.assertEqual(s.count('World15.Visible'),1)
            self.assertEqual(s.count('KismetSystemLibrary.Delay'),56 if profile=='player' else 1377)
            self.assertIn('route17sCM',s)
            startup.begin_play(s)
    def test_modified_hud(self):
        marker='(event '+chr(96)+'self.ReceiveDrawHUD'
        changed=src.replace('Сохранить игру','Записать в ячейку')
        with self.assertRaises(ValueError):hud.make(changed)
        other=adapt_existing.prepare(changed)
        self.assertIn('Записать в ячейку',other)
        self.assertNotIn('NativeSave17S',other)
        self.assertEqual(changed.count('StoryVersion'),other.count('StoryVersion'))
        boot=adapt_existing.prepare(changed,include_navigation=False)
        self.assertEqual(hud.clean_aa(changed.split(marker)[1]),boot.split(marker)[1])
    def test_mismatch_refused(self):
        with self.assertRaises(ValueError):
            adapt_existing.prepare(src.replace('World15.Visible','changed'))
        with self.assertRaises(ValueError):
            adapt_existing.prepare(src.replace('8755.0','8755.2'))

if __name__=='__main__':unittest.main()
