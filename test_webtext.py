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
HAVE_LEAN = bool(shutil.which("lean")) or (Path.home() / ".elan/bin/lean").exists()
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
for tag in ("p", "li", "td", "div", "blockquote", "dd"):
    body = short.replace("{0}", tag)
    if tag == "td": body = body.replace("<td>", "<table><tr><td>").replace("</td>", "</td></tr></table>")
    if tag == "dd": body = body.replace("<dd>", "<dl><dt>name</dt><dd>").replace("</dd>", "</dd></dl>")
    for head in ("", xml):
        code, out, err = on(head + body); kept = sum(f"word{i}x19" in out for i in [*range(3), *range(50, 80)])
        assert ("WARNING" in err) == (kept * 5 < 33 * 4), (tag, bool(head), kept, err)
print("PASS dropped text warns whether it was in paragraphs, lists, tables, quotes, definitions or plain blocks, with or without an XML first line")

# --- Added after an outside audit. Expected values below are built by hand or by construction, never taken from webtext itself.
SITES = ("x.com", "twitter.com", "t.co", "linkedin.com", "lnkd.in", "instagram.com", "instagr.am")      # the README's list, typed again here
def pct(text, pick=lambda i, c: True, upper=False): return "".join((f"%{ord(c):02X}" if upper else f"%{ord(c):02x}") if pick(i, c) else c for i, c in enumerate(text))
wide = lambda text: "".join(chr(ord(c) + 0xFEE0) if c.isalnum() else c for c in text)      # full-width letters, which name lookups fold to plain ones
for site in SITES:
    for spelled in (pct(site), pct(site, upper=True), pct(site, lambda i, c: i == 0), pct(site, lambda i, c: c == "."), "www." + pct(site, lambda i, c: i % 2 == 1)):
        assert run(f"https://{spelled}/a")[0] == 2, spelled
for spelled in (wide("x.com"), "x\u3002com", "x\uff0ecom", "lin\u212aedin.com", wide("twitter") + "\uff0e" + wide("com"), "www.\uff58.com"):
    code, out, err = run(f"https://{spelled}/a"); assert code == 2 and not out and "Traceback" not in err, (spelled, code, err)
print("PASS refused sites stay refused when letters are written as %XX or in full-width form")

cases = [("--help", 0, "usage"), ("-h", 0, "usage"), ("no-such-file.html", 2, "Cannot read the file"), (tempfile.gettempdir(), 2, "Cannot read the file"), ("file:///etc/hostname", 2, "Only http"),
         ("ftp://127.0.0.1/x", 2, "Only http"), ("https://[not-an-address]/", 2, "Cannot read that address"), ("https://]@example.org/", 2, "Cannot read that address"), ("https://example.org\uff0fa", 2, "Cannot read that address")]
for arg, want, word in cases:
    code, out, err = run(arg); assert code == want and word in err and "Traceback" not in err and len(err.splitlines()) == 1 and not out, (arg, code, err)
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "long.html"; f.write_text(page("<article>" + "".join(f"<p>{para(i)}</p>" for i in range(3000)) + "</article>"))
    r = subprocess.run(f'"{TOOL}" "{f}" | head -n 1', shell=True, capture_output=True, text=True)
    assert r.stdout.startswith("Paragraph number 0 ") and r.stderr == "", r.stderr[-300:]
print(f"PASS {len(cases)} wrong arguments and a closed pipe each end in one clear line, not a Python traceback")

