import tempfile, unittest
from pathlib import Path
from PIL import Image
from core.common import config, load, ROOT
from core.character_engine import bible, puppet
from core.environment_engine import build, NAMES
from core.animation_engine import pose
from core.camera_engine import gate
from core.story_engine import analyze
from core.screenplay_engine import screenplay
from core.shot_planner import plan


class AssetTests(unittest.TestCase):
    def test_repair_one_plane(self):
        cfg = config("project")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            build(folder, "village_road", cfg, "dusk")
            sky = folder / "sky.png"
            stamp = sky.stat().st_mtime_ns
            (folder / "fog.png").write_bytes(b"broken")
            build(folder, "village_road", cfg, "dusk")
            self.assertEqual(stamp, sky.stat().st_mtime_ns)
            with Image.open(folder / "fog.png") as img:
                img.verify()

    def test_budget_reservation(self):
        from providers.adapter import reserve

        with tempfile.TemporaryDirectory() as tmp:
            c = {
                "budget_limit": 0.1,
                "max_cost_per_call": 0.05,
                "_budget_path": str(Path(tmp) / "budget.json"),
            }
            self.assertEqual(reserve(c), 0.05)
            self.assertEqual(reserve(c), 0.05)
            with self.assertRaises(ValueError):
                reserve(c)

    def test_catalog(self):
        env = ROOT / "assets/environments"
        from core.perspective_stage import presets
        for loc, spec in load(env / "catalog.json").items():
            if spec.get("perspective_only"):
                if spec.get("episode_world"):
                    self.assertEqual(loc,"authored")
                    self.assertTrue((ROOT/"schemas/authored_worlds.schema.json").exists())
                else:
                    self.assertTrue(any(loc in r.get("locations",[]) for r in presets().values()))
                continue
            self.assertTrue(
                all((env / loc / (layer + ".png")).exists() for layer in NAMES)
            )

    def test_all_poses(self):
        cfg = config("project")
        a, b = bible(cfg)
        for act in config("animation_presets")["characters"]:
            character = (
                b
                if act
                in [
                    "head_tilt",
                    "cloth",
                    "stretch",
                    "transform",
                    "absence",
                    "motionless",
                    "apparition",
                    "disappear",
                    "reveal",
                ]
                else a
            )
            im = puppet(character, act, 0.42)
            self.assertEqual(im.mode, "RGBA")
            self.assertEqual(im.getbbox() is None, act == "absence")

    def test_all_camera_presets(self):
        c = config("project")
        s = plan(screenplay(analyze("Maya runs across the garden.", c), c), c)[0][2]
        for shot in config("camera_presets")["framing"]:
            for movement in config("camera_presets")["movement"]:
                l, t, r, b = gate(
                    dict(s, shot_type=shot, movement=movement), 0.49, 1.6, 0.5625, 1
                )
                self.assertTrue(0 <= l < r <= 1080 and 0 <= t < b <= 608)

    def test_story_binding(self):
        c = config("project")
        story = analyze("Clara sweeps in the garden. Something moves.", c)
        self.assertEqual(story["protagonist"], "Clara")
        shots, _ = plan(screenplay(story, c), c)
        self.assertEqual(shots[0]["action"], "sweep")
        self.assertTrue(shots[0]["distant_cast"])
        self.assertEqual(shots[1]["location"], "garden")
