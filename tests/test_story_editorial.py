import tempfile
import unittest
from pathlib import Path

import yaml

from core import cinematic_review, orchestrator, story_development, story_editorial, story_engine
from core.common import ROOT, config, load

CASES=load(ROOT/"tests/fixtures/story_editorial_cases.yaml")


class StoryEditorialTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.cfg=dict(config("project"),style_preset="kelir_malam",portrait_full_bleed=True,
                      location_first=True, language="id",duration=32.)

    def make_treatment(self, case):
        text="# "+case["title"]+"\n"+"\n".join(case["lines"])
        rows=[]
        for i,line in enumerate(case["lines"]):
            d={} if i else {"characters":[],"shot_type":"wide","movement":"static"}
            rows.append(dict(act=min(i+2,6),line=line, layout="routine" if i==0 else "encounter",direction=d))
        return text, dict(source_hash=story_engine.analyze(text,self.cfg)["source_hash"],
                          beats=rows, editorial=case["editorial"])

    def test_two_contrasting_original_stories_plan_and_review_without_rewriting(self):
        for name,case in CASES.items():
            with self.subTest(name=name):
                ep=self.root/name
                ep.mkdir()
                text,doc=self.make_treatment(case)
                (ep/"treatment.yaml").write_text(yaml.safe_dump(doc,allow_unicode=True))
                orchestrator.plan(ep,text,self.cfg)
                shots=load(ep/"shots.json")
                self.assertEqual(case["lines"],[s["narration"] for s in shots])
                self.assertFalse(shots[0]["characters"])
                self.assertFalse(any(s["layout"]=="title" for s in shots))
                report=load(ep/"story_editorial.json")
                self.assertEqual(report["arc"]["payoff"]["shot"],shots[-1]["id"])
                self.assertEqual(report["arc"]["payoff"]["start"],shots[-1]["start"])
                self.assertNotIn("open_chain",[r["code"] for r in report["assessments"]])
                self.assertIn("depends_on",shots[-1]["story_editorial"])
                prompts=load(ep/"prompts.json")
                self.assertIn(case["editorial"]["hook"]["image"],prompts[0]["motion"])
                self.assertEqual(cinematic_review.analyze(ep,shots,self.cfg)["story_edit"],report)
                self.assertIn("Authored arc", (ep/"story_editorial.md").read_text())
                self.assertTrue(load(ep/"creative_brief.json")["writer_pass"]["writer_questions"])

    def test_edit_flags_stock_copy_crowding_and_unconnected_ending(self):
        lines=["Kamu nggak bakal percaya. Malam ini akan mengubah segalanya.",
               "Nita menunggu kereta.","Nita menunggu kereta.","Di ujung lorong ada kantong kain.",
               "Ia berjalan dari halte, menenteng tas sekolah yang berat, menunggu sampai lampu mati, dan baru ingat bahwa ia belum membawa kunci yang disimpan di bawah pot."]
        shots=[dict(id=f"SH{i+1:03}",layout="routine",narration=text,start=i*3.,duration=3.) for i,text in enumerate(lines)]
        editorial=dict(hook={"beat":1,"quote":"Malam ini akan mengubah segalanya.","question":"Apa yang berubah?"},
                       payoff={"beat":4,"image":"Kantong kain.","answers":"Ia melihat kantong."},
                       links=[{"from":1,"to":2,"because":"Ada perubahan jadwal."}])
        story_editorial.check(editorial,shots)
        report=story_editorial.bind(editorial,shots,"id")
        codes={r["code"] for r in report["assessments"]}
        self.assertTrue({"stock_opening","open_chain","comma_chain","crowded_read"}<=codes)

    def test_stale_quote_and_backward_link_fail(self):
        case=CASES["rice_dike"]
        _,doc=self.make_treatment(case)
        hook=doc["editorial"]["hook"]
        original=hook["quote"]
        hook["quote"]="Kutipan yang tidak ada."
        with self.assertRaisesRegex(ValueError,"quote must appear"):
            story_editorial.check(doc["editorial"],doc["beats"])
        hook["quote"]=original
        bad=dict(doc["editorial"],links=[{"from":3,"to":1,"because":"Bukti mendahului sebab."}])
        with self.assertRaisesRegex(ValueError,"forward pairs"):
            story_editorial.check(bad,doc["beats"])

    def test_review_does_not_show_stale_timecodes(self):
        ep=self.root/"changed"
        ep.mkdir()
        shots=[dict(id="SH001",layout="routine",narration="Sari melihat pintu.",start=0.,duration=3.)]
        r=story_editorial.bind({},shots,"id")
        story_editorial.write(ep,r)
        self.assertFalse(story_editorial.for_review(ep,shots).get("stale",False))
        shots[0]["duration"]=4.
        self.assertTrue(story_editorial.for_review(ep,shots)["stale"])
        shots[0]["duration"]=3.
        (ep/"treatment.yaml").write_text("editorial: {}")
        self.assertTrue(story_editorial.for_review(ep,shots)["stale"])
