"""kelir_malam style preset: easing, 2D pivot rigs, letterboxed renderer, presets."""

import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from core import easing
from core.common import config, save, validate
from core.kelir_stage import KelirStage, content_rect, preset
from core.render_engine import dimensions, make_stage, preview_size
from core.silhouette_rig import (
    P,
    figure_image,
    pose_at,
    skeleton,
    two_bone_ik,
    _rot,
    _add,
)


def kelir_cfg(**kw):
    c = config("project")
    c.update(load_template())
    c.update(kw)
    return c


def load_template():
    from core.common import load, ROOT

    return load(ROOT / "templates/kelir_malam/project.yaml")


def shot(sid="SH001", start=0.0, duration=2.0, **kw):
    s = dict(
        id=sid, scene_id="SC01", frames=round(duration * 30), duration=duration, start=start,
        location="dusk_village", shot_type="wide", movement="static", angle="side",
        scale_start=1, scale_end=1, action="walk", background_action="fog lamp",
        foreground="", lighting="dusk", emotion="calm", suspense=3, sound="wind",
        transition="hard_cut", continuity="", narration="", dialogue="", speaker="",
        characters=["WALKER", "VEIL"], focus_x=0.5, layout="routine",
    )
    s.update(kw)
    return s


PEOPLE = [
    dict(id="WALKER", name="Walker", kind="human", height=1.0, appearance="peci", headgear="skullcap", outfit="wrap_shirt", prop="none", build="adult"),
    dict(id="VEIL", name="Veil", kind="plaid_shroud", height=1.0, appearance="veil", pattern="plaid", prop="none"),
]


class EasingTests(unittest.TestCase):
    def test_endpoints_and_monotonic(self):
        for name, fn in easing.EASES.items():
            self.assertAlmostEqual(fn(0), 0, places=6, msg=name)
            self.assertAlmostEqual(fn(1), 1, places=6, msg=name)
            vals = [fn(i / 50) for i in range(51)]
            self.assertTrue(all(b >= a - 1e-9 for a, b in zip(vals, vals[1:])), name)

    def test_ease_in_out_is_slow_at_ends(self):
        f = easing.ease_in_out
        self.assertLess(f(0.05), 0.05)
        self.assertGreater(f(0.95), 0.95)
        self.assertAlmostEqual(f(0.5), 0.5)

    def test_keyframes_and_bezier(self):
        self.assertEqual(easing.keyframes([[0, 1.0], [2, 3.0]], -1), 1.0)
        self.assertEqual(easing.keyframes([[0, 1.0], [2, 3.0]], 5), 3.0)
        self.assertAlmostEqual(easing.keyframes([[0, 1.0], [2, 3.0]], 1), 2.0, places=6)
        bz = easing.cubic_bezier(0.42, 0, 0.58, 1)
        self.assertAlmostEqual(bz(0), 0, places=4)
        self.assertAlmostEqual(bz(1), 1, places=4)
        self.assertLess(bz(0.1), 0.1)

    def test_flicker_noise_is_smooth_and_bounded(self):
        vals = [easing.value_noise(3, t / 30 * 7) for t in range(300)]
        self.assertTrue(all(0 <= v <= 1 for v in vals))
        self.assertLess(max(abs(a - b) for a, b in zip(vals, vals[1:])), 0.4)
        self.assertGreater(max(vals) - min(vals), 0.3)


