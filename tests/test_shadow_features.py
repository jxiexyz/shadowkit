import tempfile
import unittest
from pathlib import Path
import yaml
from PIL import Image
from core import orchestrator as studio
from core.common import config, load, save
from core.animation_engine import pose
from core.camera_engine import gate
from core.character_engine import bible, make_character, parts_catalog, puppet
from core.environment_engine import build
from core.render_engine import Stage
from core.shot_planner import plan
from core.story_engine import analyze
from core.subtitle_engine import styled_pages


class ShadowNarrativeFeaturesTest(unittest.TestCase):
    def setUp(self):
        self.cfg = config("project")

    def test_new_poses_animate_and_render(self):
        actor, _ = bible(self.cfg)
        for act in ("sit_shock", "pull_cloth", "peek", "talk_gesture"):
            p0 = pose(act, 0.0)
            p1 = pose(act, 0.7)
            self.assertNotEqual(p0, p1)
            img = puppet(actor, act, 0.5)
            self.assertEqual(img.mode, "RGBA")
            self.assertIsNotNone(img.getbbox())

    def test_modular_character_parts_produce_distinct_silhouettes(self):
        cat = parts_catalog()
        thomas = make_character(
            "ELDER_THOMAS",
            "Elder Thomas",
            kind="human",
            build="adult",
            headgear="skullcap",
            outfit="wrap_shirt",
            prop="broom",
        )
        clara = make_character(
            "MRS_CLARA",
            "Mrs. Clara",
            kind="human",
            build="slim",
            headgear="headscarf",
            outfit="long_robe",
            prop="none",
        )
        shroud = make_character("BOUND_SHROUD", "Bound Shroud", kind="bound_shroud", prop="none")
        faceless = make_character(
            "FACELESS", "Faceless Figure", kind="faceless_figure", pattern="plaid", prop="none"
        )
        img_thomas = puppet(thomas, "sweep", 0.3)
        img_clara = puppet(clara, "peek", 0.3)
        img_shroud = puppet(shroud, "motionless", 0.0)
        img_faceless = puppet(faceless, "motionless", 0.0)
        self.assertNotEqual(img_thomas.tobytes(), img_clara.tobytes())
        self.assertNotEqual(img_shroud.tobytes(), img_faceless.tobytes())
        for h in cat["headgear"]:
            c = make_character("TEST_" + h.upper(), "Test", headgear=h, prop="none")
            self.assertIsNotNone(puppet(c, "stand", 0).getbbox())
        for prop in cat["props"]:
            c = make_character("PROP_" + prop.upper(), "Test", prop=prop)
            self.assertIsNotNone(puppet(c, "stand", 0).getbbox())

    def test_auto_cast_and_custom_cast_yaml_multi_character(self):
        source = (
            "# The One Sitting on the Stump\n"
            "Mr. Thomas sweeps the yard in front of the tree stump. "
            "A plaid wrap figure without a face is sitting still. "
            "Mrs. Clara peeks from behind the doorway."
        )
        story = analyze(source, self.cfg)
        cast = bible(dict(self.cfg, actor_name="Mr. Thomas"), story=story)
        ids = {p["id"] for p in cast}
        self.assertIn("MRS_CLARA", ids)
        lead = next(p for p in cast if p["id"] == self.cfg["actor_id"])
        entity = next(p for p in cast if p["id"] == self.cfg["entity_id"])
        clara = next(p for p in cast if p["id"] == "MRS_CLARA")
        self.assertEqual(lead["headgear"], "skullcap")
        self.assertEqual(lead["prop"], "broom")
        self.assertEqual(clara["headgear"], "headscarf")
        self.assertEqual(entity["kind"], "faceless_figure")

        # Verify custom cast.yaml with 3+ characters plans and renders cleanly
        with tempfile.TemporaryDirectory() as tmp:
            ep = Path(tmp) / "custom_ep"
            ep.mkdir()
            custom_cast = [
                make_character("MR_THOMAS", "Mr. Thomas", headgear="skullcap", outfit="wrap_shirt", prop="broom"),
                make_character("MRS_CLARA", "Mrs. Clara", headgear="headscarf", outfit="long_robe", prop="none"),
                make_character("WATCHER", "Stump Watcher", kind="plaid_shroud", pattern="plaid", prop="none"),
            ]
            (ep / "cast.yaml").write_text(yaml.safe_dump({"characters": custom_cast}))
            treatment = {
                "source_hash": story["source_hash"],
                "beats": [
                    {
                        "act": 2,
                        "line": "Mr. Thomas sweeps while Mrs. Clara peeks.",
                        "layout": "routine",
                        "direction": {
                            "characters": ["MR_THOMAS", "MRS_CLARA", "WATCHER"],
                            "location": "tree_stump",
                        },
                    }
                ],
            }
            (ep / "treatment.yaml").write_text(yaml.safe_dump(treatment))
            studio.plan(ep, source, self.cfg)
            shots = load(ep / "shots.json")
            self.assertEqual(shots[0]["characters"], ["MR_THOMAS", "MRS_CLARA", "WATCHER"])
            build(ep / "assets/tree_stump/dusk", "tree_stump", self.cfg, "dusk")
            frame = Stage(ep, shots[0], self.cfg, (180, 320)).frame(0.5)
            self.assertEqual(frame.size, (180, 320))

    def test_vo_to_view_rules_and_new_layouts(self):
        rows = [
            {"act": 0, "line": "", "layout": "teaser"},
            {"act": 1, "line": "", "layout": "title"},
            {"act": 2, "line": "Mrs. Clara peeks from behind the door.", "layout": "routine"},
            {"act": 3, "line": "Mr. Thomas pulls the cloth.", "layout": "encounter"},
            {"act": 4, "line": "He slumps to the ground.", "layout": "reaction"},
            {"act": 6, "line": "The broom shadow halts at the door crack.", "layout": "aftermath"},
            {"act": 6, "line": "Thank you for the story.", "layout": "host_outro"},
            {"act": 7, "line": "", "layout": "end"},
        ]
        shots, _ = plan(rows, self.cfg)
        self.assertEqual(shots[0]["layout"], "teaser")
        self.assertEqual(shots[2]["action"], "peek")
        self.assertEqual(shots[2]["shot_type"], "doorway_frame")
        self.assertEqual(shots[3]["action"], "pull_cloth")
        self.assertEqual(shots[3]["shot_type"], "two_shot")
        self.assertEqual(shots[3]["movement"], "slow_push")
        self.assertEqual(shots[4]["action"], "sit_shock")
        self.assertEqual(shots[5]["shot_type"], "low_insert")
        self.assertIn("door_spill", shots[5]["background_action"])
        self.assertIn("shadow_sweep", shots[5]["background_action"])
        self.assertEqual(shots[6]["action"], "talk_gesture")
        self.assertEqual(shots[6]["movement"], "slow_push")

    def test_stage_renders_new_framings_effects_and_speaker_subtitles(self):
        with tempfile.TemporaryDirectory() as tmp:
            ep = Path(tmp)
            save(ep / "characters.json", bible(self.cfg))
            build(ep / "assets/village_road/dusk", "village_road", self.cfg, "dusk")
            build(ep / "assets/village_road/night", "village_road", self.cfg, "night")
            rows = [
                {
                    "act": 2,
                    "line": "Mrs. Clara peeks at the door.",
                    "dialogue": "Enough, Thomas.",
                    "layout": "routine",
                    "direction": {"speaker": "Mrs. Clara"},
                },
                {
                    "act": 3,
                    "line": "The figure stands still ahead.",
                    "layout": "encounter",
                    "direction": {"movement": "reverse_focus"},
                },
                {
                    "act": 6,
                    "line": "The broom stops at the door crack.",
                    "layout": "aftermath",
                },
            ]
            shots, _ = plan(rows, self.cfg)
            cues = [
                {
                    "shot": shots[0]["id"],
                    "start": shots[0]["start"],
                    "end": shots[0]["start"] + shots[0]["duration"],
                    "text": "Enough, Thomas.",
                    "kind": "dialogue",
                    "speaker": "Mrs. Clara",
                }
            ]
            styled = styled_pages(cues, self.cfg)
            self.assertEqual(styled[0][3], "Mrs. Clara")
            self.assertEqual(styled[0][4], "dialogue")

            for s in shots:
                stage = Stage(ep, s, self.cfg, (180, 320), cues)
                frame = stage.frame(s["duration"] * 0.5)
                self.assertIsInstance(frame, Image.Image)
                self.assertEqual(frame.size, (180, 320))
                l, t, r, b = gate(s, 0.5, 1.0, 9 / 16, 1.0)
                self.assertTrue(0 <= l < r <= 1080 and 0 <= t < b <= 608)


if __name__ == "__main__":
    unittest.main()
