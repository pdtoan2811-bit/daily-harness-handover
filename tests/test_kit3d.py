#!/usr/bin/env python3
"""kit3d tests (stdlib unittest, 0 credits).  python3 -I tests/test_kit3d.py     (about 30 s; the frame test needs Chrome and is skipped without it)
Runs in a scratch repo root (a copy of tools/ + kit3d/ + the projects it needs), never touching a real project."""
import os, sys, json, shutil, subprocess, tempfile, unittest
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FTC = "2026-12-10-follow-the-creator"
def run(cmd, cwd, **kw): return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, **kw)

class Scratch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp(prefix="kit3d-test-")
        ign = shutil.ignore_patterns("__pycache__", "*.png", "*.jpg", "*.mp4", "*.glb", "*.blend*", "*.wav", "*.mp3", "frames", ".preview.log")
        shutil.copytree(os.path.join(REPO, "tools"), os.path.join(cls.root, "tools"), ignore=ign)
        shutil.copytree(os.path.join(REPO, "kit3d"), os.path.join(cls.root, "kit3d"), ignore=ign)
        os.makedirs(os.path.join(cls.root, "projects"))
        fx = os.path.join(REPO, "tests", "fixtures", "ftc-snapshot"); cls.has_ftc = os.path.isdir(fx)    # frozen copy of the Follow The Creator inputs (the live project keeps changing)
        if cls.has_ftc: shutil.copytree(fx, os.path.join(cls.root, "projects", FTC))
        d = os.path.join(cls.root, "projects", "kit-demo"); os.makedirs(os.path.join(d, "assets", "blockout"))
        shutil.copy(os.path.join(REPO, "kit3d", "examples", "demo", "brief.md"), os.path.join(d, "brief.md"))
        shutil.copy(os.path.join(REPO, "kit3d", "examples", "demo", "stage.py"), os.path.join(d, "assets", "blockout", "stage.py"))
        open(os.path.join(d, "assets", "coverage.md"), "w").write("# Coverage\n")
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.root, ignore_errors=True)
    def P(self, *a): return os.path.join(self.root, *a)

class TestRegression(Scratch):
    def test_kit_port_equals_hand_written_stage(self):
        """the kit rebuild of Follow The Creator must reproduce the hand-written stage.py's animatic.json and coverage.md BYTE FOR BYTE, from the pristine files."""
        if not self.has_ftc: self.skipTest("Follow The Creator project not in this checkout")
        pd = self.P("projects", FTC); cov = os.path.join(pd, "assets", "coverage.md"); an = os.path.join(pd, "assets", "blockout", "animatic.json")
        pc, pa = open(cov, "rb").read(), open(an, "rb").read()
        r = run([sys.executable, "-I", os.path.join(pd, "assets", "blockout", "stage.py")], self.root); self.assertEqual(r.returncode, 0, r.stderr[-500:])
        ref_c, ref_a = open(cov, "rb").read(), open(an, "rb").read()
        open(cov, "wb").write(pc); open(an, "wb").write(pa)                       # back to pristine, so nothing but the kit decides the output
        r = run([sys.executable, "-I", self.P("kit3d", "examples", "ftc_stage.py"), pd], self.root); self.assertEqual(r.returncode, 0, r.stderr[-500:])
        self.assertEqual(open(an, "rb").read(), ref_a, "animatic.json differs"); self.assertEqual(open(cov, "rb").read(), ref_c, "coverage.md differs")
    def test_ftc_passes_blockcheck_and_flags_the_known_confusing_shot(self):
        if not self.has_ftc: self.skipTest("no FTC")
        r = run([sys.executable, "-I", self.P("kit3d", "build.py"), self.P("kit3d", "examples", "ftc_stage.py"), "--project", self.P("projects", FTC)], self.root)
        self.assertIn("PASS 9 rules", r.stdout); self.assertIn("S5 mira fills 41%", r.stdout, "the frame-coverage rule should flag the S5 mess seen on the real frame")

