# HDTP IETF build

Edit HDTP only in [the canonical specification](../docs/specification/). This
directory contains RFCXML conversion tooling and an Internet-Draft template.
Protocol section text and order come from the same committed Markdown and index used by the PDF
and web renderers. All three read the same [Markdown bibliography](../docs/specification/references.md). Protocol changes still go through the existing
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
uncommitted spec text or the next version under `docs/specification/draft/`.
For old tags without a bibliography, all formats use the committed catalogue
from the current tooling checkout. The output identifies the source commit and includes a hash and immutable link
for the Appendix B JSON. The draft date defaults to the source commit's UTC
date so identical inputs give identical output.

GitHub Actions builds all three formats on pull requests, pushes to main, and
version tags. Only the RFCXML review output is uploaded as a workflow artifact.
The workflow does not publish the PDF, push files, or submit to the IETF.

## Before submission

The XML is a review draft, provisionally Experimental, not an IETF endorsement.
Confirm the author contact and IPR terms, review references and diagrams, agree
on IANA considerations, and set the submission date explicitly with
`python3 ietf/build.py --ref <tag> --date YYYY-MM-DD`. Run the official
renderer and [idnits](https://author-tools.ietf.org/idnits) before submitting.

```sh
xml2rfc --text dist/ietf/draft-agrawal-hdtp-00.xml
xml2rfc --html dist/ietf/draft-agrawal-hdtp-00.xml
```
