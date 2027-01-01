# What was checked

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
