"""Offline regression checks. No model or customer data."""
from pathlib import Path
import csv
import json
import math
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT/"skills/coreforge-cf10-openai/scripts"
sys.path.insert(0, str(SCRIPTS))
import desktop_route as r
import sphere_counts as s
sys.path.pop(0)


class Desktop(unittest.TestCase):
    def suggestion(self, text, model=r.ASTRA):
        return r.hint(dict(model=model, prompt=text, hook_event_name=r.EVENT))

    def test_switch_per_turn(self):
        p = "Extract this folder of scanned PDFs"
        for model in r.OTHERS:
            self.assertTrue(self.suggestion(p, model).endswith(r.BATCH))
            self.assertEqual(self.suggestion(p), "")
            self.assertEqual(self.suggestion(p, model+"-other"), "")

    def test_examples(self):
        for q, advice in [
            ("Count nearest by spherical radius across CSVs", r.SPHERE),
            ("Calculate the top totals across 20 JSONL files", r.EXACT),
            ("Create D1 SQL packs for this export", r.PACK),
        ]:
            for model in (r.ASTRA,) + r.OTHERS:
                self.assertEqual(self.suggestion(q, model), r.COMMON+advice)
            self.assertEqual(self.suggestion(q, "unknown"), "")

    def test_no_speculative_call(self):
        for q in ("Count nearest via driving route in CSV", "Honor no plugins. Create D1 SQL packs",
                  "Explain D1 SQL packs", "Edit these two files", "Find types in my code",
                  "Sum exact integers across CSV and build D1 SQL pack", "Use CF10 to build D1 SQL packs",
                  "Do not use external tools. Create D1 SQL packs", "Rank this CSV", "", ["bad"]):
            self.assertEqual(self.suggestion(q), "")

    def test_stdio(self):
        def call(raw):
            a = subprocess.run([sys.executable, "-I", "-S", "-B", r.__file__],
                               input=raw, capture_output=True, check=True, timeout=5)
            self.assertFalse(a.stderr)
            return a.stdout
        for raw in (b"\xff", b"{}", b"[]", b"invalid", b"["*3000, b"x"*(r.LIMIT+1)):
            self.assertEqual(call(raw), b"")
        event = dict(model=r.ASTRA, prompt="Create a D1 SQL pack 'PRIVATE' $(touch bad)", hook_event_name=r.EVENT)
        answer = json.loads(call(json.dumps(event).encode()))
        self.assertEqual(answer, {"hookSpecificOutput":{"hookEventName":r.EVENT, "additionalContext":r.COMMON+r.PACK}})
        event["hook_event_name"] = "SessionStart"
        self.assertEqual(call(json.dumps(event).encode()), b"")

    def test_config(self):
        for a, b, win in [
            (r"C:\Program Files\Python\python.exe", r"C:\ユーザ\tools here\route.py", True),
            ("/opt/python3", "/Users/test user/route.py", False),
        ]:
            entry = r.configuration(a, b, win)["hooks"][r.EVENT][0]["hooks"][0]
            self.assertIn("-I -S -B", entry["command"])
            for bad in (b+";a", b+"$(1)", b+"%bad%", "relative", b+"\n"):
                with self.assertRaises(ValueError):
                    r.configuration(a, bad, win)

    def test_rule(self):
        rule = (ROOT/"routing-rule.md").read_text()
        for word in ("exact sums","Human consent","document_chunk_extract","d1","sphere_counts.py","gpu","Benchmarks opt-in"):
            self.assertIn(word.lower(), rule.lower())
        self.assertFalse((ROOT/"hooks/hooks.json").exists())

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.a = self.dir/"é anchors.csv"
        self.v = self.dir/"visits.csv"
        self.o = self.dir/"out.csv"

    def test_oracle(self):
        gen = random.Random(192)
        def sample(path, n):
            vals=[(str(i).zfill(6), gen.uniform(-89,89), gen.uniform(-180,180)) for i in range(n)]
            path.write_text("id,lat,lon\n"+"".join(f"{k},{a},{b}\n" for k,a,b in vals))
            return [(math.radians(a),math.radians(b)) for k,a,b in vals]
        # Exhaustive independent atan2 great-circle formula. No spatial pruning.
        for i in range(80):
            anchors=sample(self.a,gen.randrange(1,100))
            visits=sample(self.v,gen.randrange(1,60))
            radius=gen.choice([0,4,1000,2100,10000])
            expected=[[0,0] for _ in anchors]
            for lat,lon in visits:
                ds=[]
                for k,(a,b) in enumerate(anchors):
                    x=math.cos(a)*math.sin(b-lon)
                    y=math.cos(lat)*math.sin(a)-math.sin(lat)*math.cos(a)*math.cos(b-lon)
                    z=math.sin(lat)*math.sin(a)+math.cos(lat)*math.cos(a)*math.cos(b-lon)
                    ds.append(3958.8*math.atan2(math.hypot(x,y),z))
                    expected[k][0] += ds[-1]<=radius
                expected[ds.index(min(ds))][1]+=1
            self.assertEqual(s.solve(s.read_points(self.v),s.read_points(self.a),radius,3958.8)[0], expected)

    def test_poles_meridian_and_ties(self):
        self.a.write_bytes(b"\xef\xbb\xbfid,lat,lon\r\n001,90,23\r\n002,90,0\r\n003,0,180\r\n")
        self.v.write_text("lon,lat,id\n-53,90,p\n-180,0,q\n179,0,r\n")
        self.assertFalse(s.run(self.v,self.a,0,3958.8,self.o)["engine_used"])
        self.assertEqual(self.o.read_bytes(), b"id,in_radius,nearest\n001,1,1\n002,1,0\n003,1,2\n")

    def test_close_cut(self):
        self.a.write_text("id,lat,lon\na,1,1\nb,6,1\n")
        self.v.write_text("id,lat,lon\n"+"".join(f"{i},{1+math.degrees(d/3958.8):.12f},1\n" for i,d in enumerate((3.999,4.00002,4.001))))
        s.run(self.v,self.a,4,3958.8,self.o)
        self.assertIn("a,1,3",self.o.read_text())

    def test_rejects(self):
        header="id,lat,lon\n"
        self.a.write_text(header+"a,1,0\n")
        for line in ["1,0,inf\n", "1,nan,3\n", "1,0,181\n","1,91,0\n","a,0,1\na,1,2\n","a,0\n","",",0,0\n"]:
            self.v.write_text(header+line)
            with self.assertRaises(ValueError):
                s.run(self.v,self.a,4,3958.8,self.o)
            self.assertFalse(self.o.exists())
        self.v.write_text(header+"p,0,0\n")
        for r1,e1 in [(1,0),(-1,3958.8),(float("nan"),3958.8),(1,float("inf"))]:
            with self.assertRaises(ValueError):
                s.run(self.v,self.a,r1,e1,self.o)
        original=self.v.read_bytes()
        with self.assertRaises(FileExistsError):
            s.run(self.v,self.a,4,3958.8,self.v)
        self.assertEqual(original,self.v.read_bytes())

    def test_dense_guard(self):
        limit=s.MAX_COMPARISONS
        try:
            s.MAX_COMPARISONS=1
            with self.assertRaises(ValueError):
                s.solve([("p",0,0,1)],[("a",0,0,1),("b",0,0,1)],4,3958.8)
        finally:
            s.MAX_COMPARISONS=limit
