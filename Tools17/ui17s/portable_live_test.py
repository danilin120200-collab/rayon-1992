"""Portable fixture, no real game, launcher or music."""
import json
from pathlib import Path
import tempfile
import unittest

if __package__:
    from . import portable_live as p
else:
    import portable_live as p


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())


class Portable(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.base, self.build, self.out = root / 'old', root / 'test', root / 'new'
        self.stage = self.build / 'archive/Windows'
        for folder in (self.base / 'Game', self.stage):
            put(folder / p.ENGINE, b'fake engine')
            put(folder / p.CONFIG, b'fake config')
        put(self.base / p.LAUNCHER, b'MZ UI17Ready' + ' UI17Pause UI17Background'.encode('utf-16-le'))
        put(self.base / p.MUSIC, b'fixture')
        put(self.base / 'Game' / p.PAK, b'old')
        put(self.base / 'Game/Rayon1992/Saved/SaveGames/RayonSlot0.sav', b'progress')
        put(self.base / 'Game/Rayon1992/Cache/old.bin', b'cache')
        put(self.base / 'Game/Art/menu.jpg', b'asset')
        put(self.stage / p.PAK, b'new')
        graph = self.build / 'Rayon1992/SourceArt/Block16.dsl'
        put(graph, b'graph')
        sig = p.digest(graph)
        put(self.build / 'plan.json', dict(profile='player', candidate=dict(sha256=sig)))
        put(self.build / 'imported.json', dict(profile='player', verified=True, source=sig))
        put(self.build / 'checks.json', dict.fromkeys(p.CASES, 0))
        put(self.build / 'pak.json', dict(source=sig, pak_sha256=p.digest(self.stage / p.PAK)))

    def test_isolated_copy(self):
        p.mirror(self.base, self.build, self.out)
        self.assertEqual((self.base / 'Game' / p.PAK).read_bytes(), b'old')
        self.assertEqual((self.out / 'Game' / p.PAK).read_bytes(), b'new')
        for rel in (p.MUSIC, p.LAUNCHER, 'Game/Art/menu.jpg'):
            self.assertEqual((self.base / rel).read_bytes(), (self.out / rel).read_bytes())
        self.assertFalse(any(self.out.rglob('*.sav')))
        self.assertFalse(any(self.out.rglob('old.bin')))
        self.assertTrue(any(self.base.rglob('*.sav')))

    def test_reject_incompatible(self):
        for path, data in [
                (self.stage / p.PAK, b'changed since test'),
                (self.base / p.LAUNCHER, b'MZ 17R'),
                (self.stage / p.ENGINE, b'wrong'),
                (self.stage / p.CONFIG, b'wrong'),
                (self.build / 'checks.json', dict.fromkeys(p.CASES, 2)),
                (self.build / 'imported.json', dict(verified=False)),
                (self.base / 'Game/patch_P.pak', b'patch'),
                (self.stage / 'Rayon1992/content.ucas', b'iostore')]:
            with self.subTest(path=path):
                original = path.read_bytes() if path.exists() else None
                put(path, data)
                with self.assertRaises(ValueError):
                    p.mirror(self.base, self.build, self.out)
                self.assertFalse(self.out.exists())
                if original is None:
                    path.unlink()
                else:
                    put(path, original)

    def test_refuse_overlap_and_existing(self):
        for dest in (self.base / 'inside', self.build / 'inside', self.base.parent):
            with self.assertRaises(ValueError):
                p.mirror(self.base, self.build, dest)


if __name__ == '__main__':
    unittest.main()
