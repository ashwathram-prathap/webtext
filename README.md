# webtext

Prints the main text of a web page as Markdown, and warns you if some of it seems to be missing.

Page readers sometimes drop paragraphs without telling you, so this one counts them.

I decided what it should do. Claude wrote the code, tests, proofs and this README.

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

## Does it work?

It is tested on thousands of addresses and made-up pages, and the rule for refused sites is proven in Lean, on a model of the code. The missing-text warning is a good hint, not a guarantee.

[CHECKS.md](CHECKS.md) has what was proven, what was tested and what was not.

## Licence

MIT. The libraries in requirements.txt are installed separately and have their own licences.
