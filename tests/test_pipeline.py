import tempfile, unittest
from pathlib import Path
from core.common import config, load, validate
from core.story_engine import analyze
from core.screenplay_engine import screenplay
from core.shot_planner import plan
from core.quality_control import timeline
from core.camera_engine import gate
from core.character_engine import bible, puppet
from core.subtitle_engine import pages, stamp
from core.render_engine import dimensions
from core.orchestrator import approve, require
from providers.adapter import invoke


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.c = config("project")
        self.source = "# Bunyi bambu\nDi hutan bambu, Tini berhenti. Ia berkata, “Tunggu.” Kemudian lampu itu padam."
        self.story = analyze(self.source, self.c)
        self.shots, self.scenes = plan(screenplay(self.story, self.c), self.c)

    def test_integer_timeline(self):
        timeline(self.shots, self.c)
        self.shots[-1]["frames"] += 1
        with self.assertRaises(ValueError):
            timeline(self.shots, self.c)

    def test_preserve_story(self):
        self.assertEqual(self.story["title"], "Bunyi bambu")
        self.assertIn("Tunggu.", [s["dialogue"] for s in self.shots])
        self.assertIn("hutan_bambu", [s["location"] for s in self.shots])

    def test_empty(self):
        for text in ["", "  ", "# Judul"]:
            with self.assertRaises(ValueError):
                analyze(text, self.c)

    def test_schema(self):
        import jsonschema

        with self.assertRaises(jsonschema.ValidationError):
            validate("shot", dict(self.shots[0], action="typo"))

    def test_overscan(self):
        for ratio in [16 / 9, 9 / 16, 1]:
            for s in self.shots:
                for u in [0, 0.5, 1]:
                    l, t, r, b = gate(s, u, 1.6, ratio, 1)
                    self.assertTrue(0 <= l < r <= 1080.01 and 0 <= t < b <= 608.01)

    def test_aspects(self):
        for quality in ("low", "standard", "high"):
            w, h = dimensions(dict(self.c, quality=quality))
            self.assertEqual(w * 16, h * 9)
        for override in (
            {"aspect": "1:1"},
            {"aspect": "16:9"},
            {"resolution": [720, 720]},
            {"resolution": [1920, 1080]},
        ):
            with self.assertRaises(ValueError):
                dimensions(dict(self.c, **override))

    def test_rig_parts(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            puppet(bible(self.c)[0], parts=p)
            pivots = load(p / "pivots.json")
            self.assertGreater(len(pivots), 15)
            self.assertTrue(all((p / (name + ".png")).exists() for name in pivots))

    def test_hold_and_walk(self):
        p = bible(self.c)[0]
        self.assertEqual(
            puppet(p, "freeze", 0).tobytes(), puppet(p, "freeze", 1).tobytes()
        )
        self.assertNotEqual(
            puppet(p, "walk", 0).tobytes(), puppet(p, "walk", 0.24).tobytes()
        )

    def test_subtitles(self):
        cues = [dict(start=1.25, end=4.5, text="kata " * 65)]
        blocks = pages(cues, self.c)
        self.assertEqual(blocks[0][0], 1.25)
        self.assertEqual(blocks[-1][1], 4.5)
        self.assertTrue(all(len(t.splitlines()) <= 2 for _, _, t in blocks))
        self.assertEqual(stamp(59.9998), "00:01:00.000")

    def test_translation(self):
        c = dict(self.c, subtitle_translation={"Ketuk.": "Knock."})
        self.assertEqual(
            pages([dict(start=0, end=1, text="Ketuk.")], c)[0][2], "Ketuk.\nKnock."
        )

    def test_gates(self):
        with tempfile.TemporaryDirectory() as folder:
            ep = Path(folder)
            (ep / "approvals").mkdir()
            for name in ["shots.json", "characters.json", "project.yaml"]:
                (ep / name).write_text("{}")
            c = dict(self.c, approval_mode="manual")
            with self.assertRaises(ValueError):
                require(ep, c, "script")
            approve(ep, "script")
            require(ep, c, "script")
            (ep / "shots.json").write_text("[]")
            with self.assertRaises(ValueError):
                require(ep, c, "script")

    def test_provider_permissions(self):
        with self.assertRaises(ValueError):
            invoke(self.c, "image", {}, "unused")
        with self.assertRaises(ValueError):
            invoke(
                dict(self.c, allow_external=True, budget_limit=10),
                "image",
                {},
                "unused",
            )

    def test_provider_protocol(self):
        import sys

        program = 'import sys,json,pathlib; q=json.load(sys.stdin);pathlib.Path(q["output"]).write_text(q["kind"])'
        c = dict(
            self.c,
            allow_external=True,
            external_command=[sys.executable, "-c", program],
        )
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "out.txt"
            invoke(c, "screenplay", {}, out)
            self.assertEqual(out.read_text(), "screenplay")


if __name__ == "__main__":
    unittest.main()
