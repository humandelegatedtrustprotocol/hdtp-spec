# Contributing

This repository holds the HDTP specification (`docs/specification/`), its revision history
(`CHANGES.md`), the JSON Schema of its wire objects (`schema/`), the enhancement-proposal process
(`seps/`), the test vectors of its Appendix B and the build of its whitepaper. Changes come as pull
requests and are reviewed by the maintainers (`MAINTAINERS.md`). How decisions are made is
`GOVERNANCE.md`.

## Where to start

- **A defect in the text** — a contradiction, an ambiguity, a MUST no implementation could meet, a
  vector that disagrees with its prose: open an issue ("Specification defect"), naming the version
  and section (`1.0 §14.2`).
- **A question or an idea:** open an issue ("Question or idea").
- **A change to what an implementation must do:** write a SEP. Copy `seps/TEMPLATE.md` to
  `seps/NNNN-short-title.md` with the next free number, fill in every section, and open a pull
  request with the SEP alone, status `Draft`. `seps/README.md` is the whole process, from review
  to text.
- **A correction that changes no requirement** (a typo, a broken reference, a clearer sentence): a
  pull request against the text, with its `CHANGES.md` line.
- **A security weakness:** never an issue. `SECURITY.md` says how to report it privately.

## Ground rules

- A released version's text (`docs/specification/1.0/`) changes only by a Z bump of its version
  line. Within 1.0 a Z may change what an implementation writes or accepts; `CHANGES.md` marks each
  such change. Anything that changes what an implementation must do is written first in
  `docs/specification/draft/`, or `draft-1/` for 1.x, by the process in `seps/README.md`.
- The text reads as the specification as it stands: it names no version of its own history. What
  a change altered goes in `CHANGES.md` under the version that carries it. The index page's line
  `**Version X.Y.Z · date**` is the version — the whitepaper cover parses it and the identity
  library's tests hold their `SPEC_VERSION` to its first token.
- A wire-visible change is a specification edit first. Then `npm run vectors` regenerates
  `vectors/hdtp-1.0-vectors.json` from the labels in `gen.mjs` and splices the JSON back into
  Appendix B, and `npm run vectors:check` proves that the text carries the generated vectors
  unchanged and that every case does what the text says.
- Every MUST sentence is hashed in the identity library's `js/musts.json` (the `hdtp-identity`
  repository), each entry naming the test or scenario that holds it. Editing a MUST changes its
  hash and fails that library's gate until the entry is re-verified in both of its ports, so say in
  the pull request which MUSTs you touched.
- `schema/draft-1/schema.json` is generated from hdtp-identity's contract (`npm run schema`), never
  edited by hand; `npm run schema:check` fails when it differs, and when a released version's
  `schema.json` or `reference.md` is not the bytes `schema/released.sha256` names. The same command writes
  `schema/*/reference.md` from it; `npm run docs:check` fails when that page differs from what
  `schema.json` generates, or when an example in `schema/*/examples/` does not validate against it.
- Mermaid blocks must render, and a heading stays under 120 characters. The whitepaper build fails
  on either, which is how an accidental setext heading (a paragraph followed directly by `---`)
  gets caught.
- A sentence about behaviour is written after measuring it: a count, a limit or a schedule quoted
  in prose is read from the text or the code it describes, never from memory.

## Getting set up

From nothing to every build:

```
git clone https://github.com/humandelegatedtrustprotocol/hdtp-spec
git clone https://github.com/humandelegatedtrustprotocol/hdtp-identity     # beside it; for `make check`
git clone https://github.com/humandelegatedtrustprotocol/hdtp-web-kit      # beside it; private, for `make check`
cd hdtp-spec
npm ci                                 # Node 22 or later; downloads a Chrome too
brew install pandoc pipx               # or: sudo apt-get install pandoc pipx
pipx install xml2rfc==3.35.0           # then `pipx ensurepath` if the shell does not find it
make check && make formats
```

