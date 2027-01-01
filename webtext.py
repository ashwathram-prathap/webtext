"""Print a web page's main text as Markdown, and say so when text seems to be missing."""
import copy, logging, os, re, sys, threading, unicodedata, warnings
from urllib.parse import unquote, urlsplit
warnings.filterwarnings("ignore")
import trafilatura
import urllib3
from lxml import html

BLOCKED = ("x.com", "twitter.com", "t.co", "linkedin.com", "lnkd.in", "instagram.com", "instagr.am")
def listed(host):
    """True if a host name is a refused site, however it is spelled. proofs/HostRule.lean models this for plain letters."""
    host = unicodedata.normalize("NFKC", unquote(host)).replace("\u3002", ".").rstrip(".").lower()      # %78 is x, full-width letters and dots are the plain ones
    return any(host == b or host.endswith("." + b) for b in BLOCKED)
def hosts(url):
    """The host name as the fetcher reads it and as Python reads it, or None if either cannot read the address."""
    try: found = [urllib3.util.parse_url(url).host, urlsplit(url.replace("\\", "/")).hostname]
    except Exception: return None
    return found if all(found) else None
def blocked(url):      # an address that cannot be read is refused too
    found = hosts(url)
    return found is None or any(map(listed, found))

_refused = []
_ask = urllib3.PoolManager.urlopen
def _guarded(self, method, url, *a, **k):      # every request and every redirect passes here
    if blocked(url): _refused.append(url); raise ValueError("leads to X, LinkedIn or Instagram, which are not scripted")
    return _ask(self, method, url, *a, **k)
urllib3.PoolManager.urlopen = _guarded
_pool = urllib3.PoolManager.connection_from_host
def _guarded_pool(self, host, *a, **k):      # second check, on the very name a connection is about to be opened to
    if not host or not host.isascii() or listed(host): _refused.append(host); raise ValueError("leads to X, LinkedIn or Instagram, which are not scripted")
    return _pool(self, host, *a, **k)
urllib3.PoolManager.connection_from_host = _guarded_pool
trafilatura.downloads.HAS_PYCURL = False      # the other fetcher would follow redirects without the check above

LIMIT = 60      # seconds allowed for the whole download, redirects and retries included
def decode(data, declared=""):
    """Bytes to text: byte-order mark first, then the charset the server declared, then the page's own <meta>, then a guess."""
    data = trafilatura.utils.handle_compressed_file(data)
    for mark, name in ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16")):
        if data.startswith(mark): return data.decode(name, "replace")
    meta = re.search(rb"""<meta[^>]*charset\s*=\s*["']?\s*([\w.:-]+)""", data[:4096], re.I)
    meta = meta.group(1).decode("ascii", "replace") if meta else ""
    for name in (declared, "" if meta.lower().startswith(("utf-16", "utf16")) else meta):
        name = name.strip().lower()
        try:
            if name: return data.decode("cp1252" if name in ("iso-8859-1", "iso8859-1", "latin1", "latin-1", "l1", "ascii", "us-ascii") else name)      # as browsers read these names
        except (LookupError, UnicodeDecodeError): pass
    return trafilatura.utils.decode_file(data)

def fetch(url):
    """(page, "") or (None, why not). Certificates are checked, and the whole download has LIMIT seconds."""
    cfg = copy.deepcopy(trafilatura.settings.DEFAULT_CONFIG); cfg["DEFAULT"]["INSECURE_SSL_FALLBACK"] = "off"
    said, got = [], []
    ear = logging.Handler(); ear.emit = lambda r: said.append(r.getMessage())
    log = logging.getLogger("trafilatura"); log.addHandler(ear); log.propagate = False; del _refused[:]
    job = threading.Thread(target=lambda: got.append(trafilatura.fetch_response(url, config=cfg)), daemon=True)
    job.start(); job.join(LIMIT); log.removeHandler(ear)
    why = " ".join(said)
    if job.is_alive(): return None, f"The page took more than {LIMIT} seconds. Not fetched."
    if _refused: return None, "The page leads to X, LinkedIn or Instagram, which are not scripted."
    if "SSL error" in why: return None, "The site's certificate could not be verified, so the page was not fetched."
    if "SSRF protection" in why: return None, "That is a local or private address. Only public sites are fetched; save the page and give the file instead."
    if "MAX_FILE_SIZE" in why: return None, "The page is larger than 20 MB. Not fetched."
    r = got[0] if got else None
    if r is not None and r.status != 200: return None, f"The site answered with HTTP status {r.status}, not a page."
    if r is None or len(r.data or b"") < 10: return None, "Could not fetch the page." + (" " + said[-1][:300] if said else "")
    named = re.search(r"""charset\s*=\s*["']?([\w.:-]+)""", (r.headers or {}).get("content-type", ""), re.I)
    return decode(r.data, named.group(1) if named else ""), ""