class RigTests(unittest.TestCase):
    def test_two_bone_ik_reaches_target(self):
        root, target = (0.0, 0.6), (0.12, 0.2)
        up, low = two_bone_ik(root, target, P["thigh"], P["shin"])
        knee = _add(root, _rot(P["thigh"], up))
        end = _add(knee, _rot(P["shin"], low))
        self.assertAlmostEqual(end[0], target[0], places=4)
        self.assertAlmostEqual(end[1], target[1], places=4)

    def test_walk_is_continuous_at_30fps(self):
        prev = None
        for n in range(60):
            p = pose_at("walk", n / 30, phase=2 * math.pi * n / 30 / 1.15)
            flat = [a for leg in p["legs"] + p["arms"] for a in leg]
            if prev:
                self.assertLess(max(abs(a - b) for a, b in zip(flat, prev)), 12)
            prev = flat
        # legs swing like a pendulum: both signs appear
        thighs = [pose_at("walk", 0, phase=k / 10 * 2 * math.pi)["legs"][0][0] for k in range(10)]
        self.assertTrue(min(thighs) < -15 and max(thighs) > 15)

    def test_feet_stay_on_ground(self):
        for k in range(12):
            j = skeleton(pose_at("walk", 0, phase=k / 12 * 2 * math.pi))
            lowest = min(a[1] for _, a in j["legs"])
            self.assertAlmostEqual(lowest, P["ankle"], places=6)

    def test_true_silhouette_single_colour(self):
        for person, act in ((PEOPLE[0], "walk"), (PEOPLE[0], "bike"), (dict(PEOPLE[0], headgear="headscarf"), "sit")):
            img, anchor = figure_image(person, act, 0.4, 160, phase=1.0)
            a = np.asarray(img)
            solid = a[a[..., 3] == 255][:, :3]
            self.assertGreater(len(solid), 500)
            # no outlines, rim light or eyes: every opaque pixel is the silhouette colour
            self.assertTrue(np.all(np.abs(solid.astype(int) - [0x17, 0x0F, 0x0A]) <= 1))

    def test_bike_legs_follow_pedals(self):
        a, _ = figure_image(PEOPLE[0], "bike", 0, 160, extra={"crank": 0})
        b, _ = figure_image(PEOPLE[0], "bike", 0, 160, extra={"crank": 90})
        self.assertGreater(np.abs(np.asarray(a, int) - np.asarray(b, int)).sum(), 1000)


class PresetTests(unittest.TestCase):
    def test_dimensions(self):
        c = kelir_cfg()
        self.assertEqual(c["style_preset"], "kelir_malam")
        self.assertEqual(c["aspect"], "9:16")
        self.assertEqual(dimensions(c), (1080, 1920))
        self.assertEqual(dimensions(dict(c, quality="low")), (540, 960))
        from jsonschema import ValidationError
        with self.assertRaisesRegex(ValueError, "9:16"):
            dimensions(dict(c, aspect="16:9"))
        with self.assertRaises(ValidationError):
            validate("project", dict(c, aspect="16:9"))
        with self.assertRaises(ValueError):
            dimensions(dict(c, resolution=[1920, 1080]))
        classic = config("project")
        with self.assertRaises(ValueError):
            dimensions(dict(classic, aspect="16:9"))
        validate("project", c)
        self.assertEqual(preview_size(c, 480), (270, 480))

    def test_letterbox_ratio(self):
        st = preset(kelir_cfg())
        x, y, w, h = content_rect((1280, 720), st)
        self.assertAlmostEqual(w / h, st["letterbox_ratio"], delta=0.02)
        self.assertGreater(y, 50)
        x, y, w, h = content_rect((360, 640), st)
        self.assertEqual(w, 360)
        self.assertLess(h, 640)


class KelirStageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ep = Path(self.tmp.name)
        save(self.ep / "characters.json", PEOPLE)
        self.shots = [
            shot("SH001", 0, 2.0, layout="title", transition="hard_cut", characters=[]),
            shot("SH002", 2.0, 2.0, transition="cross_dissolve", pose_fps_check=True),
            shot(
                "SH003", 4.0, 2.0,
                kelir={
                    "set": "village", "time": "reveal", "porch": {"x": 0.72, "lamp": True},
                    "actors": [{"id": "WALKER", "action": "bike", "x": [[0, 0.9], [2, 0.1]], "ease": "linear"}],
                    "camera": {"x": [[0, 0.6], [2, 0.4]], "zoom": 1.0},
                },
            ),
        ]
        save(self.ep / "shots.json", self.shots)
        self.c = kelir_cfg(title="Uji", subtitle_line="Uji subtitle", watermark="@uji")

    def tearDown(self):
        self.tmp.cleanup()

    def test_make_stage_picks_renderer(self):
        st = make_stage(self.ep, self.shots[1], self.c, (320, 180))
        self.assertIsInstance(st, KelirStage)

    def test_legacy_letterbox_palette_and_glow(self):
        st = KelirStage(self.ep, self.shots[1], dict(self.c,portrait_full_bleed=False), (640, 360))
        a = np.asarray(st.frame(0.5), int)
        x, y, w, h = st.rect
        self.assertTrue(np.all(a[: y - 1] == 0) or a[: y - 1].mean() < 8)  # bars (watermark may sit here)
        self.assertLess(a[y + h + 1 :].mean(), 25)
        pic = a[y : y + h].reshape(-1, 3).mean(0)
        self.assertTrue(pic[0] > pic[1] > pic[2], pic)  # warm monochrome sepia
        lx, ly = st.lamps[0]
        sx, sy = st.to_screen(0.5, lx, ly)
        lamp = a[y + int(sy) - 2 : y + int(sy) + 3, int(sx) - 2 : int(sx) + 3].reshape(-1, 3).max(0)
        self.assertGreater(lamp.sum(), 600)  # the practical light blooms
        far = a[y + int(sy), int(sx) - w // 4]
        self.assertGreater(lamp.sum(), far.sum() + 200)

    def test_legacy_lamp_flickers(self):
        st = KelirStage(self.ep, self.shots[1], dict(self.c,portrait_full_bleed=False), (320, 180))
        st.frame(0)
        arr = np.zeros((st.rect[3], st.rect[2], 3), np.float32)
        sums = []
        for n in range(12):
            b = arr.copy()
            st.glow(b, n / 30)
            sums.append(b.sum())
        self.assertGreater(max(sums) / min(sums), 1.05)

    def test_full_bleed_lamp_does_not_wobble(self):
        st = KelirStage(self.ep,self.shots[1],self.c,(180,320))
        st.lamps=[(.5,.52)]  # isolated, on-screen practical
        a=np.zeros((320,180,3),np.float32)
        b=a.copy()
        st.glow(a,0.)
        st.glow(b,.27)
        self.assertGreater(a.sum(),0.)
        self.assertTrue(np.array_equal(a,b))

    def test_continuous_motion_every_frame(self):
        c = dict(self.c, pose_fps=10)
        st = KelirStage(self.ep, self.shots[2], c, (320, 180))
        f0 = np.asarray(st.frame(1.0, 30), int)
        f1 = np.asarray(st.frame(1.0 + 1 / 30, 30), int)  # same grain frame
        self.assertGreater(np.abs(f0 - f1).sum(), 0)

    def test_dissolves_become_hard_cuts(self):
        st = KelirStage(self.ep, self.shots[1], self.c, (320, 180))
        self.assertFalse(hasattr(st, "previous"))

    def test_title_card_fades_to_stage(self):
        st = KelirStage(self.ep, self.shots[0], self.c, (640, 360))
        closed = np.asarray(st.frame(0.9), int)
        opened = np.asarray(st.frame(1.99), int)
        self.assertGreater(np.abs(closed - opened).mean(), 5)

    def test_tree_falls_with_ease_in(self):
        sc = dict(self.shots[2])
        sc["kelir"] = dict(
            sc["kelir"], actors=[], camera={"x": 0.2, "zoom": 1.0},
            props=[{"kind": "tree", "x": 0.0, "height": 0.8, "angle": [[0, 0], [0.4, 0], [2.0, 90]]}],
        )
        st = KelirStage(self.ep, sc, self.c, (320, 180))
        base = np.asarray(st.frame(0.2, 0), int)
        mid = np.asarray(st.frame(1.2, 0), int)
        late = np.asarray(st.frame(1.9, 0), int)
        # slow start, fast finish: the picture changes more in the last stretch than the middle
        from core import easing
        a = lambda t: easing.keyframes([[0, 0], [0.4, 0], [2.0, 90]], t, "ease_in")
        self.assertLess(a(1.2), 45)
        self.assertGreater(a(1.9) - a(1.6), a(1.2) - a(0.9))
        self.assertGreater(np.abs(mid - base).sum(), 0)
        self.assertGreater(np.abs(late - mid).sum(), 0)

    def test_no_curtains_in_kelir_path(self):
        self.assertFalse(hasattr(KelirStage, "curtains"))

    def test_portrait_option(self):
        c = dict(self.c, aspect="9:16")
        img = KelirStage(self.ep, self.shots[1], c, (180, 320)).frame(0.3)
        self.assertEqual(img.size, (180, 320))


if __name__ == "__main__":
    unittest.main()