sample = "Caf\u00e9 na\u00efve fa\u00e7ade \u00fcber stra\u00dfe \u2013 \u201cquoted\u201d \u20ac5"
def enc_page(head, words): return f"<html><head>{head}<title>T</title></head><body><article><p>{words} and then a good many more plain words to make this paragraph long enough.</p>" + "".join(f"<p>{para(i)}</p>" for i in range(6)) + "</article></body></html>"
def on_bytes(data):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "p.html"; f.write_bytes(data); return run(str(f))
latin = sample[:29]      # the part that exists in ISO-8859-1
files = [("ISO-8859-1 named in meta", enc_page("<meta charset='iso-8859-1'>", latin).encode("latin-1"), latin),
         ("windows-1252 named in http-equiv", enc_page('<meta http-equiv="Content-Type" content="text/html; charset=windows-1252">', sample).encode("cp1252"), sample),
         ("UTF-16 with its mark", enc_page("", sample).encode("utf-16"), sample), ("UTF-8 with its mark", enc_page("", sample).encode("utf-8-sig"), sample),
         ("UTF-8, nothing declared", enc_page("", sample).encode("utf-8"), sample), ("UTF-8 that wrongly names UTF-16", enc_page("<meta charset='utf-16'>", sample).encode("utf-8"), sample),
         ("KOI8-R named in meta", enc_page("<meta charset=koi8-r>", "\u041f\u0440\u0438\u0432\u0435\u0442 \u043c\u0438\u0440").encode("koi8-r"), "\u041f\u0440\u0438\u0432\u0435\u0442 \u043c\u0438\u0440")]
for name, data, want in files:
    code, out, err = on_bytes(data); assert code == 0 and want in out and "\ufffd" not in out, (name, out[:80])
print(f"PASS saved pages in {len(files)} encodings come out with the letters that were written")

with tempfile.TemporaryDirectory() as d:
    for sub in ("bin", "other place/deep"): (Path(d) / sub).mkdir(parents=True)
    f = Path(d) / "p.html"; f.write_text(page("<article>" + "".join(f"<p>{para(i)}</p>" for i in range(12)) + "</article>"))
    os.symlink(TOOL, Path(d) / "bin/webtext"); os.symlink("../../bin/webtext", Path(d) / "other place/deep/wt")      # a direct link, and a relative link to that link
    for link in ("bin/webtext", "other place/deep/wt"):
        r = subprocess.run([str(Path(d) / link), str(f)], capture_output=True, text=True); assert r.returncode == 0 and "word11x19" in r.stdout, (link, r.stderr)
print("PASS the tool runs when started through a link, also a relative one in a folder with a space")

