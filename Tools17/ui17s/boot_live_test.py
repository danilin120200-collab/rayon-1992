"""Run against the 17S authoring graph, optionally set RAYON_17S_DSL to its path."""
import hashlib
import os
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import boot_live, startup
else:
    import boot_live
    import startup

_DEFAULT = Path(__file__).resolve().parent / 'live17s' / 'Block16.dsl'
_HASH = '2cfad8e64482d2f25a3df97fe35e451ce46cb29a423174bde6f3e52e52150998'


def _forms(source):
    return [source[a:b] for a, b in startup.begin_play(source)[2]]


class LiveBoot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = Path(os.environ.get('RAYON_17S_DSL', _DEFAULT)).read_text('utf-8-sig')
        cls.player = boot_live.transform(cls.src)
        cls.qa = boot_live.transform(cls.src, 'qa')

    def test_reference_sizes(self):
        if hashlib.sha256(self.src.encode()).hexdigest() != _HASH:
            self.skipTest('17S reference counts only')
        for src, size, delays in ((self.src, 332384, 1377), (self.player, 63552, 56),
                                  (self.qa, 332641, 1377)):
            start, end, _ = startup.begin_play(src)
            self.assertEqual(len(src[start:end].encode()), size)
            self.assertEqual(src.count('KismetSystemLibrary.Delay'), delays)
        self.assertEqual(len(_forms(self.qa)) - len(_forms(self.player)), 80)

    def test_save_map_settings_and_scenarios(self):
        for out in (self.player, self.qa):
            self.assertEqual(self.src[startup.begin_play(self.src)[1]:],
                             out[startup.begin_play(out)[1]:])
            for name in ('Bench', 'Menu', 'Reload', 'Way', 'Way134', 'Saves14',
                         'Continue', 'Settings17', 'Atlas17S', 'AtlasMovie17S',
                         'Panels17S', 'PrefsCheck17S'):
                token = f'"Rayon{name}"'
                self.assertGreater(self.src.count(token), 0)
                self.assertEqual(out.count(token), self.src.count(token), token)
            for api in ('SaveGameToSlot', 'LoadGameFromSlot', 'OpenLevel',
                        'SpawnSound2D', 'SetGamePaused'):
                self.assertEqual(out.count(api), self.src.count(api), api)
            # The Fleet automation has one private ParkedN142 probe.
            # All normal bindings must stay in the same execution order.
            def lookups(graph):
                return [form for form in _forms(graph) if form.startswith('(bind ')
                        and 'GetAllActorsWithTag' in form]
            self.assertEqual(lookups(out), lookups(self.src))
        self.assertEqual(_forms(self.src), [x for x in _forms(self.qa)
                                             if '"17S.Boot.' not in x])

    def test_local_changes_and_duplicates_survive(self):
        form = next(f for f in _forms(self.src) if startup._switch(f) == 'Crush')
        edit = form[:-1] + '\n(`KismetSystemLibrary.PrintString` "local )" false true))'
        src = self.src.replace(form, form + '\n' + edit, 1).replace('\n', '\r\n')
        result = boot_live.transform(src).replace('\r\n', '\n')
        self.assertIn(form + '\n' + edit, result)
        self.assertIn(edit, boot_live.transform(self.src.replace(form, edit, 1)))

    def test_reject_unsafe_edits(self):
        for src in (self.player, self.src[:-4], self.src.replace('"RayonWay"', '"other"')):
            with self.assertRaises(ValueError):
                boot_live.transform(src)
        with patch.object(startup, 'transform', return_value=self.player.replace(
                '"RayonSettings17"', '"wrong"', 1)):
            with self.assertRaisesRegex(ValueError, 'statements'):
                boot_live.transform(self.src)


if __name__ == '__main__':
    unittest.main()
