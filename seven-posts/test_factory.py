"""python3 -m unittest test_factory   Needs Chrome. Draws slides with known faults and checks each is named, and only those."""
import subprocess, sys, tempfile, unittest
from pathlib import Path
import factory

PAGE = "<!doctype html><style>html,body{{margin:0;width:1080px;height:1350px;overflow:hidden}}body{{background:#fff;color:#111;font-family:Arial,sans-serif}}p{{position:absolute;margin:0;left:100px;top:200px;font-size:60px}}</style>{}"


def faults(body):
    with tempfile.TemporaryDirectory() as folder:
        slide = Path(folder) / "1.html"
        slide.write_text(PAGE.format(body), encoding="utf-8")
        return factory.draw(slide)[1]


class Checks(unittest.TestCase):
    def test_good_slides_pass(self):
        for body in ('<p>Fine words</p>',
                     '<p style="top:34px;font-size:300px;line-height:1">$9</p>',                                   # tall line box, letters clear of the edge
                     '<p style="font-size:200px;line-height:.8">Two<br>lines</p>',                                 # tight headline
                     '<div style="position:absolute;inset:0;background:#123"></div><p style="color:#fff">On a panel</p>',
                     '<svg style="position:absolute" width="1080" height="1350"><rect width="1080" height="1350" fill="#123"/></svg><p style="color:#fff">On a shape</p>',
                     '<p>Under paper</p><div style="position:absolute;left:80px;top:180px;width:700px;height:200px;background:#fd6"><p style="left:20px;top:20px">Over paper</p></div>'):
            self.assertEqual(faults(body)["bad"], [], body)

    def test_real_faults_are_named(self):
        for body, words in (('<p style="left:900px">Runs off the page</p>', "right by"),
                            ('<p style="top:-10px">Too high</p>', "top by"),
                            ('<p style="font-size:20px">Tiny</p>', "unreadable"),
                            ('<p style="color:#ddd">Pale</p>', "hard to read"),
                            ('<div style="position:absolute;inset:0;background:#123"></div><p>Dark on a dark panel</p>', "hard to read"),
                            ('<p>First line</p><p style="top:215px">Second line</p>', "sits on top of"),
                            ('<p style="height:30px;overflow:hidden">Sliced</p>', "clipped"),
                            ('<p>Words</p><img src="nope.jpg">', "photo missing"),
                            ('<p style="font-family:Nosuchfont,serif">Words</p>', "did not load")):
            self.assertIn(words, " ".join(faults(body)["bad"]), body)

    def test_words_are_counted_once(self):
        self.assertEqual(faults("<p>One two<br>three four<br>five</p>")["words"], 5)

    def test_part_render_keeps_other_faults(self):
        import contextlib, io, json
        with tempfile.TemporaryDirectory() as folder:
            root, copies = Path(folder), {"url": "https://example.com/1", "views": 9}
            for name, body in (("one", '<p style="font-size:20px">Tiny</p>'), ("two", '<p style="font-family:Georgia">Fine</p>')):
                (root / name).mkdir()
                for n in (1, 2, 10):
                    (root / name / f"{n}.html").write_text(PAGE.format(body), encoding="utf-8")
            (root / "set.json").write_text(json.dumps([{"id": i, "format": i, "reader": "x", "caption": "x", "copies": copies} for i in ("one", "two")]), encoding="utf-8")
            args = type("A", (), {"folder": str(root), "posts": ["two"]})
            for _ in range(2):   # first run has nothing drawn yet, second only redraws "two"
                said = io.StringIO()
                with self.assertRaises(SystemExit), contextlib.redirect_stdout(said):
                    factory.render(args)
                self.assertIn("one/10: ", said.getvalue())
            self.assertTrue((root / "one" / "10.png").exists())
            self.assertEqual([f.stem for f in factory.numbered(root / "one")], ["1", "2", "10"])


if __name__ == "__main__":
    unittest.main()
