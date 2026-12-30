# HDTP IETF build

Edit HDTP only in [the canonical specification](../docs/specification/). This
directory contains RFCXML conversion tooling and an Internet-Draft template.
Protocol section text and order come from the same committed Markdown and index used by the PDF
and web renderers. All three read the same Markdown bibliography, `references.md` beside each version's pages ([1.0's](../docs/specification/1.0/references.md)). Protocol changes still go through the existing
specification process.

## Edit the draft layout

Use [draft.xml](draft.xml) to edit the title, abstract, or draft-specific
sections. Add or reorder standard RFCXML `<section>` elements there. Each
section anchor must be unique. The `<spec-*/>` slots insert the introduction, source attribution, protocol
body, bibliography, and appendices. Keep one of each slot. The builder
fills the draft name, version, and date placeholders. Write a literal dollar
sign as `$$` in the template.

## Generate a review artifact

From the repository root, with Git, Node.js, Python 3.10+, and Pandoc 3.
Install the renderer for `make ietf-check` with `pipx install xml2rfc==3.35.0`.
The check compares the XML, verifies the source attribution, and uses xml2rfc
to generate plain text and HTML offline. For PDF and web HTML, run `npm ci` first.

```sh
make ietf-check                # newest released directory as of HEAD
make ietf-check REF=v1.0.1      # exact historical protocol text instead
make formats                   # build PDF, web HTML and RFCXML from one commit
```

Use `VERSION=1.0` to select a released directory and `IETF_OUT=...` to
override the ignored `dist/ietf/` output directory. A numbered directory at
HEAD is a preview of committed content, not necessarily the bytes at a release
tag. Build from the tag for a released snapshot. The compiler never reads
uncommitted spec text or a draft (`docs/specification/draft*/`).
For old tags without a bibliography, all formats use the one committed for
that version in the current tooling checkout. The output identifies the source commit and includes a hash and immutable link
for the Appendix B JSON. The draft date defaults to the source commit's UTC
date so identical inputs give identical output.

GitHub Actions builds all three formats on pull requests, pushes to main, and
version tags. Only the RFCXML review output is uploaded as a workflow artifact.
The workflow does not publish the PDF, push files, or submit to the IETF.

## Before submission

The generated RFCXML is an individual Internet-Draft with Experimental as the
intended status, not an IETF endorsement. Confirm the public author email and
submission rights under BCP 78 and BCP 79 before uploading. The tooling never
publishes. Set the actual submission date and approved public email at build
time; neither is inferred from GitHub or an inbox.

```sh
python3 ietf/build.py --ref v1.0.1 --date YYYY-MM-DD --author-email ADDRESS
python3 ietf/build.py --check --ref v1.0.1 --date YYYY-MM-DD --author-email ADDRESS
npx @ietf-tools/idnits@3.4.0 dist/ietf/draft-agrawal-hdtp-00.txt
```

The first numbered section is the Introduction. RFCXML resolves section numbers
from anchors so the draft can add sections without changing the referenced
protocol prose. Tables become labeled records in RFCXML so they fit in plain
text. Long literal lines use reversible double-backslash folding (RFC 8792);
unfold them before copying the original data. The PDF and website still use the
canonical Markdown as written. The HTTP invitation media type is a future
registration item, not a claim of registration by this draft.

## Graphical publication

Released-spec PDF and web builds default to the same IETF outline as RFCXML,
including the abstract, numbered sections, privacy and IANA considerations,
references, and appendices. Edit `draft.xml` to change the layout of all three.
The existing branded cover, fonts, diagrams and graphical tables stay in the
PDF and web renderers. For durable links and requirement IDs, the web keeps
the original canonical anchors even when the displayed section numbers change.
The next-version editorial preview retains its working Markdown outline.

All three formats need Python 3 and Pandoc. Install the Node dependencies for
the web and PDF builds; only the IETF output also needs xml2rfc.
