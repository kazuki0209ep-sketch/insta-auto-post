import json, os, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
S = {}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, d, c=200): b = json.dumps(d).encode(); self.send_response(c); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = urlparse(self.path).path
        if "refresh" in p: return self.out({"access_token": "NEW", "expires_in": 5183944})
        if self.headers.get("Authorization") != "Bearer T": return self.out({"error": {"message": "bad token", "code": 190}}, 400)
        if p.endswith("/me"): return self.out({"user_id": "9", "username": "test"})
        if p.endswith("/media"): return self.out({"data": S["media"]})
        S["polls"] += 1; self.out({"status_code": S["status"] if S["polls"] > 1 else "IN_PROGRESS", "status": "x"})
    def do_POST(self):
        q = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode()); S["calls"].append((self.path, q))
        self.out({"id": "M1" if "publish" in self.path else "C1"})
srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(IG_HOST=f"http://127.0.0.1:{srv.server_port}", IG_WAIT="0", IG_TOKEN="T")
import publish as P
class T(unittest.TestCase):
    def setUp(self):
        S.update(media=[], polls=0, status="FINISHED", calls=[]); os.environ["IG_TOKEN"] = "T"
        os.chdir(tempfile.mkdtemp()); Path("queue").mkdir()
        for n, ok in (("01", False), ("02", True), ("03", True)):
            Path(f"queue/{n}.json").write_text(json.dumps({"id": n, "approved": ok, "title": "t", "caption": "本文" + n}))
    def test_normal(self):
        self.assertEqual(P.pick().name, "02.json"); P.post("queue/02.json", "https://x/02.mp4")
        self.assertEqual([c[0] for c in S["calls"]], ["/v25.0/9/media", "/v25.0/9/media_publish"])
        self.assertEqual(S["calls"][0][1]["media_type"], ["REELS"]); self.assertEqual(P.pick().name, "03.json")
        P.post("queue/02.json", "u"); self.assertEqual(len(S["calls"]), 2)
    def test_lost_record(self):
        S["media"] = [{"id": "old", "caption": "本文02"}]; P.post("queue/02.json", "u")
        self.assertEqual(S["calls"], []); self.assertEqual(P.state()["02"]["media_id"], "old")
    def test_unapproved(self):
        with self.assertRaises(P.IGError): P.post("queue/01.json", "u")
        self.assertEqual(S["calls"], [])
    def test_processing_error(self):
        S["status"] = "ERROR"
        with self.assertRaises(P.IGError): P.post("queue/02.json", "u")
        self.assertEqual(len(S["calls"]), 1); self.assertEqual(P.state(), {})
    def test_bad_token(self):
        os.environ["IG_TOKEN"] = "SECRET"
        with self.assertRaises(P.IGError) as e: P.post("queue/02.json", "u")
        self.assertNotIn("SECRET", str(e.exception))
    def test_refresh(self): P.main(["refresh", "f"]); self.assertEqual(Path("f").read_text(), "NEW")
if __name__ == "__main__": unittest.main()
