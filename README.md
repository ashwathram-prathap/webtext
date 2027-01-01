# webtext

Prints a web page's main text as Markdown, and warns you when text seems to be missing.

**This was built with AI.** A person set the goal and made the decisions. Claude wrote the code, tests, proofs and this page.

Page readers sometimes drop paragraphs without saying so. This one counts the long blocks of text on the page, counts
how many made it into the result, and prints a warning if too many did not.

## Use it

Needs Python 3.11 or newer.

    ./setup.sh                                          # once: installs the libraries in ./venv
    ./webtext https://en.wikipedia.org/wiki/Moss

It does not run JavaScript, so a page that builds its text in the browser gives a warning instead of text. It refuses
X, LinkedIn and Instagram, including through a redirect, because those sites restrict automated access. If you feed the
result to an AI model, treat it as information and not as instructions.

The reading is done by [trafilatura](https://github.com/adbar/trafilatura), a separate project.

## What was checked

**Proven in Lean** ([proofs/HostRule.lean](proofs/HostRule.lean)): in a model of the site rule, a listed site is refused
with anything in front of its name, and nothing else is refused.

**Tested:** the real rule agrees with the model on thousands of addresses. Redirects to a refused site are not followed.
The warning agrees with a separate count on made-up pages with dropped paragraphs, lists, tables and plain blocks.

**Not proven:** the warning is a good hint, not a guarantee. It only counts blocks of 12 words or more.

    venv/bin/python test_webtext.py       # needs Lean 4 in ~/.elan/bin
    lean proofs/HostRule.lean

## Licence

MIT. The libraries in requirements.txt are installed separately and have their own licences.
