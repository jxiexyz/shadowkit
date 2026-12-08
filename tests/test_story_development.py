import tempfile
import unittest
from pathlib import Path
from yaml import safe_dump
from core import orchestrator as studio
from core import story_development as development
from core.common import ROOT, config, load


class StoryDevelopmentTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cfg = config("project")

    def episode(self, name, source):
        ep = self.root / name
        ep.mkdir()
        studio.plan(ep, source, self.cfg)
        return ep

    def test_distinct_scripts_for_different_evidence(self):
        cases = [
            ("Dina mendengar bunyi ketukan.", "suara"),
            ("Pintu kamar terbuka di ujung lorong.", "ambang"),
            ("Sari menyapu jejak di tanah kebun.", "jejak"),
        ]
        openings = set()
        for i, (source, angle) in enumerate(cases):
            ep = self.episode(str(i), source)
            shots = load(ep / "shots.json")
            self.assertEqual(load(ep / "creative_brief.json")["selected"], angle)
            self.assertEqual(
                [s["narration"] for s in shots if s["narration"]], [source]
            )
            openings.add(development.opening(shots)["shot_type"])
        self.assertEqual(len(openings), 3)

    def test_feedback_changes_next_plan_and_snapshot_is_stable(self):
        source = "Lina mendengar ketukan."
        first = self.episode("first", source)
        first_shots = load(first / "shots.json")
        opening = development.opening(first_shots)
        development.record(
            first, "Profil menyembunyikan sumber suara.", opening["id"], True
        )
        second = self.episode("second", source)
        brief = load(second / "creative_brief.json")
        self.assertEqual(brief["history"][0]["lessons"][0]["shot"], opening["id"])
        self.assertNotEqual(
            development.opening(load(second / "shots.json"))["shot_type"],
            opening["shot_type"],
        )
        self.assertEqual(
            load(second / "story_comparison.json")["matching_last_line"], ["first"]
        )
        self.episode("third", "Ada jejak di kebun.")
        studio.plan(second, source, self.cfg)
        self.assertEqual(brief, load(second / "creative_brief.json"))

    def test_authored_treatment_controls_duration_order_and_location(self):
        ep = self.root / "authored"
        ep.mkdir()
        source = "Ibu berbisik dari dapur."
        story = studio.story_engine.analyze(source, self.cfg)
        treatment = {
            "source_hash": story["source_hash"],
            "beats": [
                {
                    "act": 4,
                    "line": "",
                    "dialogue": "Di sini.",
                    "weight": 3,
                    "layout": "reaction",
                    "direction": {
                        "location": "dapur",
                        "shot_type": "profile",
                        "movement": "static",
                    },
                },
                {"act": 6, "line": source, "layout": "empty"},
            ],
        }
        (ep / "treatment.yaml").write_text(safe_dump(treatment))
        studio.plan(ep, source, self.cfg)
        a, b = load(ep / "shots.json")
        self.assertEqual(
            (a["dialogue"], a["shot_type"], a["location"], b["location"]),
            ("Di sini.", "profile", "dapur", "dapur"),
        )
        self.assertGreater(a["frames"], 2 * b["frames"])
        self.assertEqual(
            a["frames"] + b["frames"], round(self.cfg["duration"] * self.cfg["fps"])
        )
        with self.assertRaisesRegex(ValueError, "versi cerita"):
            studio.plan(ep, "Cerita berbeda.", self.cfg)

    def test_original_demo_replans_identically(self):
        origin = ROOT / "episodes/kentongan_keempat"
        ep = self.root / "demo"
        ep.mkdir()
        for name in ["treatment.yaml", "direction.json"]:
            (ep / name).write_bytes((origin / name).read_bytes())
        studio.plan(
            ep, (origin / "story.txt").read_text(), load(origin / "project.yaml")
        )
        self.assertEqual(load(ep / "shots.json"), load(origin / "shots.json"))
