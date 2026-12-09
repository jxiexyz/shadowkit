import tempfile
from pathlib import Path
from unittest import TestCase

import yaml

from core import voice_audio,voice_direction as vd
from core.common import load
from core.subtitle_engine import pages


class VoiceDirectionTests(TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ep=Path(self.tmp.name)
        (self.ep/"recordings").mkdir()
        self.file=self.ep/"voice_direction.yaml"
        self.shots=[
            dict(id="SH001",narration="Airnya masih ngalir.",dialogue=""),
            dict(id="SH002",narration="Bapak melirik pagar.\nTanganku masih di gagang.",
                 dialogue="Jangan buka.\nDengerin dulu."),
        ]

    def row(self,kind="dialogue",tagged="[firm] Jangan buka.\n[whispers] Dengerin dulu.",**edits):
        return dict(shot="SH002",kind=kind,tagged=tagged,intent="Takut didengar dari dalam rumah.",**edits)

    def write(self,*rows):
        self.file.write_text(yaml.safe_dump(dict(lines=list(rows)),allow_unicode=True),encoding="utf-8")

    def test_no_sidecar_does_not_require_tags_or_write_export(self):
        self.assertIsNone(vd.read(self.ep,self.shots))
        voice_audio.write_script(self.ep,self.shots)
        self.assertFalse((self.ep/"voice_script.elevenlabs.md").exists())

    def test_optional_narration_acting_and_differentiated_dialogue_export_cleanly(self):
        dialogue=self.row(character="Bapak")
        narrator=self.row(kind="narration",tagged="Bapak melirik pagar.\n[softly] Tanganku masih di gagang.")
        self.write(dialogue,narrator)
        self.assertEqual([r.kind for r in vd.read(self.ep,self.shots)],["narration","narration","dialogue"])
        rows=vd.read(self.ep,self.shots)
        self.assertEqual(rows[0].tagged,"Airnya masih ngalir.")
        self.assertEqual(rows[-1].tagged,dialogue["tagged"])
        self.assertEqual(rows[-1].character,"Bapak")
        self.assertEqual(rows[1].tagged,narrator["tagged"])
        self.assertFalse(any((self.ep/"recordings").iterdir()))
        voice_audio.write_script(self.ep,self.shots)
        target=vd.write(self.ep,rows)
        txt=(self.ep/"elevenlabs_script/SH002-dialogue.txt").read_text()
        self.assertEqual(txt,dialogue["tagged"]+"\n")
        self.assertIn("recordings/SH002-dialogue.wav",target.read_text())
        self.assertNotIn("[firm]",(self.ep/"voice_script.md").read_text())
        for entry in load(self.ep/"elevenlabs_script/index.json")["rows"]:
            self.assertNotIn("[",entry["clean_text"])
            self.assertFalse(entry["recorded"])
        cues=[dict(shot=r.shot,kind=r.kind,start=i*3,end=i*3+2,text=r.text) for i,r in enumerate(rows)]
        self.assertTrue(all("[" not in line for _,_,line in pages(cues,dict(aspect="9:16"))))

    def test_rejects_stale_missing_duplicate_and_unspoken_cues(self):
        self.write()
        with self.assertRaisesRegex(ValueError,"tag each performed dialogue"):
            vd.read(self.ep,self.shots)
        self.write(self.row(),self.row())
        with self.assertRaisesRegex(ValueError,"duplicate"):
            vd.read(self.ep,self.shots)
        self.write(dict(self.row(),shot="SH004"))
        with self.assertRaisesRegex(ValueError,"no current dialogue line"):
            vd.read(self.ep,self.shots)
        self.write(self.row(tagged="[whispers] Jangan ditutup.\n[worried] Dengerin dulu."))
        with self.assertRaisesRegex(ValueError,"changes the spoken text"):
            vd.read(self.ep,self.shots)
        self.write(self.row(tagged="[whispers] Jangan buka. Dengerin dulu."))
        with self.assertRaisesRegex(ValueError,"exact number of spoken lines"):
            vd.read(self.ep,self.shots)

    def test_contextual_voice_tags_permitted_and_effects_not(self):
        custom=self.row(tagged="[quietly, with controlled fear] Jangan buka.\n[gulps] [whispers] Dengerin dulu.")
        self.write(custom)
        self.assertEqual(vd.read(self.ep,self.shots)[-1].experimental,("quietly, with controlled fear",))
        for sound in ("door creaks","clapping","quiet voice with music","tapping","camera pans","wind rises"):
            self.write(self.row(tagged=f"[{sound}] [whispers] Jangan buka.\n[whispers] Dengerin dulu."))
            with self.assertRaisesRegex(ValueError,"non-vocal"):
                vd.read(self.ep,self.shots)
        self.write(self.row(tagged="[pauses] Jangan buka.\n[whispers] Dengerin dulu."))
        with self.assertRaisesRegex(ValueError,"intentional delivery"):
            vd.read(self.ep,self.shots)
        self.write(self.row(tagged="[whispers] Jangan buka.\n[unverified nonsense] Dengerin dulu."))
        with self.assertRaisesRegex(ValueError,"unclear audio direction"):
            vd.read(self.ep,self.shots)

    def test_builds_from_canonical_already_in_workflow_never_hides_bracket_scripts(self):
        self.shots[0]["narration"]="[whispers] Airnya masih ngalir."
        self.write(self.row())
        with self.assertRaisesRegex(ValueError,"canonical shot text"):
            vd.read(self.ep,self.shots)
