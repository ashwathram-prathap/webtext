"""Print a web page's main text as Markdown, and say so when text seems to be missing."""
import re, sys, warnings
from urllib.parse import urlsplit
warnings.filterwarnings("ignore")
import trafilatura
import urllib3
from lxml import html

BLOCKED = ("x.com", "twitter.com", "t.co", "linkedin.com", "lnkd.in", "instagram.com", "instagr.am")
def blocked(url):
    host = (urlsplit(url.replace("\\", "/")).hostname or "").rstrip(".").lower()
    return any(host == b or host.endswith("." + b) for b in BLOCKED)

_ask = urllib3.PoolManager.urlopen
def _guarded(self, method, url, *a, **k):      # every request and every redirect passes here
    if blocked(url): raise ValueError("leads to X, LinkedIn or Instagram, which are not scripted")
    return _ask(self, method, url, *a, **k)
urllib3.PoolManager.urlopen = _guarded
trafilatura.downloads.HAS_PYCURL = False      # the other fetcher would follow redirects without the check above

def norm(s): return re.sub(r"\W", "", s.lower())

def extract(page):
    """(text, long blocks kept, long blocks on the page). A block is a paragraph, list item, table cell or bare div of 12 words or more."""
    text = trafilatura.extract(page, output_format="markdown", include_tables=True) or ""
    try:
        doc = html.fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", page))
    except Exception:
        return text, 0, 0
    for e in doc.xpath("//script|//style|//noscript|//svg|//nav|//footer"):
        e.drop_tree()
    for e in doc.xpath("//li"):      # a list item that is mostly links is a menu
        if 2 * len(" ".join(e.xpath(".//a//text()"))) > len(e.text_content()): e.drop_tree()
    paras = [" ".join(p.text_content().split()) for p in doc.xpath("//p|//li[not(.//p|.//li)]|//td[not(.//p|.//li|.//td)]|//div[not(.//p|.//li|.//td|.//div|.//h1|.//h2|.//h3)]")]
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
    if len(args) != 1:
        print("usage: webtext URL-or-FILE.html", file=sys.stderr); return 2
    if re.match(r"https?://", args[0], re.I):
        if blocked(args[0]):
            print("Not scripted: X, LinkedIn and Instagram.", file=sys.stderr); return 2
        page = trafilatura.fetch_url(args[0])
        if not page:
            print("Could not fetch the page, or it leads to X, LinkedIn or Instagram.", file=sys.stderr); return 1
    else:
        page = open(args[0], encoding="utf-8", errors="replace").read()
    text, kept, total = extract(page)
    note = warning(text, kept, total)
    if note: print(note, file=sys.stderr)
    print(text)
    return 1 if not text.strip() else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
