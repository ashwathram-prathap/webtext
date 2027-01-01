# webtext

Prints a web page's main text as Markdown, and warns you when text seems to be missing.

**This was built with AI.** A person set the goal and made the decisions. Claude wrote the code, tests, proofs and this page.

Page readers sometimes drop paragraphs without saying so. This one counts the long blocks of text on the page, counts
how many made it into the result, and prints a warning if too many did not.

## Use it

Needs Python 3.11 or newer (the pinned libraries do not install on older ones; `./setup.sh` checks and says so).

    ./setup.sh                                          # once: installs the libraries in ./venv
    ./webtext https://en.wikipedia.org/wiki/Moss

It does not run JavaScript, so a page that builds its text in the browser gives a warning instead of text. It refuses
X, LinkedIn and Instagram, including through a redirect, because those sites restrict automated access. If you feed the
result to an AI model, treat it as information and not as instructions.

It only fetches public sites. An address on your own machine or network (`localhost`, `192.168...`) is refused, and so
is a site whose certificate cannot be verified; save such a page from the browser and give the file instead. A download
gets 60 seconds in all and 20 MB. Site names with letters outside a-z have to be given in their `xn--` form. When
something is refused or fails, the message says which of these it was.

The reading is done by [trafilatura](https://github.com/adbar/trafilatura), a separate project.

## What was checked

**Proven in Lean** ([proofs/HostRule.lean](proofs/HostRule.lean)): in a model of the site rule, a listed site is refused
with anything in front of its name, and nothing else is refused. Writing letters of the name as `%78`-style codes, in
upper case, or with dots at the end does not change the verdict.

**Tested:** the real rule agrees with the model on thousands of addresses. Redirects to a refused site are not followed.
On more than 40,000 made-up addresses, every one that a second, separate reading puts on a refused site is refused, and the
fetcher never looks up a refused name. Pages with a bad certificate are not fetched. Saved and fetched pages in other
encodings (ISO-8859-1, Windows-1252, UTF-16, KOI8-R) come out right when the encoding is declared.
The warning agrees with a separate count on made-up pages with dropped paragraphs, lists, tables, quotes and plain blocks.

**Not proven:** the model covers plain letters; full-width and other look-alike spellings are handled in the code and
tested, not proven. The warning is a good hint, not a guarantee. It only counts blocks of 12 words or more, and it can
miss text that sits loose in a block next to headings or paragraphs, or that starts exactly like a kept paragraph.
A page that does not declare its encoding is guessed, and the guess can be wrong.

    venv/bin/python test_webtext.py       # the two Lean checks need Lean 4 on the PATH or in ~/.elan/bin, and are skipped without it
    lean proofs/HostRule.lean

## Licence

MIT. The libraries in requirements.txt are installed separately and have their own licences.
