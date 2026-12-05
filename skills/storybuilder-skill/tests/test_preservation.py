import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "scripts" / "storybuilder.py"


class PreservationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "story"
        self.env = dict(os.environ, GIT_AUTHOR_NAME="Synthetic author",
                        GIT_AUTHOR_EMAIL="synthetic@example.invalid",
                        GIT_COMMITTER_NAME="Synthetic tester",
                        GIT_COMMITTER_EMAIL="tester@example.invalid",
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.run_cli("init", "--title", "Synthetic story")

    def run_cli(self, command, *args, ok=True, root=None):
        p = subprocess.run([sys.executable, str(CLI), command, str(root or self.root),
                            *map(str, args)], capture_output=True, env=self.env)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr.decode(errors="replace"))
            return json.loads(p.stdout)
        self.assertNotEqual(p.returncode, 0, p.stdout.decode(errors="replace"))
        return p

    def git(self, *args, root=None):
        p = subprocess.run(["git", "-C", str(root or self.root), *map(str, args)],
                           capture_output=True, env=self.env)
        self.assertEqual(p.returncode, 0, p.stderr.decode(errors="replace"))
        return p.stdout

    def file(self, data):
        p = self.base / "input"
        p.write_bytes(data)
        return p

    def scene(self, data, **kwargs):
        return self.run_cli("scene", self.file(data), "--id", kwargs.get("id", "ch01"),
                            "--order", kwargs.get("order", 10), "--origin", "revision",
                            ok=kwargs.get("ok", True))

    def test_exact_bytes_and_revision_history(self):
        original = "Chapter 1\r\n\n“Hello,” she said.\n".encode()
        cap = self.run_cli("capture", self.file(original), "--role", "assistant", "--status", "complete")
        e = cap["event"]["seq"]
        self.run_cli("scene", self.file(original), "--id", "ch01", "--order", 10,
                     "--origin", "original", "--source-event", e)
        self.assertEqual((self.root/"manuscript/master.md").read_bytes(), original)
        self.scene(b"New draft.")
        self.assertEqual((self.root/"objects"/hashlib.sha256(original).hexdigest()).read_bytes(), original)
        self.assertEqual(self.git("show", cap["commit"]+":objects/"+hashlib.sha256(original).hexdigest()), original)

    def test_summary_cannot_pass_exact_source_verification(self):
        b = b"Full chapter, not a summary."
        e = self.run_cli("capture", self.file(b), "--role", "assistant")["event"]["seq"]
        self.run_cli("scene", self.file(b"Summary."), "--id", "ch01", "--order", 10,
                     "--origin", "original", "--source-event", e, ok=False)
        self.assertEqual(self.run_cli("audit")["scenes"], [])

    def test_cruel_irony_1141_turns_25_missing_chapters(self):
        rows = [{"role":"assistant", "content":f"Full chapter {i}: complete synthetic prose.",
                 "id":f"m{i}", "status":"complete"} for i in range(1,6)]
        rows += [{"role":"assistant", "content":f"Summary of chapter {i}.",
                  "id":f"m{i}"} for i in range(6,31)]
        rows += [{"role":"user", "content":f"Note {i}", "id":f"note{i}"} for i in range(1111)]
        self.assertEqual(len(rows), 1141)
        raw = ("\n".join(json.dumps(row) for row in rows)+"\n").encode()
        path = self.file(raw)
        first = self.run_cli("import-jsonl", path)
        self.assertEqual(first["imported"]["messages"], 1141)
        self.assertEqual(self.run_cli("import-jsonl", path)["imported"]["new_messages"], 0)
        for i in range(1,6):
            self.run_cli("scene", self.file(rows[i-1]["content"].encode()), "--id", f"ch{i:02d}",
                         "--order", i, "--origin", "original", "--source-event", i+1)
        expected = self.file(json.dumps([f"ch{i:02d}" for i in range(1,31)]).encode())
        p = self.run_cli("audit", "--expected-scenes", expected, ok=False)
        report = json.loads(p.stdout)
        self.assertEqual(len(report["missing_expected_scenes"]), 25)
        self.assertEqual(report["historical_completeness"], "unknown; inspect source coverage")

    def test_jsonl_unicode_and_partial(self):
        message = "First\r\nSecond\u2028Third\u0000end"
        raw = (json.dumps({"id":"a", "role":"assistant", "content":message,
                           "status":"partial"}, ensure_ascii=False)+"\n").encode()
        out = self.run_cli("import-jsonl", self.file(raw))
        self.assertEqual(out["imported"]["new_messages"], 1)
        self.assertEqual((self.root/"objects"/hashlib.sha256(message.encode()).hexdigest()).read_bytes(),
                         message.encode())
        self.assertIn(2, self.run_cli("audit")["partial_or_unknown_captures"])

    def test_locked_dialogue_and_explicit_unlock(self):
        self.scene(b"She said: Ready?")
        self.run_cli("lock", self.file(b"Ready?"), "--id", "line1", "--scene", "ch01")
        self.scene(b"She said: Go!", ok=False)
        self.assertIn("line1", self.run_cli("audit")["locks"])
        self.run_cli("unlock", self.file(b"Author: change this line."), "--id", "line1")
        self.scene(b"She said: Go!")
        self.assertEqual(self.run_cli("audit")["locks"], [])

    def test_canon_bible_and_stale_adaptation(self):
        self.scene(b"Full story.")
        self.run_cli("canon", self.file(b"Approved decision."), "--id", "setting")
        self.run_cli("bible", self.file(b"Character bio."), "--id", "mara")
        h = hashlib.sha256(b"Full story.").hexdigest()
        self.run_cli("production", self.file(b"NARRATOR: Full story."), "--format", "audiobook",
                     "--manuscript-sha256", h)
        self.assertEqual(self.run_cli("audit")["stale_productions"], [])
        self.scene(b"Revised story.")
        self.assertEqual(self.run_cli("audit")["stale_productions"], ["audiobook"])

    def test_detect_tampering_and_manual_edit(self):
        self.scene(b"Original.")
        p = self.root/"manuscript/scenes/ch01.md"
        p.write_bytes(b"Manual change.")
        self.run_cli("audit", ok=False)
        self.run_cli("checkpoint", ok=False)
        self.assertEqual(p.read_bytes(), b"Manual change.")
        p.write_bytes(b"Original.")
        (self.root/"objects"/hashlib.sha256(b"Original.").hexdigest()).write_bytes(b"Corrupted.")
        self.run_cli("audit", ok=False)
        self.run_cli("checkpoint", ok=False)

    def test_remote_verification_and_conflict(self):
        self.scene(b"Full story.")
        bare = self.base/"remote.git"
        self.git("init", "--bare", "-b", "main", bare, root=self.base)
        self.git("remote", "add", "origin", bare)
        receipt = self.run_cli("sync")
        self.assertEqual(receipt["state"], "remote_verified")
        self.assertEqual(receipt["files"]["manuscript/master.md"]["sha256"],
                         hashlib.sha256(b"Full story.").hexdigest())
        clone = self.base/"other"
        self.git("clone", bare, clone, root=self.base)
        self.run_cli("capture", self.file(b"Remote author turn."), "--role", "user", root=clone)
        self.git("push", "origin", "main", root=clone)
        self.scene(b"Different local revision.")
        self.run_cli("sync", ok=False)
        self.assertEqual((self.root/"manuscript/master.md").read_bytes(), b"Different local revision.")

    def test_failed_remote_and_bundle_restore(self):
        self.scene(b"Full story.")
        self.git("remote", "add", "origin", self.base/"missing.git")
        self.run_cli("sync", ok=False)
        dest = self.base/"story.bundle"
        out = self.run_cli("export", dest)
        self.assertEqual(out["bundle_sha256"], hashlib.sha256(dest.read_bytes()).hexdigest())
        restored = self.base/"restored"
        self.git("clone", "-b", "main", dest, restored, root=self.base)
        self.assertEqual(self.run_cli("audit", root=restored)["scenes"], ["ch01"])
        self.assertEqual((restored/"manuscript/master.md").read_bytes(), b"Full story.")

    def test_partial_import_and_invalid_paths(self):
        self.run_cli("gap", self.file(b"Missing messages 5-25."))
        self.assertEqual(self.run_cli("audit")["reported_gap_events"], [1])
        self.scene(b"Unsafe path.", id="../escape", ok=False)
        self.run_cli("import-jsonl", self.file(b"not valid JSON"), ok=False)
        self.assertEqual(self.run_cli("audit")["events"], 1)


    def test_annotation_validation_and_staleness(self):
        raw = "Hello. Mara smiled.".encode()
        self.scene(raw)
        cast = {"schema_version":1,"characters":[
            {"id":"mara","name":"Mara","entity_type":"person","voice_profile_id":"v-mara","visual_profile_id":"p-mara"},
            {"id":"narrator","name":"Narrator","entity_type":"narrator","voice_profile_id":"v-narrator","visual_profile_id":None}]}
        self.run_cli("cast", self.file(json.dumps(cast).encode()))
        doc = {"schema_version":1,"scene_id":"ch01","source_sha256":hashlib.sha256(raw).hexdigest(),
               "status":"draft","segments":[
                   {"id":"s1","kind":"dialogue","start_byte":0,"end_byte":6,"source_text":"Hello.","spoken_text":"Hello.","speaker_id":"mara"},
                   {"id":"s2","kind":"narration","start_byte":7,"end_byte":19,"source_text":"Mara smiled.","spoken_text":"Mara smiled.","speaker_id":"narrator"}]}
        self.run_cli("annotate", self.file(b"{broken"), "--scene","ch01",ok=False)
        self.assertEqual(self.run_cli("audit")["production_annotations"]["pending_annotations"],["ch01"])
        self.run_cli("annotate", self.file(json.dumps(doc).encode()), "--scene","ch01")
        self.assertEqual(self.run_cli("validate-production")["structural_annotation_check"],"pass")
        self.assertEqual(self.run_cli("audit")["partial_or_unknown_captures"],[])
        self.scene(b"Changed scene.")
        self.assertEqual(self.run_cli("audit")["production_annotations"]["stale_annotations"],["ch01"])
        self.run_cli("validate-production",ok=False)

    def test_reject_merged_cast_and_duplicate_profiles(self):
        char = {"id":"mara","name":"Mara / Felix","entity_type":"person","voice_profile_id":"v1","visual_profile_id":"p1"}
        cast = {"schema_version":1,"characters":[char]}
        self.run_cli("cast",self.file(json.dumps(cast).encode()),ok=False)
        char["name"]="Mara"
        cast["characters"].append(dict(char,id="felix",name="Felix"))
        self.run_cli("cast",self.file(json.dumps(cast).encode()),ok=False)
        self.assertEqual(self.run_cli("audit")["events"],0)

    def test_annotation_rejects_bad_anchors_and_unknown_speakers(self):
        raw = "Hello.".encode()
        self.scene(raw)
        seg = {"id":"s1","kind":"dialogue","start_byte":0,"end_byte":6,"source_text":"Hello.","spoken_text":"Hello.","speaker_id":"unknown"}
        doc = {"schema_version":1,"scene_id":"ch01","source_sha256":hashlib.sha256(raw).hexdigest(),"status":"draft","segments":[seg]}
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01",ok=False)
        seg["speaker_id"]=None
        seg["end_byte"]=7
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01",ok=False)
        seg["end_byte"]=6
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01")
        self.assertEqual(self.run_cli("audit")["production_annotations"]["unresolved_speakers"],{"ch01":["s1"]})
        self.run_cli("validate-production",ok=False)

    def test_annotation_rejects_spoken_changes_and_flags_coverage(self):
        raw=b"Hello. Goodbye."
        self.scene(raw)
        cast={"schema_version":1,"characters":[{"id":"mara","name":"Mara","entity_type":"person","voice_profile_id":"v1","visual_profile_id":"p1"}]}
        self.run_cli("cast",self.file(json.dumps(cast).encode()))
        seg={"id":"s1","kind":"dialogue","start_byte":0,"end_byte":6,"source_text":"Hello.","spoken_text":"Goodbye.","speaker_id":"mara"}
        doc={"schema_version":1,"scene_id":"ch01","source_sha256":hashlib.sha256(raw).hexdigest(),"status":"draft","segments":[seg]}
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01",ok=False)
        seg["spoken_text"]="Hello."
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01")
        self.assertTrue(self.run_cli("audit")["production_annotations"]["uncovered_source_ranges"])
        self.run_cli("validate-production",ok=False)


    def test_comma_cast_requires_confirmation(self):
        char = {"id":"mara","name":"Mara, Felix","entity_type":"person","voice_profile_id":"v1","visual_profile_id":"p1"}
        cast = {"schema_version":1,"characters":[char]}
        self.run_cli("cast",self.file(json.dumps(cast).encode()),ok=False)
        self.assertEqual(self.run_cli("audit")["events"],0)
        char.update(name="Hale, John",unusual_name_author_confirmed=True,name_confirmation_reason="Author approved surname-first display of one person.")
        self.run_cli("cast",self.file(json.dumps(cast).encode()))
        self.assertEqual(self.run_cli("audit")["events"],1)

    def test_same_name_distinct_individuals(self):
        char = {"id":"john-senior","name":"John Hale","entity_type":"person","voice_profile_id":"v1","visual_profile_id":"p1"}
        other = dict(char,id="john-junior",voice_profile_id="v2",visual_profile_id="p2")
        cast = {"schema_version":1,"characters":[char,other]}
        self.run_cli("cast",self.file(json.dumps(cast).encode()),ok=False)
        char.update(same_name_author_confirmed=True,identity_disambiguation="Father")
        other.update(same_name_author_confirmed=True,identity_disambiguation="Father")
        self.run_cli("cast",self.file(json.dumps(cast).encode()),ok=False)
        other["identity_disambiguation"]="Son"
        self.run_cli("cast",self.file(json.dumps(cast).encode()))
        other["voice_profile_id"]="v1"
        self.run_cli("cast",self.file(json.dumps(cast).encode()),ok=False)
        self.assertEqual(self.run_cli("audit")["events"],1)

    def test_speaker_without_voice_blocks_production_not_drafting(self):
        raw=b"Hello."
        self.scene(raw)
        char={"id":"mara","name":"Mara","entity_type":"person","voice_profile_id":None,"visual_profile_id":"p1"}
        cast={"schema_version":1,"characters":[char]}
        self.run_cli("cast",self.file(json.dumps(cast).encode()))
        doc={"schema_version":1,"scene_id":"ch01","source_sha256":hashlib.sha256(raw).hexdigest(),"status":"draft","segments":[
            {"id":"s1","kind":"dialogue","start_byte":0,"end_byte":6,"source_text":"Hello.","spoken_text":"Hello.","speaker_id":"mara"}]}
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01")
        report=json.loads(self.run_cli("validate-production",ok=False).stdout)
        self.assertEqual(report["missing_voice_profiles"],{"ch01":[{"segment_id":"s1","speaker_id":"mara"}]})
        char["voice_profile_id"]="v1"
        self.run_cli("cast",self.file(json.dumps(cast).encode()))
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01")
        self.assertEqual(self.run_cli("validate-production")["structural_annotation_check"],"pass")
        self.scene(b"Revised prose.")

    def test_nonspoken_requires_revision_bound_review(self):
        raw=b"Hello."
        self.scene(raw)
        cast={"schema_version":1,"characters":[{"id":"mara","name":"Mara","entity_type":"person","voice_profile_id":"v1","visual_profile_id":"p1"}]}
        self.run_cli("cast",self.file(json.dumps(cast).encode()))
        h=hashlib.sha256(raw).hexdigest()
        seg={"id":"s1","kind":"nonspoken","start_byte":0,"end_byte":6,"source_text":"Hello.","spoken_text":None,"speaker_id":None}
        doc={"schema_version":1,"scene_id":"ch01","source_sha256":h,"status":"reviewed","segments":[seg]}
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01")
        report=json.loads(self.run_cli("validate-production",ok=False).stdout)
        self.assertEqual(report["unreviewed_nonspoken_ranges"]["ch01"][0]["source_text"],"Hello.")
        seg["nonspoken_review"]={"author_confirmed":True,"reason":"Author explicitly approved visual-only text.","source_sha256":"0"*64,"start_byte":0,"end_byte":6}
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01")
        self.run_cli("validate-production",ok=False)
        seg["nonspoken_review"]["source_sha256"]=h
        self.run_cli("annotate",self.file(json.dumps(doc).encode()),"--scene","ch01")
        report=self.run_cli("validate-production")
        self.assertEqual(report["structural_annotation_check"],"pass")
        self.assertTrue(report["nonspoken_ranges"]["ch01"][0]["author_review_recorded"])
        self.assertEqual(report["unreviewed_nonspoken_ranges"],{})
        self.scene(b"Hello again.")
        self.run_cli("validate-production",ok=False)


    def test_upgrade_legacy_cast_remains_editable_exportable_and_repairable(self):
        # Run the actual 0.2.0 CLI against a fresh synthetic project, then
        # open that repository with the current installed executable.
        legacy_cli = CLI.parent.parent / "tests" / "fixtures" / "storybuilder_0_2_0.py"
        legacy_root = self.base / "legacy-story"

        def legacy(*args):
            p = subprocess.run([sys.executable, str(legacy_cli), *map(str,args)],
                               capture_output=True, env=self.env)
            self.assertEqual(p.returncode,0,p.stderr.decode(errors="replace"))
            return json.loads(p.stdout)

        legacy("init",legacy_root,"--title","Upgrade fixture")
        legacy("scene",legacy_root,self.file(b"Hello."),"--id","ch01","--order",10,"--origin","revision")
        char={"id":"john","name":"Hale, John","entity_type":"person","voice_profile_id":"v1","visual_profile_id":"p1"}
        cast={"schema_version":1,"characters":[char]}
        original=self.file(json.dumps(cast).encode()).read_bytes()
        saved=legacy("cast",legacy_root,self.file(original))
        old_hash=saved["event"]["sha256"]
        annotation={"schema_version":1,"scene_id":"ch01","source_sha256":hashlib.sha256(b"Hello.").hexdigest(),"status":"draft","segments":[
            {"id":"s1","kind":"dialogue","start_byte":0,"end_byte":6,"source_text":"Hello.","spoken_text":"Hello.","speaker_id":"john"}]}
        legacy("annotate",legacy_root,self.file(json.dumps(annotation).encode()),"--scene","ch01")
        report=self.run_cli("audit",root=legacy_root)["production_annotations"]
        self.assertEqual(report["invalid_cast"]["sha256"],old_hash)
        self.assertEqual(report["structural_annotation_check"],"blocked")
        self.assertEqual((legacy_root/"production/characters.json").read_bytes(),original)
        self.run_cli("validate-production",root=legacy_root,ok=False)
        self.run_cli("capture",self.file(b"Author continues."),"--role","user","--status","complete",root=legacy_root)
        self.run_cli("scene",self.file(b"Revised prose."),"--id","ch01","--order",10,"--origin","revision",root=legacy_root)
        self.run_cli("checkpoint",root=legacy_root)
        dest=self.base/"legacy.bundle"
        self.run_cli("export",dest,root=legacy_root)
        restored=self.base/"legacy-restored"
        self.git("clone","-b","main",dest,restored,root=self.base)
        self.assertEqual(self.run_cli("audit",root=restored)["production_annotations"]["invalid_cast"]["sha256"],old_hash)
        self.assertEqual((restored/"manuscript/master.md").read_bytes(),b"Revised prose.")
        bare=self.base/"legacy-remote.git"
        self.git("init","--bare","-b","main",bare,root=self.base)
        self.git("remote","add","origin",bare,root=legacy_root)
        self.assertEqual(self.run_cli("sync",root=legacy_root)["state"],"remote_verified")
        self.run_cli("cast",self.file(original),root=legacy_root,ok=False)
        char.update(unusual_name_author_confirmed=True,name_confirmation_reason="Author confirms surname-first display.")
        self.run_cli("cast",self.file(json.dumps(cast).encode()),root=legacy_root)
        self.assertIsNone(self.run_cli("audit",root=legacy_root)["production_annotations"]["invalid_cast"])
        self.assertEqual((legacy_root/"objects"/old_hash).read_bytes(),original)
        self.assertEqual(self.git("show",saved["commit"]+":production/characters.json",root=legacy_root),original)
        text="Revised prose."
        annotation["source_sha256"]=hashlib.sha256(text.encode()).hexdigest()
        annotation["segments"][0].update(source_text=text,spoken_text=text,end_byte=len(text))
        self.run_cli("annotate",self.file(json.dumps(annotation).encode()),"--scene","ch01",root=legacy_root)
        self.assertEqual(self.run_cli("validate-production",root=legacy_root)["structural_annotation_check"],"pass")

    def test_joined_name_separators(self):
        char={"id":"mara","name":"Mara","entity_type":"person","voice_profile_id":"v1","visual_profile_id":"p1"}
        cast={"schema_version":1,"characters":[char]}
        for name in ("Mara; Felix","Mara | Felix","Mara with Felix"):
            with self.subTest(name=name):
                char["name"]=name
                self.run_cli("cast",self.file(json.dumps(cast).encode()),ok=False)
        self.assertEqual(self.run_cli("audit")["events"],0)

    def test_legacy_cast_object_corruption_is_not_downgraded_to_warning(self):
        char={"id":"mara","name":"Mara","entity_type":"person","voice_profile_id":"v1","visual_profile_id":"p1"}
        saved=self.run_cli("cast",self.file(json.dumps({"schema_version":1,"characters":[char]}).encode()))
        (self.root/"objects"/saved["event"]["sha256"]).write_bytes(b"corrupt")
        self.run_cli("audit",ok=False)
        self.run_cli("capture",self.file(b"New turn"),"--role","user",ok=False)


if __name__ == "__main__":
    unittest.main()