with tempfile.TemporaryDirectory() as d:
    fake = Path(d) / "bin"; fake.mkdir(); shutil.copy(TOOL.parent / "setup.sh", Path(d) / "setup.sh")
    (Path(d) / "requirements.txt").write_text("")
    for ver, old in (("2.7", True), ("3.9", True), ("3.10", True), ("3.11", False), ("3.12", False), ("3.13", False), ("3.20", False), ("4.0", False)):
        (fake / "python3").write_text(f"#!/bin/sh\necho {ver}\n"); (fake / "python3").chmod(0o755)      # stands in for an interpreter of that version; it builds nothing
        r = subprocess.run(["/bin/sh", str(Path(d) / "setup.sh")], capture_output=True, text=True, env={**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"})
        told = "3.11 or newer" in r.stderr and ver in r.stderr
        assert r.returncode != 0 and told == old and not (Path(d) / "venv").exists() and "Ready" not in r.stdout, (ver, r.returncode, r.stderr)
assert "3.11" in (TOOL.parent / "README.md").read_text().split("## Use it")[1].split("./setup.sh")[0]
print("PASS setup.sh stops with a plain message on Python 2.7, 3.9 and 3.10, not on 3.11 and later; the README names 3.11")

# Network checks use a server on 127.0.0.1 only. "localhost" stands in for a refused site, so no real site is contacted.
probe2 = r"""
import sys, threading, http.server, socketserver, socket, ssl, time, io, contextlib, random, unicodedata, subprocess, tempfile, os, importlib.util
from urllib.parse import unquote
s = importlib.util.spec_from_file_location("w", sys.argv[1]); w = importlib.util.module_from_spec(s); s.loader.exec_module(w)
w.trafilatura.downloads._vet_peer = lambda host: None      # test only: the library rightly refuses local addresses
SITES = ("x.com", "twitter.com", "t.co", "linkedin.com", "lnkd.in", "instagram.com", "instagr.am")
def rule(host):      # the README's rule, written again: a listed site with anything in front of it
    host = host.rstrip(".").lower(); return any(host == b or host.endswith("." + b) for b in SITES + ("localhost",))
seen = []
text = "Caf\u00e9 na\u00efve fa\u00e7ade \u00fcber stra\u00dfe"; cyr = "\u041f\u0440\u0438\u0432\u0435\u0442 \u043c\u0438\u0440"
def doc(words, head=""): return "<html><head>%s</head><body><article>%s</article></body></html>" % (head, "".join("<p>%s, paragraph %d of plain words that is long enough to count as a block of text here.</p>" % (words, i) for i in range(12)))
ENC = {"latin1-header": ("text/html; charset=iso-8859-1", doc(text).encode("latin-1"), text), "cp1251-header": ("text/html; charset=windows-1251", doc(cyr).encode("cp1251"), cyr),
       "header-beats-meta": ('text/html; charset="utf-8"', doc(text, "<meta charset='iso-8859-1'>").encode("utf-8"), text), "meta-only": ("text/html", doc(text, "<meta charset='iso-8859-1'>").encode("latin-1"), text),
       "unknown-name": ("text/html; charset=no-such-charset", doc(text).encode("utf-8"), text), "utf8-plain": ("text/html", doc(text).encode("utf-8"), text)}
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        seen.append((self.headers["Host"].split(":")[0], self.path)); p = self.path
        if p.startswith("/r/"):      # /r/<status>/<hex of Location>
            _, _, code, loc = p.split("/", 3); self.send_response(int(code)); self.send_header("Location", bytes.fromhex(loc).decode().replace("PORT", str(port))); self.send_header("Content-Length", "0"); self.end_headers(); return
        if p == "/503": self.send_response(503); self.send_header("Content-Length", "0"); self.end_headers(); return
        if p == "/404": self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers(); return
        if p.startswith("/enc/"):
            ctype, body, _ = ENC[p[5:]]; self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        if p == "/drip":
            try:
                for i in range(16): self.wfile.write(b"<p>x</p>"); self.wfile.flush(); time.sleep(0.5)
            except Exception: pass
        self.wfile.write(doc("plain words").encode())
    def log_message(self, *a): pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
srv = S(("127.0.0.1", 0), H); port = srv.server_port; threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}"
def go(url):
    seen.clear(); o, e = io.StringIO(), io.StringIO(); t = time.time()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e): code = w.main([url])
    return code, o.getvalue(), e.getvalue(), time.time() - t, list(seen)

# encodings declared by the server
for name, (ctype, body, want) in ENC.items():
    code, out, err, dt, s = go(f"{base}/enc/{name}"); assert code == 0 and out.count(want) == 12 and "\ufffd" not in out, (name, out[:60])
print(f"PASS fetched pages in {len(ENC)} declared encodings come out with the letters that were sent; the server's charset wins over the page's")

# percent-encoded names, directly and through every kind of redirect
assert go(f"{base}/r/302/{f'http://l%6fcalhost:PORT/secret'.encode().hex()}")[4][-1] == ("localhost", "/secret")      # without the rule, this spelling does reach localhost
w.BLOCKED += ("localhost",)
spellings = ["l%6fcalhost", "%6c%6f%63%61%6c%68%6f%73%74", "LOCAL%48OST", "local%68ost.", "www.l%4Fcalhost", "localhost%2e", "a%2elocalhost"]
for sp in spellings:
    code, out, err, dt, s = go(f"http://{sp}:{port}/secret"); assert code == 2 and s == [] and not out, (sp, code, s)
n = 0
for status in (301, 302, 303, 307, 308):
    for sp in spellings + ["localhost", "LocalHost."]:
        for loc in (f"http://{sp}:PORT/secret", f"//{sp}:PORT/secret", f"http://u@{sp}:PORT/secret", f"http:\\\\{sp}:PORT/secret"):
            code, out, err, dt, s = go(f"{base}/r/{status}/{loc.encode().hex()}"); n += 1
            assert code == 1 and not out and all(h == "127.0.0.1" and p.startswith("/r/") for h, p in s), (status, loc, code, s)      # only the redirecting page was ever asked
            if "\\\\" not in loc: assert len(s) == 1 and "X, LinkedIn or Instagram" in err, (loc, s, err)      # (a Location with backslashes is read as a path on the same server)
w.BLOCKED = w.BLOCKED[:-1]
print(f"PASS {len(spellings)} %XX spellings of a refused name are refused directly, and never reached through {n} redirects")

# the host that is judged is the host that is looked up: record every name lookup, connect nowhere
asked = []
def lookup(host, *a, **k): asked.append(host); raise socket.gaierror("test: no lookups")
real_lookup = socket.getaddrinfo; socket.getaddrinfo = lookup
def outside(url):      # a second, separate reading of the host in a URL, after the WHATWG URL rules: tabs and newlines vanish, the authority ends at / \ ? or #, the host follows the last @
    rest = url.split("://", 1)[1].replace("\t", "").replace("\n", "").replace("\r", "")
    for stop in "/\\?#": rest = rest.split(stop, 1)[0]
    host = rest.rsplit("@", 1)[-1]
    if not host.startswith("["): host = host.rsplit(":", 1)[0] if ":" in host else host
    return unicodedata.normalize("NFKC", unquote(host)).replace("\u3002", ".")
rng = random.Random(20270101)
bits = ["x.com", "t.co", "twitter.com", "lnkd.in", "example.org", "notx.com", "a", "www.", ".", "..", "@", ":", "/", "\\", "?", "#", "%2e", "%2E", "%40", "%2f", "%78", "%58", "%74", "%63%6f", "%6D", "%", "%2", "%zz", "%25", ":443", "[", "]", "\t", " ", "X.COM", "T.Co", ";", "user", "\u3002", "\uff0e", "\uff58", "\uff43\uff4f\uff4d", "\uff20", "\uff0f", "\uff03", "\uff1f", "\uff1a", "\u212a", "-", "_"]
fuzz = ["https://" + "".join(rng.choices(bits, k=rng.randint(1, 7))) for _ in range(40000)]
fuzz += [f"https://{pre}{''.join(c if rng.random() < .5 else rng.choice(['%%%02x', '%%%02X']) % ord(c) for c in site)}{post}" for site in SITES for pre in ("", "www.", "a.b.", "u@", "u:p@") for post in ("", "/", ":443/p", ".", "./p?q#f", "?q", "#f") for _ in range(12)]
must = sum(rule(outside(u)) for u in fuzz); missed = [u for u in fuzz if rule(outside(u)) and not w.blocked(u)]
assert not missed and must > 3000, (len(missed), must, [ascii(u) for u in missed[:8]])
quiet = io.StringIO(); reached = []; tried = 0
with contextlib.redirect_stderr(quiet):
    for u in fuzz[::5]:
        del asked[:]
        if not w.blocked(u): w.fetch(u); tried += 1
        else: w.trafilatura.fetch_response(u)      # even when the first check is skipped, the fetcher must not look the name up
        reached += [(u, h) for h in asked if rule(h) or not h.isascii()]
assert not reached and tried > 500, (tried, [ascii(x) for x in reached[:8]])
print(f"PASS {len(fuzz)} made-up addresses (seed 20270101): all {must} that a separate reading puts on a refused site are refused; of {len(fuzz[::5])} sent to the fetcher, none caused a lookup of a refused name")
# and nothing else is refused: ordinary addresses that only mention the sites pass, and the name looked up is the name written
safe = ["example.org", "notx.com", "x.com.example.net", "t.company", "twitter.community", "linkedin.com.example.org", "xn--x-0ga.com", "instagram.org", "t.co.uk", "ex.com", "at.co"]
words = ["x.com", "twitter.com", "%78.com", "t.co", "a", "b", "instagram.com", "%2e", "@", ":", "linkedin.com"]
n = 0
for i in range(3000):
    host = rng.choice(["", "www.", "a.b.", "x.", "com."]) + rng.choice(safe)
    u = f"http{rng.choice(['', 's'])}://{rng.choice(['', 'u@', 'x.com@', 'u:t.co@'])}{host.upper() if rng.random() < .3 else host}{rng.choice(['', ':80', ':8443', '.'])}/{'/'.join(rng.choices(words, k=rng.randint(0, 3)))}{rng.choice(['', '?u=https://x.com/a', '#@x.com', '?@t.co'])}"
    assert not w.blocked(u), u
    if i % 6 == 0:
        del asked[:]
        with contextlib.redirect_stderr(quiet): w.fetch(u)
        assert [h.rstrip(".").lower() for h in asked] == [host], (u, asked); n += 1
socket.getaddrinfo = real_lookup
print(f"PASS 3000 ordinary addresses that only mention the sites are not refused; for {n} of them the one name looked up is exactly the name written")

# certificates
openssl = __import__("shutil").which("openssl")
if not openssl: print("SKIP certificate check: it needs the openssl command to make a throwaway certificate")
else:
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", d + "/k.pem", "-out", d + "/c.pem", "-days", "1", "-subj", "/CN=wrong.invalid"], capture_output=True, text=True); assert r.returncode == 0, r.stderr
        tls = S(("127.0.0.1", 0), H); ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(d + "/c.pem", d + "/k.pem")
        tls.socket = ctx.wrap_socket(tls.socket, server_side=True); threading.Thread(target=tls.serve_forever, daemon=True).start()
        code, out, err, dt, s = go(f"https://127.0.0.1:{tls.server_port}/ok")
        assert code == 1 and not out and s == [] and "certificate" in err, (code, s, err)
    print("PASS a page behind a self-signed certificate for another name is not fetched, and the message says why")

# messages and time limit
code, out, err, dt, s = go(f"{base}/404"); assert code == 1 and "404" in err and "X, LinkedIn" not in err, err
w.LIMIT = 3
code, out, err, slow, s = go(f"{base}/drip"); assert code == 1 and not out and 2.5 < slow < 6 and "3 seconds" in err, (code, slow, err)
code, out, err, dt, s = go(f"{base}/ok"); assert code == 0 and not err and "paragraph 11" in out, err      # an ordinary page is untouched by the limit
print(f"PASS a page that answers 404 says so; a page that trickles for 8 seconds is given up at the limit (set to 3 s here, stopped after {slow:.1f} s)")
"""
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "probe2.py"; f.write_text(probe2, encoding="utf-8")
    r = sp.run([str(PY), str(f), str(SRC)], capture_output=True, text=True); print(r.stdout, end=""); assert r.returncode == 0, r.stderr[-3000:]

# a local address: the refusal is the library's, and the message must say so (no server needed beyond a listening port)
import socket
lis = socket.socket(); lis.bind(("127.0.0.1", 0)); lis.listen(5)
code, out, err = run(f"http://127.0.0.1:{lis.getsockname()[1]}/page.html"); lis.close()
assert code == 1 and not out and "local or private" in err and "LinkedIn" not in err and len(err.splitlines()) == 1, err
print("PASS a local address is refused with a message that names the real reason")

# proofs/HostRule.lean proves a listed site is refused with anything in front of it and nothing else is. The real check must agree.
import random
rng = random.Random(3); bits = ["x", "com", "t", "co", "linkedin", "www", "lnkd", "in", "twitter", "instagr", "am", "notx", "instagram", "org", "a"]
hosts = [".".join(rng.choices(bits, k=rng.randint(1, 5))) for _ in range(6000)]
hosts += [f"{pre}{s}{post}" for s in ("x.com", "twitter.com", "t.co", "linkedin.com", "lnkd.in", "instagram.com", "instagr.am") for pre in ("", "www.", "a.b.", "not", "-", *(".".join(rng.choices(bits, k=3)) + "." for _ in range(60))) for post in ("", ".org")]
spell = random.Random(7)
def respell(h):      # the same name with some letters as %XX (either case of hex digit), some in upper case, maybe final dots; now and then a stray % that is no escape
    out = "".join(f"%{ord(c):02x}" if (k := spell.random()) < .25 else f"%{ord(c):02X}" if k < .4 else c.upper() if k < .6 else c for c in h)
    return out + spell.choice(["", "", "", ".", "..", "%2e", "%", "%4", "%zz", "%%41"])
spelled = [respell(h) for h in hosts]
if not HAVE_LEAN:
    print("SKIP the two Lean checks: no lean on PATH or in ~/.elan/bin (the model is proofs/HostRule.lean)"); sys.exit(0)
code_for = "import sys, importlib.util\ns = importlib.util.spec_from_file_location('w', sys.argv[1]); w = importlib.util.module_from_spec(s); s.loader.exec_module(w)\nprint(' '.join(w.BLOCKED))\nfor h in sys.stdin.read().split(): print('=', str(w.%s).lower())"
r = sp.run([PY, "-I", "-c", code_for % "blocked('https://' + h + '/p')", SRC], input="\n".join(hosts), capture_output=True, text=True)
assert r.returncode == 0, r.stderr
sites, *real = r.stdout.splitlines()
m = sp.run([LEAN, "--run", TOOL.parent / "proofs/HostRule.lean"], input="\n".join(f"h {h} {sites}" for h in hosts), capture_output=True, text=True)
assert m.returncode == 0 and "sorryAx" not in m.stdout, m.stdout + m.stderr
model = [x for x in m.stdout.splitlines() if x.startswith("=")]
assert model == real and 300 < real.count("= true") < len(real) - 300, (len(model), len(real), real.count("= true"))
print(f"PASS Lean - the host rule agrees on {len(hosts)} addresses, {real.count('= true')} refused")
r = sp.run([PY, "-I", "-c", code_for % "listed(h)", SRC], input="\n".join(spelled), capture_output=True, text=True)
assert r.returncode == 0, r.stderr
sites, *real = r.stdout.splitlines()
m = sp.run([LEAN, "--run", TOOL.parent / "proofs/HostRule.lean"], input="\n".join(f"n {h} {sites}" for h in spelled), capture_output=True, text=True)
# Which standard axioms a proof leans on differs between Lean versions, so any of the three standard ones is
# accepted, and a theorem that needs none at all. Anything else, sorryAx included, fails.
import re
axioms = re.findall(r"(?m)^'[^']+' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])$", m.stdout)
extra = {a.strip() for x in axioms for a in x.split(",") if a.strip()} - {"propext", "Quot.sound", "Classical.choice"}
assert m.returncode == 0 and len(axioms) == 4 and not extra, (extra, [x for x in m.stdout.splitlines() if "axioms" in x], m.stderr)
model = [x for x in m.stdout.splitlines() if x.startswith("=")]
plain = ["= " + str(any(h.rstrip(".") == b or h.rstrip(".").endswith("." + b) for b in sites.split())).lower() for h in hosts]      # the verdict on the name before it was respelled
same = [a == b for a, b, h in zip(real, plain, spelled) if not h.endswith(("%", "%4", "%zz", "%%41"))]
assert model == real and len(real) == len(spelled) and all(same) and len(same) > 4000 and 300 < real.count("= true") < len(real) - 300, (len(model), len(real), real.count("= true"), sum(same), len(same))
print(f"PASS Lean - the spelling rule agrees on {len(spelled)} names written with %XX, upper case and final dots, {real.count('= true')} refused; no sorry, no added axioms")
