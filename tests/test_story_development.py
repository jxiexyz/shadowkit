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
            ("Dina hears the sound of knocking.", "sound"),
            ("The bedroom door opens at the end of the hallway.", "threshold"),
            ("Clara sweeps tracks across the garden ground.", "tracks"),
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
        source = "Lina hears a knock."
        first = self.episode("first", source)
        first_shots = load(first / "shots.json")
        opening = development.opening(first_shots)
        development.record(
            first, "Profile hides the source of the sound.", opening["id"], True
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
        self.episode("third", "There are tracks in the garden.")
        studio.plan(second, source, self.cfg)
        self.assertEqual(brief, load(second / "creative_brief.json"))

    def test_authored_treatment_controls_duration_order_and_location(self):
        ep = self.root / "authored"
        ep.mkdir()
        source = "Mother whispers from the kitchen."
        story = studio.story_engine.analyze(source, self.cfg)
        treatment = {
            "source_hash": story["source_hash"],
            "beats": [
                {
                    "act": 4,
                    "line": "",
                    "dialogue": "Over here.",
                    "weight": 3,
                    "layout": "reaction",
                    "direction": {
                        "location": "kitchen",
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
            ("Over here.", "profile", "kitchen", "kitchen"),
        )
        self.assertGreater(a["frames"], 2 * b["frames"])
        self.assertEqual(
            a["frames"] + b["frames"], round(self.cfg["duration"] * self.cfg["fps"])
        )
        with self.assertRaisesRegex(ValueError, "story version"):
            studio.plan(ep, "A different story.", self.cfg)

    def test_original_demo_replans_identically(self):
        origin = ROOT / "episodes/the_fourth_knock"
        ep = self.root / "demo"
        ep.mkdir()
        for name in ["treatment.yaml", "direction.json"]:
            (ep / name).write_bytes((origin / name).read_bytes())
        studio.plan(
            ep, (origin / "story.txt").read_text(), load(origin / "project.yaml")
        )
        self.assertEqual(load(ep / "shots.json"), load(origin / "shots.json"))
