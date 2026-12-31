"""Offline checks for webtext, on pages whose contents are known in advance."""
import os, subprocess, tempfile
from pathlib import Path
TOOL = Path(__file__).resolve().parent / "webtext"
def para(i): return f"Paragraph number {i} " + " ".join(f"word{i}x{j}" for j in range(20)) + "."
def run(arg):
    r = subprocess.run([str(TOOL), arg], capture_output=True, text=True); return r.returncode, r.stdout, r.stderr
def page(body): return f"<html><head><title>T</title><script>var secret='SCRIPTTEXT'</script></head><body><nav><a href='/'>NAVTEXT</a></nav>{body}</body></html>"
def on(text):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "p.html"; f.write_text(text); return run(str(f))
code, out, err = on(page("<article><h1>Title here</h1>" + "".join(f"<p>{para(i)}</p>" for i in range(12)) + "</article>"))
assert code == 0 and not err, err
pos = [out.index(f"word{i}x19") for i in range(12)]
assert pos == sorted(pos) and "SCRIPTTEXT" not in out and "NAVTEXT" not in out
print("PASS article: all 12 paragraphs, in order, no script or menu text")
code, out, err = on(page("<div id='app'></div>"))
assert "WARNING" in err; print("PASS page with only a menu warns")
code, out, err = on("<html><body><div id='app'></div></body></html>")
assert code == 1 and "WARNING: no text" in err; print("PASS empty page warns and fails")
code, out, err = on(page("<article>" + "".join(f"<p>{para(i)}</p>" for i in range(3)) + "</article><footer></footer><aside class='comments' id='comments'>" + "".join(f"<p>{para(i)}</p>" for i in range(50, 70)) + "</aside>"))
kept = sum(f"word{i}x19" in out for i in [*range(3), *range(50, 70)])
assert ("WARNING" in err) == (kept * 5 < 23 * 4), (kept, err); print(f"PASS warning agrees with an outside count ({kept} of 23 kept)")
for u in ["https://user@x.com/a", "https://x.com./a", "https://linkedin.com.", "https://t.co/a", "https://lnkd.in/a", "https://instagr.am/p/a", "https://mobile.twitter.com:443/a", "https://x.com\\@example.com/", "https://x.com/a", "https://www.linkedin.com/in/a", "https://instagram.com/reel/a", "HTTPS://X.COM/a"]:
    assert run(u)[0] == 2, u
print("PASS X, LinkedIn and Instagram refused")

import importlib.util, shutil, subprocess as sp, sys
LEAN = shutil.which("lean") or Path.home() / ".elan/bin/lean"
SRC = TOOL.parent / "webtext.py"; PY = SRC.parent / "venv/bin/python"
probe = r"""
import sys, threading, http.server, importlib.util
s = importlib.util.spec_from_file_location("w", sys.argv[1]); w = importlib.util.module_from_spec(s); s.loader.exec_module(w)
for ok in ("https://example.com/x.com", "https://netflix.com/a", "https://notx.com", "https://example.com/?u=https://x.com/a", "https://x.com.example.org/", "https://t.company/"): assert not w.blocked(ok), ok
seen = []
w.trafilatura.downloads._vet_peer = lambda host: None      # test only: the library rightly refuses local addresses
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        seen.append((self.headers["Host"].split(":")[0], self.path))
        if self.path == "/go": self.send_response(302); self.send_header("Location", f"http://localhost:{port}/secret"); self.end_headers()
        else: self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b"<html><body><p>" + b"plain words here " * 60 + b"</p></body></html>")
    def log_message(self, *a): pass
srv = http.server.HTTPServer(("127.0.0.1", 0), H); port = srv.server_port; threading.Thread(target=srv.serve_forever, daemon=True).start()
assert w.main([f"http://127.0.0.1:{port}/go"]) == 0 and seen[-1] == ("localhost", "/secret")      # redirects normally work
seen.clear(); w.BLOCKED += ("localhost",)      # stand-in for x.com, so no real request is made
assert w.main([f"http://127.0.0.1:{port}/go"]) == 1 and seen == [("127.0.0.1", "/go")], seen
"""
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "probe.py"; f.write_text(probe)
    r = sp.run([str(PY), str(f), str(SRC)], capture_output=True, text=True); assert r.returncode == 0, r.stderr
print("PASS a link that redirects to a refused site is never followed there; lookalike names still work")
xml = "<?xml version='1.0' encoding='utf-8'?>\n"
short = page("<article>" + "".join(f"<p>{para(i)}</p>" for i in range(3)) + "</article><aside class='comments' id='comments'>" + "".join(f"<{{0}}>{para(i)}</{{0}}>" for i in range(50, 80)) + "</aside>")
for tag in ("p", "li", "td", "div"):
    body = short.replace("{0}", tag)
    if tag == "td": body = body.replace("<td>", "<table><tr><td>").replace("</td>", "</td></tr></table>")
    for head in ("", xml):
        code, out, err = on(head + body); kept = sum(f"word{i}x19" in out for i in [*range(3), *range(50, 80)])
        assert ("WARNING" in err) == (kept * 5 < 33 * 4), (tag, bool(head), kept, err)
print("PASS dropped text warns whether it was in paragraphs, lists, tables or plain blocks, with or without an XML first line")

# proofs/HostRule.lean proves a listed site is refused with anything in front of it and nothing else is. The real check must agree.
import random
rng = random.Random(3); bits = ["x", "com", "t", "co", "linkedin", "www", "lnkd", "in", "twitter", "instagr", "am", "notx", "instagram", "org", "a"]
hosts = [".".join(rng.choices(bits, k=rng.randint(1, 5))) for _ in range(6000)]
hosts += [f"{pre}{s}{post}" for s in ("x.com", "twitter.com", "t.co", "linkedin.com", "lnkd.in", "instagram.com", "instagr.am") for pre in ("", "www.", "a.b.", "not", "-", *(".".join(rng.choices(bits, k=3)) + "." for _ in range(60))) for post in ("", ".org")]
r = sp.run([PY, "-I", "-c", "import sys, importlib.util\ns = importlib.util.spec_from_file_location('w', sys.argv[1]); w = importlib.util.module_from_spec(s); s.loader.exec_module(w)\nprint(' '.join(w.BLOCKED))\nfor h in sys.stdin.read().split(): print('=', str(w.blocked('https://' + h + '/p')).lower())", SRC], input="\n".join(hosts), capture_output=True, text=True)
assert r.returncode == 0, r.stderr
sites, *real = r.stdout.splitlines()
m = sp.run([LEAN, "--run", TOOL.parent / "proofs/HostRule.lean"], input="\n".join(f"h {h} {sites}" for h in hosts), capture_output=True, text=True)
assert m.returncode == 0 and "sorryAx" not in m.stdout, m.stdout + m.stderr
model = [x for x in m.stdout.splitlines() if x.startswith("=")]
assert model == real and 300 < real.count("= true") < len(real) - 300, (len(model), len(real), real.count("= true"))
print(f"PASS Lean - the host rule agrees on {len(hosts)} addresses, {real.count('= true')} refused")
