import unittest

from core.camera_engine import gate
from core.performance import score


class DirectingTests(unittest.TestCase):
    def test_recording_offset_and_actor_handoff(self):
        shot = dict(id='S', start=9, duration=8, layout='routine', characters=['A', 'B'], action='idle')
        cast = [dict(id=k, name=n, kind='human') for k, n in [('A', 'Mara'), ('B', 'Lena')]]
        cues = [dict(shot='S', start=10, end=14, text='Mara walks, then Lena points.'),
                dict(shot='S', start=15, end=16, kind='dialogue', speaker='Lena', text='Wait.')]
        beats = score(shot, cues, cast)
        self.assertEqual([(b['start'], b['end'], b['actor'], b['action']) for b in beats],
                         [(1, 3, 'A', 'walk'), (3, 5, 'B', 'point'), (6, 7, 'B', 'talk_gesture')])

    def test_portrait_dolly_changes_scale_even_on_wide_shot(self):
        shot = dict(movement='dolly_in', shot_type='wide', scale_start=1, scale_end=1.12,
                    focus_x=0.5, layout='routine', action='idle')
        def width(u):
            l, _, r, _ = gate(shot, u, 1, 9/16, 1)
            return r - l
        self.assertAlmostEqual(width(0) / width(1), 1.12)
