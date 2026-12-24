"""Portable regression tests on the actual 17R source. No Unreal imports."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import unittest

if __package__:
    from . import startup, startup_index
else:
    import startup
    import startup_index

SRC = Path(__file__).resolve().parents[2] / 'Rayon1992' / 'SourceArt' / 'Block16.dsl'
HASH = '71d0e7c426ab57f4d827e6ec20b96952809f5c01763f1e91707cfc4cb1b2b0d6'


def begin(source):
    a, b, _ = startup.begin_play(source)
    return source[a:b]


class CookCopy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = SRC.read_text(encoding='utf-8-sig')
        cls.qa = startup.transform(cls.src, profile='qa')
        cls.player = startup.transform(cls.src)
        cls.original = begin(cls.src)
        cls.release = begin(cls.player)
        cls.is_17r = hashlib.sha256(cls.src.encode()).hexdigest() == HASH

    def test_reference_graph(self):
        if not self.is_17r:
            self.skipTest('17R-specific counts')
        self.assertEqual(len(startup._ROUTES), 80)
        self.assertEqual(self.original.count('KismetSystemLibrary.Delay'), 1377)
        self.assertEqual(self.release.count('KismetSystemLibrary.Delay'), 56)
        self.assertEqual(len(self.release.encode()), 92041)
        self.assertEqual(len(startup_index.candidates(self.player)), 213)
        self.assertEqual(self.release.count('KismetStringLibrary.Contains'), 11)

    def test_no_ui_or_slot_writes(self):
        # The authoring source remains intact even for a UI not yet on GitHub.
        self.assertEqual(SRC.read_text(encoding='utf-8-sig'), self.src)
        for out in (self.player, self.qa):
            _, end, _ = startup.begin_play(out)
            self.assertEqual(self.src[startup.begin_play(self.src)[1]:], out[end:])
            for marker in ('Begin', 'Actors', 'Audio', 'Ready'):
                self.assertEqual(out.count('"17S.Boot.' + marker + '"'), 1)
            for token in ('RayonContinue', 'RayonNew', 'RayonSlot', 'RayonSaves14',
                          'RayonWay', 'RayonMenu', 'RayonReload', 'RayonDemo',
                          'RayonBench', '"RayonWalk"', 'RayonRoom', 'RayonRecord',
                          'GameplayStatics.LoadGameFromSlot', 'GameplayStatics.SaveGameToSlot',
                          'World15.Visible', 'KismetSystemLibrary.GetGameUserSettings'):
                self.assertEqual(self.src.count(token), out.count(token), token)

    def test_qa_keeps_every_command(self):
        _, _, rows = startup.begin_play(self.src)
        for a, b in rows:
            self.assertIn(self.src[a:b], self.qa)
        keys = re.compile(r'GetCommandLine`\) "(Rayon(?:Key\w_\w|Gain\d+))"\) \(set')
        self.assertEqual(keys.findall(self.src), keys.findall(self.player))
        if self.is_17r:
            self.assertEqual(len(keys.findall(self.src)), 231)
        for a, b in startup.begin_play(self.player)[2]:
            form = self.player[a:b]
            if not form.startswith('(if (`KismetStringLibrary.Contains`'):
                continue
            prefix = re.search(r'"(Rayon\w+)" false false\)', form)
            self.assertIsNotNone(prefix)
            self.assertTrue(keys.findall(form))
            for key in keys.findall(form):
                self.assertTrue(key.lower().startswith(prefix[1].lower()))

    def test_preserve_local_edits_unknown_switch_and_nested_strings(self):
        switch = '(if (`KismetSystemLibrary.ParseParam` (`KismetSystemLibrary.GetCommandLine`) '
        original = switch + '"RayonCrush")'
        changed = original + '\n(`KismetSystemLibrary.PrintString` "))) new UI" false true)'
        extra = switch + '"RayonNewUI") (set `self.NavTest` true))'
        src = self.src.replace(original, extra + '\n' + changed, 1)
        if src == self.src:
            self.skipTest('Crush test route already removed')
        result = startup.transform(src.replace('\n', '\r\n'))
        self.assertIn(extra, result)
        self.assertIn(changed.replace('\n', '\r\n'), result)
        if self.is_17r:
            self.assertNotIn('"RayonDistrict17R"', result)

    def test_keep_and_invalid_input(self):
        if self.is_17r:
            out = startup.transform(self.src, keep=('RayonCockpit', 'Board'))
            for tag in ('Cockpit', 'Board'):
                self.assertIn('"Rayon' + tag + '"', out)
        for source in (self.player, self.src + ')', self.src + '"oops',
                       self.src + self.original, ''):
            with self.assertRaises(ValueError):
                startup.transform(source)
        with self.assertRaises(ValueError):
            startup.transform(self.src, keep=['NotASwitch'])
        with self.assertRaises(ValueError):
            startup.transform(self.src, profile='bad')

    def test_index_preserves_all_fallbacks_and_target_fields(self):
        entries = startup_index.candidates(self.player)
        self.assertGreater(len(entries), 0)
        new = startup_index._rewrite(self.player, entries)
        self.assertEqual(new.count('17S.Index.Fallback.'), len(entries))
        self.assertEqual(new.count('BlockIndex17S_'), 1)
        self.assertEqual(new[startup.begin_play(new)[1]:], self.player[startup.begin_play(self.player)[1]:])
        original = Counter(re.findall(r'\(set `self\.(\w+)`', self.player))
        after = Counter(re.findall(r'\(set `self\.(\w+)`', new))
        self.assertEqual(after - original, Counter(x.field for x in entries))
        for i, e in enumerate(entries):
            self.assertIn(self.player[e.start:e.end], new)
            self.assertRegex(new, rf'"{e.tag}"\) \(set `self\.{e.field}` .* {i}\)\)')

    def test_index_excludes_duplicates_foreign_and_editor_only_actors(self):
        class Actor:
            def __init__(self, tag, editor=False, here=True):
                self.attrs = {'tags': [tag], 'is_editor_only_actor': editor}
                self.here = here

            def get_editor_property(self, key):
                return self.attrs[key]

            def get_path_name(self):
                return '/Game/Street/Block.Block:PersistentLevel.Test' if self.here else 'OtherMap'

        a, b, c, d = startup_index.candidates(self.player)[:4]
        one = Actor(a.tag.swapcase())
        entries, refs = startup_index._collect(self.player, [
            one, Actor(b.tag), Actor(b.tag), Actor(c.tag, editor=True),
            Actor(d.tag, here=False)])
        self.assertEqual(entries, [a])
        self.assertEqual(refs, [one])
        with self.assertRaises(ValueError):
            startup_index._rewrite(self.player, [])


if __name__ == '__main__':
    unittest.main()