class TestDemoFilm(Scratch):
    def build(self, *extra): return run([sys.executable, "-I", self.P("kit3d", "build.py"), self.P("kit3d", "examples", "demo", "stage.py"), "--project", self.P("projects", "kit-demo")] + list(extra), self.root)
    def test_new_film_passes_every_check_by_construction(self):
        r = self.build(); self.assertEqual(r.returncode, 0, r.stdout[-800:]); self.assertIn("blockcheck       ", r.stdout); self.assertIn("PASS 9 rules", r.stdout)
        c = run([sys.executable, "-I", self.P("tools", "covcheck.py"), "kit-demo"], self.root); self.assertIn("0 error(s)", c.stdout, c.stdout[-600:])
    def test_emits_everything(self):
        self.build(); cov = open(self.P("projects", "kit-demo", "assets", "coverage.md")).read()
        for needle in ("## BLOCKOUT", "- A-C1 - ", "## PEOPLE", "RIGHT-handed", "## INTERACTIONS", "REST:", "GRIP:", "FORCE:", "STAYS:", "END:", "## REFERENCE MAP", "@magnifier -> ", "PROP SHEET "): self.assertIn(needle, cov, needle)
        a = json.load(open(self.P("projects", "kit-demo", "assets", "blockout", "animatic.json"))); self.assertEqual(len(a["shots"]), 6); self.assertTrue(a["look"].get("faceless"))
    def test_words_are_generated_from_the_numbers(self):
        sys.path.insert(0, self.root)
        try:
            from kit3d.stage import describe
            self.assertEqual(describe([0, 0, 1], [0, 5, 1], [0, -1, 1], [0, 5, 1], 35), "looking NORTH, 1.0 m high, 35 mm, pull back 1.0 m")
            self.assertEqual(describe([0, 0, 2.4], [3, 0, .5], [0, 0, 2.0], [3, 0, .5], 50), "looking EAST and DOWN, 2.4 m high, 50 mm, crane down 0.4 m")
            self.assertIn("10° orbit at 1.4 m radius", describe([1, 0, 1], [0, 0, 1], [1, 0, 1], [0, 0, 1], 85, dict(r=1.4, a0=0, a1=10)))
        finally: sys.path.remove(self.root)
    def test_a_wrong_camera_is_caught(self):
        """break a preset on purpose: ots from 0.5 m behind Theo (limit 100 so the preset does not back off) must be an ERROR (a body filling the frame)."""
        p = self.P("projects", "kit-demo", "assets", "blockout", "stage_bad.py"); s = open(self.P("kit3d", "examples", "demo", "stage.py")).read()
        s = s.replace("near=\"theo\", far=\"mira\", t=4.5, track=(0.0, 1.0))", "near=\"theo\", far=\"mira\", t=4.5, dist=0.5, limit=100)").replace('"2": "mira.head"', '"2": "mira.head theo.head"')
        self.assertNotEqual(s, open(self.P("kit3d", "examples", "demo", "stage.py")).read()); open(p, "w").write(s.replace('os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")', repr(self.root)))
        r = run([sys.executable, "-I", self.P("kit3d", "build.py"), p, "--project", self.P("projects", "kit-demo")], self.root); self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stdout, r"ERROR S2 theo fills \d+%")
    def test_ots_backs_off_to_the_limit(self):
        sys.path.insert(0, self.root)
        try:
            from kit3d import Stage, cams, cover, BC
            st = Stage(self.P("projects", "kit-demo")); st.scene("london_street")
            st.cast("mira").at(0, -1.0, 0, 0, 0); st.cast("theo").at(0, 0.6, 0, 0, 180)
            cams.ots(st, 1, "A-C1", "@x", near="theo", far="mira", t=1.0, dist=0.6)
            pr = st.presets["1"]; self.assertLessEqual(pr["near_pct"], cover.LIMIT_NEAR); self.assertGreater(pr["backed_off"], 0)
        finally: sys.path.remove(self.root)
    def test_two_shot_stays_inside_the_room(self):
        sys.path.insert(0, self.root)
        try:
            from kit3d import Stage, cams
            st = Stage(self.P("projects", "kit-demo")); st.scene("london_street")
            st.cast("mira").at(0, -1.0, 0, 0, 0); st.cast("theo").at(0, 0.6, 0, 0, 180)
            p, _ = cams.two_shot(st, 1, "A-C1", "@x", "mira", "theo", 1.0, lens=35, side="S"); self.assertIsNotNone(st.room_at(p)); self.assertTrue(st.presets["1"]["fits_room"])
        finally: sys.path.remove(self.root)
    def test_frame_cli_shows_the_right_shot(self):
        if not os.path.exists("/usr/bin/google-chrome") and not os.environ.get("CHROME"): self.skipTest("no Chrome")
        self.build(); idx = self.P("projects", "kit-demo", "edit", "hf_animatic", "index.html"); out = self.P("frames")
        r = run(["node", self.P("kit3d", "frame.mjs"), "--file", idx, "--out", out, "1.5", "7.5", "17"], self.root, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-400:]); lines = r.stdout.splitlines(); self.assertEqual(len(lines), 3)
        for line, want in zip(lines, ("S1 ", "S3 ", "S6 ")): self.assertIn(want, line)
        self.assertEqual(len([f for f in os.listdir(out) if f.endswith(".png")]), 3)
        self.assertGreater(os.path.getsize(os.path.join(out, "t1_50.png")), 5000)

if __name__ == "__main__": unittest.main(verbosity=2)
