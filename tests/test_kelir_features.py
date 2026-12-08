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


class KelirNarrativeFeaturesTest(unittest.TestCase):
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
        pak = make_character(
            "PAK_SUKIR",
            "Pak Sukir",
            kind="human",
            build="adult",
            headgear="peci",
            outfit="sarung_kemeja",
            prop="broom",
        )
        bu = make_character(
            "BU_PARMI",
            "Bu Parmi",
            kind="human",
            build="slim",
            headgear="hijab",
            outfit="gamis_rok",
            prop="none",
        )
        pocong = make_character("POCONG", "Pocong", kind="pocong", prop="none")
        tanpa_wajah = make_character(
            "TANPA_WAJAH", "Tanpa Wajah", kind="tanpa_wajah", pattern="plaid", prop="none"
        )
        img_pak = puppet(pak, "sweep", 0.3)
        img_bu = puppet(bu, "peek", 0.3)
        img_pocong = puppet(pocong, "motionless", 0.0)
        img_tw = puppet(tanpa_wajah, "motionless", 0.0)
        self.assertNotEqual(img_pak.tobytes(), img_bu.tobytes())
        self.assertNotEqual(img_pocong.tobytes(), img_tw.tobytes())
        for h in cat["headgear"]:
            c = make_character("TEST_" + h.upper(), "Test", headgear=h, prop="none")
            self.assertIsNotNone(puppet(c, "stand", 0).getbbox())
        for prop in cat["props"]:
            c = make_character("PROP_" + prop.upper(), "Test", prop=prop)
            self.assertIsNotNone(puppet(c, "stand", 0).getbbox())

    def test_auto_cast_and_custom_cast_yaml_multi_character(self):
        source = (
            "# Yang Duduk di Tunggul\n"
            "Pak Sukir menyapu halaman di depan tunggul. "
            "Sosok bersarung kotak tanpa wajah duduk diam. "
            "Bu Parmi mengintip dari balik pintu."
        )
        story = analyze(source, self.cfg)
        cast = bible(dict(self.cfg, actor_name="Pak Sukir"), story=story)
        ids = {p["id"] for p in cast}
        self.assertIn("BU_PARMI", ids)
        lead = next(p for p in cast if p["id"] == self.cfg["actor_id"])
        entity = next(p for p in cast if p["id"] == self.cfg["entity_id"])
        bu = next(p for p in cast if p["id"] == "BU_PARMI")
        self.assertEqual(lead["headgear"], "peci")
        self.assertEqual(lead["prop"], "broom")
        self.assertEqual(bu["headgear"], "hijab")
        self.assertEqual(entity["kind"], "tanpa_wajah")

        # Verify custom cast.yaml with 3+ characters plans and renders cleanly
        with tempfile.TemporaryDirectory() as tmp:
            ep = Path(tmp) / "custom_ep"
            ep.mkdir()
            custom_cast = [
                make_character("PAK_SUKIR", "Pak Sukir", headgear="peci", outfit="sarung_kemeja", prop="broom"),
                make_character("BU_PARMI", "Bu Parmi", headgear="hijab", outfit="gamis_rok", prop="none"),
                make_character("PENUNGGU", "Penunggu Tunggul", kind="sosok_sarung_kotak", pattern="plaid", prop="none"),
            ]
            (ep / "cast.yaml").write_text(yaml.safe_dump({"characters": custom_cast}))
            treatment = {
                "source_hash": story["source_hash"],
                "beats": [
                    {
                        "act": 2,
                        "line": "Pak Sukir menyapu sementara Bu Parmi mengintip.",
                        "layout": "routine",
                        "direction": {
                            "characters": ["PAK_SUKIR", "BU_PARMI", "PENUNGGU"],
                            "location": "tunggul",
                        },
                    }
                ],
            }
            (ep / "treatment.yaml").write_text(yaml.safe_dump(treatment))
            studio.plan(ep, source, self.cfg)
            shots = load(ep / "shots.json")
            self.assertEqual(shots[0]["characters"], ["PAK_SUKIR", "BU_PARMI", "PENUNGGU"])
            build(ep / "assets/tunggul/dusk", "tunggul", self.cfg, "dusk")
            frame = Stage(ep, shots[0], self.cfg, (180, 320)).frame(0.5)
            self.assertEqual(frame.size, (180, 320))

    def test_vo_to_view_rules_and_new_layouts(self):
        rows = [
            {"act": 0, "line": "", "layout": "teaser"},
            {"act": 1, "line": "", "layout": "title"},
            {"act": 2, "line": "Bu Parmi mengintip dari balik pintu.", "layout": "routine"},
            {"act": 3, "line": "Pak Sukir menarik sarung itu.", "layout": "encounter"},
            {"act": 4, "line": "Ia terduduk di tanah.", "layout": "reaction"},
            {"act": 6, "line": "Bayangan sapu berhenti di celah pintu.", "layout": "aftermath"},
            {"act": 6, "line": "Terima kasih atas ceritanya.", "layout": "host_outro"},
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
            build(ep / "assets/jalan_desa/dusk", "jalan_desa", self.cfg, "dusk")
            build(ep / "assets/jalan_desa/night", "jalan_desa", self.cfg, "night")
            rows = [
                {
                    "act": 2,
                    "line": "Bu Parmi mengintip di pintu.",
                    "dialogue": "Wis, Pak.",
                    "layout": "routine",
                    "direction": {"speaker": "Bu Parmi"},
                },
                {
                    "act": 3,
                    "line": "Sosok itu diam di depan.",
                    "layout": "encounter",
                    "direction": {"movement": "reverse_focus"},
                },
                {
                    "act": 6,
                    "line": "Sapu berhenti di celah pintu.",
                    "layout": "aftermath",
                },
            ]
            shots, _ = plan(rows, self.cfg)
            cues = [
                {
                    "shot": shots[0]["id"],
                    "start": shots[0]["start"],
                    "end": shots[0]["start"] + shots[0]["duration"],
                    "text": "Wis, Pak.",
                    "kind": "dialogue",
                    "speaker": "Bu Parmi",
                }
            ]
            styled = styled_pages(cues, self.cfg)
            self.assertEqual(styled[0][3], "Bu Parmi")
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
