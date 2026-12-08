# HDTP v1 Internet-Draft preparation

This is an **unsubmitted individual draft** for review, not an IETF document or an
Internet Standard. The first manuscript is `draft-agrawal-hdtp-00.xml` in standalone
RFCXML v3. "Experimental" is a provisional intended status, not an approval.

The source is HDTP 1.0.1, tag `v1.0.1`, commit
`628ca3240697c1a49612143a8cd424beb347b8db` (October 16, 2026). This conversion
does not change the release, schema, vectors, or protocol. It does not pull
from `1.0.2-draft`, any newer SEP, or the proposed email binding.

One manuscript keeps certificate validation, contact establishment, permission
checks and sealed transport reviewable together. The contribution is the
person-controlled root and the authority delegated to a hosting endpoint; the
MCP tool surface is the binding actually specified by v1. A transport-neutral
subset or another binding would be a separate editorial or protocol decision.

## Coverage and review

- Released Sections 1–14 retain their order and source numbers. Introduction,
  terminology, privacy, and IANA sections are editorial additions. Existing
  wording, key words, examples and limitations were carried over, not changed
  through the SEP process.
- Appendix A includes the worked examples. Appendix B includes the corpus
  description, a commit-pinned source link and the SHA-256 of the exact JSON
  fence body. It does not duplicate tens of kilobytes of long cryptographic
  blobs into the document. The JSON's released fixture bytes remain authoritative.
- Mermaid diagrams are carried as source artwork for the first pass. Review
  text-width warnings and replace them with legible ASCII or SVG as needed
  before submission; keep the protocol text and examples unchanged.
- Check the terminology and trust boundaries against
  [WIMSE AIMS](https://datatracker.ietf.org/doc/draft-ietf-wimse-aims/) and
  [Agent Identity Protocol](https://datatracker.ietf.org/doc/draft-prakash-aip/).
  This is related-work review, not a claim that the designs are equivalent.
- Validate the normative/informative split and dependency versions, especially
  MCP revision independence and WebAuthn PRF. Resolve any ambiguous requirement
  through the existing SEP process, not the format conversion. Confirm whether
  an actual registry action is needed; the draft makes no IANA request.
- Independent implementation evidence is not claimed. Retain released vectors
  and report which projects or language ports actually exercised them.

## Rebuild and validate locally

Run from the repository root with Git, Python 3 and Pandoc 3. The release
commit must be present in the local clone. The conversion needs no network or
Python packages and stops on unsupported Markdown or a broken cross-reference.

```sh
python3 ietf/build.py
python3 ietf/build.py --check
xml2rfc --text --out /tmp/draft-agrawal-hdtp-00.txt ietf/draft-agrawal-hdtp-00.xml
xml2rfc --html --out /tmp/draft-agrawal-hdtp-00.html ietf/draft-agrawal-hdtp-00.xml
```

Then run [IETF idnits](https://author-tools.ietf.org/idnits) on the rendered
draft. These commands do not deploy, release, or upload anything.

## Before a maintainer submits

Confirm the public author contact email and intended status, refresh the draft
date and regenerate it, and review the source attribution and applicable
[BCP 78/79 requirements](https://authors.ietf.org/en/required-content) with the
rights holder. This review copy does not include a guessed author email or an
IPR claim. The repository's CC BY 4.0 prose and separate OWFa patent terms remain
as stated in [NOTICE](../NOTICE); the RFCXML header only selects the standard
draft boilerplate. The maintainer must approve the exact submission version.
Do not upload or send it to reviewers automatically.