Python 3 comes with pipx. Every `make` target first names what your machine lacks for it, and how to
get it (`scripts/needs.mjs`). `HDTP_IDENTITY_DIR` and `HDTP_WEB_KIT_DIR` point at checkouts that are elsewhere, and
`PUPPETEER_EXECUTABLE_PATH` at a Chrome already on the machine. The gates one by one:

```
npm run vectors:check     # the vectors against the specification
npm run docs:check        # every section reference and link resolves; no local machine path in the text; the schema's reference page and examples
npm run spec:check        # the web renderer, the open-fonts rule and the git hooks
npm run schema:check      # the schema is what hdtp-identity's contract generates
npm run publish:check     # make publish against a stub wrangler: the two objects, their keys and types, and its refusals
npm run build             # the newest released version -> dist/hdtp-whitepaper.pdf; the build is also a gate
npm run vectors:intrude   # the compromise cases against the in-memory node; a REPRODUCES is a finding
npm run vectors           # regenerate the vectors (only after a wire-visible edit)
```

`make check` runs the first five and `make build` the build. `make publish` is the maintainer's:
it puts the built PDF and its meta into the private bucket that hdtp.io serves, with credentials
read from a local file and from nowhere else.

## Gates and where they run

The project gates below run locally. GitHub Actions also runs `make formats` to check
PDF, web HTML and RFCXML from the same committed Markdown; it has no publishing credential.
`make hooks`, once per clone, points git at `githooks/`: `pre-push` runs `make check`
on the checked-out tree, and refuses before the gate starts when something it needs is missing;
`commit-msg` refuses a message that carries a local machine path (the rule below, with
hdtp-identity's pattern, held to it by `scripts/commit-msg.test.mjs` in `spec:check`).

| Gate | Needs |
|---|---|
| `npm run vectors:check`, `npm run docs:check`, `npm run publish:check`, `npm run build` | this checkout |
| `npm run spec:check`, `npm run schema:check` | the `hdtp-identity` checkout beside this one, or `HDTP_IDENTITY_DIR` (public since 2026-10-08) |
| `npm run spec:check` | the `hdtp-web-kit` checkout beside this one, or `HDTP_WEB_KIT_DIR` (private) |

Without hdtp-identity, `schema:check` stops at once and `spec:check` fails its three tests of the
MUST registry and its test of the commit-msg pattern. Without hdtp-web-kit, `spec:check` fails its two tests that hold the copies of the
kit's files (the diagram contract, the fonts list and scanner) to the kit's. They fail rather than
skip, so that `make check` cannot pass with a sibling missing. Outside contributors run those that
need only this checkout and say so in the pull request.

## Sending a change

- One logical change per commit. The message says what changed and why; if it fixes a defect,
  say how the defect was shown. Neither the message nor any tracked file carries a path from the
  machine that wrote it (a path under `/Users` or `/home`): `npm run docs:check` refuses one in
  the text and `githooks/commit-msg` one in a message (`make hooks`), so say "the worktree" or "the
  sibling checkout".
- A change to the text comes with its `CHANGES.md` entry in the same commit, and with regenerated
  vectors when it touched the wire.
- Inbound is outbound. A contribution is accepted only under the terms the repository gives out:
  - prose, the specification text included, under CC BY 4.0 (`LICENSE-docs`);
  - code and data under the Apache License 2.0 (`LICENSE`);
  - and, for the specification, the patent commitment of `PATENTS.md`: you make the Open Web
    Foundation Final Specification Agreement (OWFa 1.0, Patent Only) for the specification that
    includes your contribution, as an individual or, when you contribute for an employer or other
    organisation, for it as a Bound Entity, on the terms and with the scope the declaration there
    states.

  The README's "Licensing" section says which file falls under which licence.
- Every commit carries a sign-off: a `Signed-off-by: Your Name <you@example.com>` line, which
  `git commit -s` adds. It certifies the Developer Certificate of Origin 1.1
  (<https://developercertificate.org/>): that you wrote the contribution or otherwise have the
  right to submit it under the terms above. A pull request with a commit that has no sign-off is
  not merged.
- Conduct is `CODE_OF_CONDUCT.md`, the Contributor Covenant 2.1.