def norm(s): return re.sub(r"\W", "", s.lower())

def extract(page):
    """(text, long blocks kept, long blocks on the page). A block is a paragraph, list item, table cell, quote, definition or bare div of 12 words or more."""
    text = trafilatura.extract(page, output_format="markdown", include_tables=True) or ""
    try:
        doc = html.fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", page))
    except Exception:
        return text, 0, 0
    for e in doc.xpath("//script|//style|//noscript|//svg|//nav|//footer"):
        e.drop_tree()
    for e in doc.xpath("//li"):      # a list item that is mostly links is a menu
        if 2 * len(" ".join(e.xpath(".//a//text()"))) > len(e.text_content()): e.drop_tree()
    paras = [" ".join(p.text_content().split()) for p in doc.xpath("//p|//li[not(.//p|.//li)]|//td[not(.//p|.//li|.//td)]|//div[not(.//p|.//li|.//td|.//div|.//h1|.//h2|.//h3)]|//blockquote[not(.//p|.//li|.//td|.//div)]|//dd[not(.//p|.//li|.//td|.//div)]")]
    paras = [p for p in paras if len(p.split()) >= 12]
    have = norm(text)
    def kept(p):      # start, middle or end: formulas and footnote marks often change one of them
        p = norm(p); m = len(p) // 2
        return any(x in have for x in (p[:40], p[m-20:m+20], p[-40:]))
    return text, sum(map(kept, paras)), len(paras)

def warning(text, kept, total):
    if not text.strip():
        return "WARNING: no text found. The page may need a browser or a sign-in. Open the page itself."
    if total and kept * 5 < total * 4:
        return f"WARNING: only {kept} of {total} long blocks of text kept. Check the page itself."
    if len(text) < 500:
        return "WARNING: very little text found. Check the page itself."
    return ""

def main(args):
    if len(args) != 1 or args[0] in ("-h", "--help"):
        print("usage: webtext URL-or-FILE.html", file=sys.stderr); return 0 if args and args[0] in ("-h", "--help") else 2
    arg = args[0].strip()
    if re.match(r"https?://", arg, re.I):
        if hosts(arg) is None:
            print("Cannot read that address, so it is not fetched.", file=sys.stderr); return 2
        if blocked(arg):
            print("Not scripted: X, LinkedIn and Instagram.", file=sys.stderr); return 2
        page, why = fetch(arg)
        if page is None:
            print(why, file=sys.stderr); return 1
    elif re.match(r"[a-z][a-z0-9+.-]*://", arg, re.I):
        print("Only http:// and https:// addresses and saved HTML files are read.", file=sys.stderr); return 2
    else:
        try:
            with open(args[0], "rb") as f: page = decode(f.read())
        except OSError as e:
            print(f"Cannot read the file {args[0]}: {e.strerror}", file=sys.stderr); return 2
    text, kept, total = extract(page)
    note = warning(text, kept, total)
    if note: print(note, file=sys.stderr)
    print(text)
    return 1 if not text.strip() else 0

if __name__ == "__main__":
    try:
        code = main(sys.argv[1:]); sys.stdout.flush()
    except BrokenPipeError:      # the reader stopped early, as in "webtext page.html | head"
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno()); code = 1
    sys.exit(code)
