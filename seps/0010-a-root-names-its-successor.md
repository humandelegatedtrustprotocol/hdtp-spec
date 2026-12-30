# SEP-0010: A root names its successor

| | |
|---|---|
| Status | Withdrawn (by the owner, 2026-12-27): overtaken by the hybrid root; see Overtaken |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-05 |
| Target | 2.0.0, with both ends built; otherwise deferred whole |

## Summary

Every 2.0 leaf carries one more extension, the *succession* value: the fingerprint (§2) of the one root
that may replace its issuer, or `none`. The successor's key is SLH-DSA-SHA2-128s (FIPS 205), a
hash-based signature that keeps no state. Its secret is 48 bytes, drawn once at random by the wallet and
kept only in the recovery file, so that no passkey and no later ceremony carries it. A contact keeps a
succession value as part of the pin and never replaces it: the value of the card it pinned from (whose
text form SEP-0009 defines), or, for a pin made from no card, that of the first leaf it accepts under
the root. When the
person *activates* the successor, the wallet makes the successor's root certificate and a leaf under it
that names the root it replaces; a contact that holds the matching value moves its pin to the new root
without being asked, and from then on refuses the old root as this identity. A later leaf that names
another value is accepted, as §14.3 requires, and the root is shown to the owner as contested. The
SEP covers both ends: the value in the leaf and its pin, and the activation chain with its verifier in
both ports, its issuance in the wallet, and vectors from the secret to an accepted activation. It does
not fit today's caps: an SLH-DSA root certificate is 8,121 bytes and an activation chain 17.7 to 18.2
KB, so the certificate bound of 4 KiB and the signing request's `root_cert` bound of 4,096 characters
must rise. If that is not accepted, this SEP is deferred whole, and no pin ships without its reader.

## Motivation

**The root is the one key that cannot be replaced.** "A compromised root is the same, because whoever
holds it can issue leaves, and no rotation ceremony could tell the two holders apart. There is
deliberately no recovery and no rotation; the person's own backups of the wallet are the only copy, and
the wallet says so once, when the root is made." (`docs/specification/draft-1/identity.md:30`). §11 gives
the reason: "the root is never rotated, because a compromised root's holder could rotate it too, and
rotation would not tell the person from the thief" (`security.md:14`). Every root today is Ed25519 or
P-256 (`identity.md:15`; `certificates.md:7`). Whoever later computes a root's private key from its
public key, by a classical attack on the curve or by a quantum computer, holds the identity: the root
certificate travels in every chain (`identity.md:18`), so its public key is in the hands of everyone
the person ever called. That attacker can issue a leaf with a later `notBefore`, and "A newer leaf from
the root takes priority the instant it is seen" (`certificates.md:63`). The person's only answer today
is a new identity, re-shared over human channels (`certificates.md:81`).

**After the break, nothing can tell the person from the attacker.** Both hold the same key. A new root
announced at that point is signed by a key the attacker also holds, or by a key nobody has seen. The
only way out that holds is one the contacts hold *before* the break: a commitment, made under the old
root while it is still trusted, to a key that the break does not reach. This is the pattern known as
pre-rotation, where each event commits to digests of the next keys and those keys stay unexposed until
they are used.

**Why now.** §13.5 stages post-quantum signatures for "later", on the premise that "a forger would need
the computer today" (`sealed-envelopes.md:82`). For a leaf that premise holds: a forged leaf is repaired
by a renewal. For the root it does not, because a commitment made after the break is worthless. Public
statements in early December 2026 reported discoveries affecting "some cryptography currently in use"
without naming an algorithm (reported, not read at the source for this SEP). This SEP does not depend on
what they mean. Whatever breaks the root's algorithm, and whenever, a contact can follow the person only
if it held the successor's value before.

**What it buys, said plainly: recoverability, not immunity.** Until activation, whoever forges the
root's signature can still move a contact, as today. After activation, a contact that held the true
value first follows only the person. The successor tells the person from someone who computed the root's
private key from its public key, because the successor's secret was never exposed through the root. It
does not tell the person from a thief who holds the wallet's file and its recovery key, who holds both.
For that case a compromised root stays a new identity.

## Specification changes

Sections touched: §2 and a new section 2.3, "A successor root" (`identity.md`); §5.3
(`adding-contacts.md`); §9 and §9.1 (`hosting.md`); §9.2 (`hosting.md`); §11 (`security.md`); §12
(`errors-limits-conformance.md`); §13.5 (`sealed-envelopes.md`); §14.1 to §14.5 (`certificates.md`); the
introduction (`index.md`); Appendix B.

### The successor key (§14.1)

A root's key is Ed25519, ECDSA P-256, or **SLH-DSA-SHA2-128s** (FIPS 205), used in its pure form with an
empty context string and never in its pre-hash form. Leaf keys stay Ed25519 or ECDSA P-256: this SEP
changes no leaf signature. A leaf issued by an SLH-DSA root carries an SLH-DSA signature, because "A
certificate's `signatureAlgorithm` **MUST** be its issuer key's own algorithm" (`certificates.md:9`).
SLH-DSA has no twin of the kind §14.1's low-S rule removes from ECDSA. The algorithm identifier is the
one NIST assigns to SLH-DSA-SHA2-128s, with no parameters, as §14.1 already requires of every identifier.
The registry entry was not read for this SEP. The size measurement used `2.16.840.1.101.3.4.3.20` for a 32-byte
key and a 7,856-byte signature; the text will name the identifier after reading it at its source.

Sizes, from FIPS 205's Table 2 (read at the source): SLH-DSA-SHA2-128s has a public key of 32 bytes and
a signature of 7,856 bytes, security category 1. The 128f set has a 17,088-byte signature; the 192s set
a 48-byte key and a 16,224-byte signature (category 3); the 256s set a 64-byte key and a 29,792-byte
signature (category 5).

A verifier admits an SLH-DSA root wherever it admits a root. It cannot do otherwise: after an
activation, a person hands out cards whose root is the successor, and new contacts pin it directly.

### The succession value (§14.1)

The leaf column of §14.1's table gains one row; the root column has none:

| | Root | Leaf |
|---|---|---|
| succession (OID to be assigned) | — | non-critical; exactly once; the value below |
| replaces (OID to be assigned) | — | non-critical; in every leaf whose issuer is a successor root, and only there: the fingerprint of the root it replaced, as 32 bytes |

The succession value is a DER `CHOICE`:

```
Succession ::= CHOICE {
  none       NULL,
  successor  [0] IMPLICIT OCTET STRING (SIZE (32))   -- SHA-256 of the successor's SubjectPublicKeyInfo
}
```

The 32 bytes are the bytes a fingerprint encodes (`identity.md:6`), so the value names a root by its key
and not by a certificate: the successor's certificate does not exist until activation. The `CHOICE` is
the place later proposals may extend; until one does, any other alternative is outside the profile.
With a placeholder object identifier whose encoding takes 22 bytes, the extension is 28 bytes for
`none` and 60 for a successor (measured). The `replaces` extension adds 61 bytes to every leaf under a
successor, as built for the size table below (computed with it, its encoding hypothetical).

### A successor root (new section 2.3)

Proposed text:

> Every leaf names the root that may replace its issuer, or says that none may (§14.1). The value is
> the fingerprint of an SLH-DSA-SHA2-128s key, or `none`. A wallet **MUST** write into every leaf it
> issues the value its record holds for the issuing root, and **MUST** refuse to issue a leaf that names
> any other. A wallet changes the value it holds only on the person's deliberate act, and tells them
> that every contact that already holds the old value will show the root as contested. A root held in a
> hardware key names `none`: a successor kept in software would be a software key that can take the
> identity over.
>
> The successor's secret is the three values that key generation draws in FIPS 205 (Section 10.1,
> Algorithm 21): `SK.seed`, `SK.prf` and `PK.seed`, 16 bytes each, 48 bytes in that order. A wallet
> **MUST** draw them from a random bit generator once, when it first commits to a successor for a root;
> **MUST** keep them only in the file (§9) and nowhere a credential's secret or the record can reach;
> and **MUST** keep them as those 48 bytes, never as an encoded private key. Before it first writes the
> value into a leaf, and again before it activates, a wallet **MUST** compute the successor's public key
> from the 48 bytes and **MUST** refuse unless its fingerprint is the value the record holds.
>
> **Activation.** The person replaces the root by activating its successor. The wallet builds the
> successor's root certificate, self-signed (§14.1), and issues under it a leaf for the identity's
> endpoint that carries `replaces`, naming the replaced root, with a `notBefore` later than any leaf it
> issued under that root. The new root's leaves name a successor of their own, or `none`. A host serves
> the new chain as it serves a renewal (§2). A successor does not extend an identity: a wallet **MUST
> NOT** activate a successor for a root that has passed its `notAfter`, and the successor's `notAfter`
> is no later than the replaced root's.
>
> Every leaf a wallet issues under a successor root, renewals included, **MUST** carry `replaces`
> naming the root it replaced, so that a contact that missed the activation can still follow from
> whichever of those leaves reaches it first; a later chain is then the activation for that contact.

### What a contact keeps, and when it follows (§14.3)

A new paragraph after "The rule is absolute" (`certificates.md:63`):

> **The successor.** A verifier keeps with each pin one succession value, `none` included, and **MUST
> NOT** replace it: the value of the card the pin was made from (§3), which a card that names its chain
> holds equal to that chain's leaf, or, for a pin made from no card, the value of the first leaf it
> accepted under that root. A later leaf under the same root that
> names another value is taken by the rule above, and the verifier **MUST** show its owner that the root
> is contested; the owner's way out is to pin the identity again from a card received over a human
> channel (§3). A chain whose root is not the pinned root is an *activation* of that pin when all of
> these hold: the pin holds a successor value, not `none`; the chain's root hashes to that value; the
> leaf's `replaces` names the pinned root; the chain validates by §14.2 at the pinned endpoint; the leaf
> is newer than the pinned leaf; and the pinned root has not passed its `notAfter`. A verifier **MUST**
> take an activation: it pins the new root, the endpoint and the leaf, keeps the replaced root as a
> former root of the same contact, and shows its owner the change. A chain under a former root
> **MUST NOT** resolve to the contact afterwards. A chain under the successor at another endpoint is not
> an activation; a person who activates and moves does so in that order, and the move is a new address
> under the new root, handled by §5.3.

The activation is accepted wherever a chain arrives today: as a client certificate, in an envelope's
chain form, in `certificate_renewed`, in a `get_card` answer, or from the chain fetch of SEP-0008,
whose text this SEP amends for it (the table below).

**What the first pin rests on**, said plainly. For a contact that pins from a 2.0 card, it is the
card, which came over a human channel (SEP-0009 defines the card's text form of the value and holds it
equal to the first chain's). For a contact that exists at the cut, it is the old root's classical
signature on the first 2.0 leaf it happens to see. A forger who gets there first is
pinned instead. The contested event and the re-pin from a card are the answer to that; they do not
prevent it.

**Why a conflicting leaf is accepted and not refused.** A refusal stops no forger, who copies the true
value into the leaf. It would lock out the person who changed the value by mistake, and it would make
whoever arrived first permanent, with no way out.

### Where the value travels

The value travels wherever a pin travels, or a contact loses it at the first move:

- **The export** (§9.2). `contacts.csv` gains a column, `successor`: the fingerprint the host holds for
  that contact, `none`, or empty when the host never accepted a 2.0 leaf from it. The header is exact
  (`hosting.md:95-98`), so `hdtp_export` moves from `1` to `2`. At import, an imported value **MUST NOT**
  replace a value the host holds itself, as an imported leaf does not replace a pin today
  (`hosting.md:172`).
- **The book.** The wallet's contact book is an export holding contacts only (`hosting.md:83`), so it
  carries the column too.
- **A removed contact.** The 30 days a receiver keeps a removed root (`adding-contacts.md:92`) keep its
  succession value with it.
- **The card.** A card carries the value: in SEP-0009's pointer card as `X-HDTP-SUCCESSION`, whose
  text form that SEP defines, or in the leaf in the card if SEP-0009 is rejected. The card's value is
  the one a contact pins from it (§14.3 above). A pointer card was 315 bytes with `none` and 374 with
  a successor value (measured; its property names are hypothetical).
- **The wallet's record and file.** The record holds, for each root, the committed fingerprint; the file
  holds the 48 bytes. Both member lists are closed today: the file's `v`, `roots`, `prf`, `passkey`
  (hdtp-identity 2d9f09a, `crates/hdtp-identity/src/vault.rs:35`), the record's (`:36`) and a root
  entry's (`:70`); and "a `v` that is not this is refused at both ends, sealing and opening, and nothing
  converts" (`vault.rs:16-19`). So the vault's plaintext generation moves, and every person who already
  holds a file must store a new one.

### What it costs, and whether it fits

**Before activation**, almost nothing. A leaf grows by 28 bytes (`none`) or 60 (a successor); an X-Wing
leaf of SEP-0007 is then 1,725 or 1,757 bytes (measured). No call does any new work. The wallet computes
the successor's public key once when it commits: key generation took 19.6 ms in Rust and 35.6 ms in Go
(measured, native).

**At and after activation**, the successor's certificates exceed the caps:

| Object (measured or computed, as marked) | Size | Cap today | Where the cap is |
|---|---|---|---|
| SLH-DSA-SHA2-128s root certificate | 8,121 bytes DER, 10,828 base64url characters (computed: DER built with a placeholder signature of FIPS 205's length) | 4,096 bytes a certificate; 4,096 characters for `root_cert` | `errors-limits-conformance.md:38`; hdtp-identity `x509.rs:17`, enforced at `:419`; `go/x509.go:29`, at `:603`; `root_cert` at `signing.rs:25`, `go/signing.go:24`, `contract/contract.json:528`, `hosting.md:55` |
| A leaf under the successor (an Ed25519 leaf key with a SEP-0007 sealing key, succession `none`, signed by the successor) | 9,592 bytes (X-Wing) or 10,041 (MLKEM1024-P384), `replaces` included, since every leaf under a successor carries it (computed, as above); 32 more with a successor value instead of `none` | 4,096 bytes | as above |
| Activation chain | 17,713 to 18,162 bytes DER, 23,618 to 24,216 base64url characters, and the same for every later chain under the successor, which also carries `replaces` (computed) | 2 × 4,096 bytes | as above |
| The 2.0 CSR | 1,493 bytes, 1,991 characters (X-Wing); 1,942 and 2,590 (MLKEM1024-P384) (measured) | 4,096 characters | `signing.rs:22`, `contract/contract.json:525`, `hosting.md:52`; unchanged by this SEP |
| A signing request under a successor | `csr` plus `root_cert`: 12,819 to 13,418 characters (computed) | the wallet's host bounds the whole body: "(16 KiB, by bytes)" | the comment at `signing.rs:19-20` |
| The wallet's answer, a URL fragment `chain=<leaf>.<root>` | 23,536 to 24,216 characters (computed) | none written | `hosting.md:66`; not measured in any browser |

This SEP raises the certificate bound to 16 KiB (16,384 bytes) and `root_cert` to 16,384 characters.
The largest certificate computed is 10,041 bytes (10,073 with a successor value of its own), so the new
bound leaves room for a few thousand bytes of fields not yet counted. With both certificate fields at their computed sizes, a signing request
leaves about 3,000 bytes of a 16 KiB body for the other seven fields, of which `redirect` alone may
take 2,048 before percent-encoding; whether a request at the table's limits fits has not been computed.
The wallet's host's body bound is therefore raised with it, to a value set when the text is written. The
chain fetch of SEP-0008 caps its answer at four times the certificate bound, so its cap rises to 64 KiB
with this SEP. The export meets the same sizes: a `contacts.csv` row for a contact under a successor
carries its leaf and root certificate, about 24,000 base64url characters, and an importer refuses a
`contacts.csv` over 4 MiB (`hosting.md:160`), which holds about 170 such rows (computed); this SEP does
not yet say how that bound moves.

**Time.** Measured on 2026-12-05 (Evidence):

| Operation, SLH-DSA-SHA2-128s | Rust native | Go native | WebAssembly in V8 |
|---|---|---|---|
| key generation | 19.604 ms | 35.618 ms | not run alone |
| signing, deterministic | 154.083 ms | 265.367 ms | key generation and signing together 761.464 ms, an upper bound (the machine was loaded) |
| signing, hedged or randomized | 150.327 ms | 268.455 ms | — |
| verification | 0.146 ms | 0.263 ms | 0.606 ms, an upper bound |

Signing happens only in the wallet: once at activation for the root and its first leaf, and once per
leaf after that, about once a year per host. Validating a chain under a successor checks two SLH-DSA
signatures, the root's own and the leaf's: about 0.29 ms in Rust, 0.53 ms in Go and up to 1.21 ms in
V8 (computed, twice the verification time). A verifier that has validated a root certificate's bytes
once can compare the bytes afterwards and check one signature per chain; this SEP does not require it.

**Held to the speed rule** that SEP-0007 states in full for this generation (rule 1, no round trip
added to a message between contacts that know each other; rule 2, at most 4 KB more for a message and
its answer; rule 3, at most 0.5 ms more processor time per call at each end on a node and 2 ms on a
hosted runtime; rule 4, at most one fetch for a new contact; rule 5, seconds in the browser at the
certificate ceremony).

| Rule | Before activation | After activation, on a node as it calls today |
|---|---|---|
| 1. Round trips | none added | the node opens a new connection for every call: each call builds a new HTTP client and transport (hdtp-gateway 3324f09, `internal/outbound/client.go:309`, `:216-228`), and its chain is its TLS certificate (`internal/node/outbound.go:116-120`). A server flight carrying an 18 KB chain is 14 segments of 1,460 bytes against an initial window of 10 (computed), so one round trip is likely added to every call. Not met |
| 2. Bytes | +28 or +60 bytes in a leaf, carried where a leaf is carried; in an envelope that carries its chain, base64url twice, about 50 or 107 characters more per envelope (computed). Met by itself; SEP-0007's chain-form envelopes already fail rule 2 (a call and its answer about 7.3 KB larger, computed there) | a mutual TLS 1.3 handshake grew from 4,437 bytes with a 614-byte chain to 39,303 bytes with an 18 KB chain on loopback (measured): about 34.9 KB more per call (computed); and an envelope that carries its chain carries the whole 17.7 to 18.2 KB chain, base64url twice, about 31 to 32 KB per envelope (computed). Not met |
| 3. Processor time | none | the listener validates the caller's chain on every request (`internal/public/listener.go:213-214`), and the client validates the server's on every connection (`client.go:182`): about 0.53 ms in Go per end (computed), in place of two Ed25519 verifications of about 0.04 ms each (measured, Go 1.26.6): about 0.45 ms more, so met on a node by a narrow margin, and by a wide one if the root's bytes are compared after the first validation. A hosted platform in WebAssembly: up to 1.21 ms (computed from an upper bound). Within 2 ms; no serverless runtime was measured |
| 4. A new contact | unchanged | a chain fetch (SEP-0008) answers about 24 KB of base64url (computed); still one fetch. Met |
| 5. The ceremony | unchanged | key generation and one signature took up to 0.76 s in V8 (measured, an upper bound); activation signs twice, so about 1.5 s (estimated). Met |

So after activation, rules 1 and 2 hold only if a node stops sending its chain with every call: by
keeping connections, or by presenting the leaf alone to a contact that already holds the root. Rule 3
holds on a node only if it stops validating the root's signature on every call, for instance by
comparing the root's bytes after the first validation. With a
kept connection, a call measured 1.03 round trips against 4.16 for the node's current shape (measured,
Evidence). That work belongs to the node and to any other implementation, not to the wire, and it is
not part of this SEP. Until it is done, an activated identity pays about 35 KB per call on a node's
links. Activation is meant to be rare: the person activates when the root is suspected or its algorithm
is no longer trusted.

**Dependencies**, each a new one:

- **Go.** Go 1.26 has no SLH-DSA, public or internal: its source holds ML-KEM and ML-DSA under
  `crypto/internal/fips140` and nothing for FIPS 205 (measured by search of the 1.26.6 and 1.26.11
  sources). The measured candidate is `github.com/cloudflare/circl` v1.6.5, package `sign/slhdsa`,
  which requires Go 1.25 and `golang.org/x/crypto` and `golang.org/x/sys`. Its own NIST-vector test
  skips every "s" parameter set unless run with a long flag, and that run did not finish; Go's coverage
  of the 128s set therefore rests on byte-identity with Rust (Evidence). Its `DeriveKey` takes a 64-byte
  seed expanded another way and gives a different key from the same bytes; only key generation fed the
  48 bytes in order gives the key of FIPS 205's three values.
- **Rust.** The `slh-dsa` crate 0.2.0. It has no pre-hash interface. Its entry point that takes the
  three values is hidden from its documentation and described as not intended for general use; its
  public key generation fed the same 48 bytes as a fixed random source gives the same key (measured).
  Its audit status was not read.
- **WebAssembly.** SLH-DSA alone (the 128s and 192s sets, with a C interface) built to 105,216 bytes, 31,685 after gzip (measured). The pinned
  identity core 0.8.4 is 890,277 bytes (hdtp-identity `js/manifest.json:41-43`): about 12% more, if
  nothing is shared (computed).
- **The seed's JavaScript.** The seed's floor is Node 22 (`package.json`, `engines`); Node 22.23.5 has no SLH-DSA in `node:crypto` or in
  WebCrypto (measured). Node's documentation is reported to add it in 24.8 (not read for this SEP).
  Either the floor rises or the seed carries an implementation of its own.

**The private key at rest.** The Rust crate accepted a 64-byte encoded private key without recomputing
its public part: a key with `PK.root` flipped was accepted, and its signatures then failed to verify
(measured). The same was not measured for the Go library. That is why the wallet keeps the 48 bytes and recomputes the public key from them,
and why it checks the fingerprint before it activates.

### The sentences this changes

| file:line | As it reads | As it will read | The MUST it holds |
|---|---|---|---|
| `identity.md:15` | "\| root \| the person, in a wallet \| Ed25519; P-256 permitted \| the identity, by fingerprint \| as long as the identity: until the end date the person sets, or for good; never rotated \|" | "… \| Ed25519; P-256 permitted; SLH-DSA-SHA2-128s for a successor root (section 2.3) \| … \| as long as the identity: until the end date the person sets, or for good; replaced only by the successor its leaves named, and never extended by it \|" | §14.1: the root's algorithms |
| `identity.md:30` | "There is deliberately no recovery and no rotation; the person's own backups of the wallet are the only copy, and the wallet says so once, when the root is made." | "There is deliberately no recovery, and no rotation but one: a root whose leaves named a successor is replaced by it at every contact that held the value first (section 2.3). The successor does not help against a thief who holds the wallet's file and its recovery key, who holds both. The person's own backups of the wallet are the only copy, and the wallet says so once, when the root is made." | section 2.3: activation |
| `identity.md` (new section 2.3) | — | the text under "A successor root" above | section 2.3: the wallet writes the held value and no other; draws, keeps and checks the 48 bytes; does not activate past `notAfter` |
| `certificates.md:7` | "Keys are Ed25519 (RFC 8410) or ECDSA P-256, …; signatures are Ed25519 or ECDSA with SHA-256, in the encodings §13.1 pins." | "Leaf keys are Ed25519 (RFC 8410) or ECDSA P-256; a root's key is one of those or SLH-DSA-SHA2-128s (FIPS 205), pure, with an empty context, … ; signatures are Ed25519, ECDSA with SHA-256 in the encodings §13.1 pins, or SLH-DSA-SHA2-128s." | §14.1: the exact profile |
| `certificates.md:15-26` | the profile table | the table with the two rows above | §14.1: the exact profile; §14.2 rule 1 |
| `certificates.md:20` | "… — a root is never rotated, with an end date or without one" | "… — a root is never rotated; it is replaced only by the successor its leaves named (section 2.3), whose `notAfter` is no later than its own" | section 2.3 |
| `certificates.md:47` | "When the verifier already holds a fingerprint for the identity in question — from a pin, or from the issuer key identifier of a card's certificate — the two **MUST** be equal." | the same, followed by: "The one exception is an activation (§14.3), where the root hashes to the successor value the pin holds." SEP-0009 changes the clause before it ("or from a card's `X-HDTP-ROOT`"); if both are accepted: "When the verifier already holds a fingerprint for the identity in question — from a pin, or from a card's `X-HDTP-ROOT` — the two **MUST** be equal. The one exception is an activation (§14.3), where the root hashes to the successor value the pin holds." | §14.2 rule 2, narrowed by one case |
| `certificates.md:61` | "For each pinned identity a verifier keeps the endpoint and the latest leaf it accepted." | "For each pinned identity a verifier keeps the endpoint, the latest leaf it accepted, and the succession value it pinned: the card's, or the first leaf's under that root (paragraph below)." | §14.3: the value is kept and never replaced |
| `certificates.md:63` (after) | — | the paragraph "The successor" above | §14.3: keep the pinned value (the card's, or else the first leaf's); show a contested root; take an activation; refuse a former root |
| `certificates.md:73` | "… an older chain, a chain to another root, or a chain naming another address is discarded and the call fails as it would have." | "… an older chain, a chain to another root that is not an activation of the caller's pin (§14.3), or a chain naming another address is discarded and the call fails as it would have." | §14.4: follow at most once |
| SEP-0008's new §14.4 paragraphs, if SEP-0008 is accepted | "An endpoint **MUST** answer such a request, when the fingerprint is the root of an identity it serves at that endpoint, with status `200`, …" and "An older chain, a chain to another root, a chain naming another address, and any other answer are a failed fetch, …" | the first followed by: "A fingerprint of a root the identity replaced by an activation (section 2.3) is answered as its current root is, with the chain under the successor."; the second: "An older chain, a chain to another root that is not an activation of the host's pin (§14.3), a chain naming another address, and any other answer are a failed fetch, …" | §14.4: a fetch follows an activation, as `certificate_renewed` does |
| `certificates.md:81` | the row "**The root**", whose last cell reads "a new identity, re-shared over human channels; the wallet's contact book is the list to call" | the last cell: "for a thief of the wallet's file and recovery key, a new identity, re-shared over human channels. For an attacker who computed the root's key from its public key: contacts that held the true successor value follow the person once the successor is activated; until then, and at every other contact, a new identity" | — |
| `certificates.md:94` (after) | — | the new rows of "Security" below | — |
| `security.md:14` | "\| Renewal \| A new leaf from the wallet, learned on the next exchange; the root is never rotated, because a compromised root's holder could rotate it too, and rotation would not tell the person from the thief \| A lost or compromised root is a new identity (§2) \|" | "\| Renewal \| A new leaf from the wallet, learned on the next exchange; the root is never rotated, because a compromised root's holder could rotate it too; it is replaced only by a successor its leaves named in advance, whose secret the root never exposed (§2) \| A lost root is a new identity. A compromised root is one too, except at contacts that held the successor's value before the compromise, once the successor is activated (§14.3) \|" | — |
| `index.md:20` | "- No recovery and no rotation of a lost or compromised root: the person's backups are the only copy." | "- No recovery of a lost root, and no rotation of a compromised one but to the successor its leaves named in advance (§2): the person's backups are the only copy." | — |
| `hosting.md:36` | "It verifies the CSR's own signature, so the key it certifies is one the host proved it holds, and refuses a CSR whose key is a root." | the same, followed by: "It writes into the leaf the succession value its record holds for the issuing root (section 2.3)." SEP-0007 replaces the sentence quoted; if both are accepted, this sentence follows SEP-0007's text | section 2.3 |
| `hosting.md:38` | "A root generated in a hardware key has no copy anywhere, which is the one defence against a root fought over by two holders (§14.3); a derived root has exactly one, the file below, which only the person holds." | the same, followed by: "A root in a hardware key names no successor." | section 2.3: a hardware root names `none` |
| `hosting.md:40` | "… and a ledger of the leaves it has issued — each entry the endpoint and the dates, never the leaf itself, which is the host's to serve and grants nothing." | "… a ledger of the leaves it has issued — …, which is the host's to serve and grants nothing — and, for each root, the successor value it committed to." | section 2.3: the record holds the value |
| `hosting.md:42` | "The **file** is the backup of the root and nothing else — the root's private key, its certificate and, for a derived root, the PRF secret of §2.1 — …" and "… and writes it once, when the root is made, and again only when the root is re-bound or a hardware key takes it." | "The **file** is the backup of the root and of its successor, and nothing else — the root's private key, its certificate, for a derived root the PRF secret of §2.1, and the successor's 48 bytes (section 2.3) — …" and "… and writes it once, when the root is made, and again only when a successor is committed, when the root is re-bound or when a hardware key takes it." | section 2.3: the 48 bytes only in the file |
| `hosting.md:55` | "\| `root_cert` \| optional: base64url DER of the root certificate, at most 4096 bytes, when the host holds it; it hashes to `expect_root` \|" | the same with "at most 16384 bytes" | §9.1: the field's bound |
| `hosting.md:93` | "`hdtp_export` is `1`, the only version there is." | "`hdtp_export` is `2`, the only version there is." | §9.2: the format version |
| `hosting.md:98` | "root,endpoint,name,display_name,status,was_active,permissions,their_permissions,leaf,root_cert,added" | "root,endpoint,name,display_name,status,was_active,permissions,their_permissions,leaf,root_cert,successor,added", and a row for `successor` in the column table | §9.2: the exact header |
| `hosting.md:172` | "An imported leaf **MUST NOT** replace a pin the host validated itself, and a row's `leaf` is pinned only when `[leaf, root_cert]` validates at the row's `endpoint` (§14.2)." | the same, followed by: "An imported `successor` **MUST NOT** replace a succession value the host holds itself." | §9.2 Import, step 2 |
| `adding-contacts.md:92` | "A receiver therefore **MUST** keep, for 30 days after a `remove_contact`, the removed root and the leaf that removed it; …" | "A receiver therefore **MUST** keep, for 30 days after a `remove_contact`, the removed root, the leaf that removed it and the succession value it held; …" | §5.3: after a removal |
| `errors-limits-conformance.md:38` | "A certificate is at most 4 KiB, and a chain is exactly two certificates (§14.2)." | "A certificate is at most 16 KiB, and a chain is exactly two certificates (§14.2)." | §12: the bound |
| `errors-limits-conformance.md:67` | "- keeps one pin per root — endpoint and latest leaf — treats an older leaf as no proof (§14.3), and learns a newer leaf at the pinned endpoint from any exchange;" | "- keeps one pin per root — endpoint, latest leaf and the pinned succession value — treats an older leaf as no proof (§14.3), learns a newer leaf at the pinned endpoint from any exchange, and takes an activation of the pin (§14.3);" | §12: conformance |
| `sealed-envelopes.md:82` | "Signatures go later, FN-DSA-512 preferred once standardised." | "Leaf signatures go later. A root's successor is SLH-DSA-SHA2-128s now (§14.1, §14.3), because a successor committed after a break is worth nothing." SEP-0007, SEP-0009 and SEP-0011 change other sentences of this line; each applies | — |
| `contact-cards.md:23` | "A leaf is 400–500 bytes of DER, so a card stays under a kilobyte: …" | SEP-0007's and SEP-0009's to replace; a leaf grows by 60 bytes more with a successor value | — |
| Appendix B | no successor | the vectors under Evidence | — |

### The MUSTs this adds, changes or removes

Added:

1. section 2.3: a wallet writes into every leaf the succession value its record holds, and refuses to
   issue a leaf naming another.
2. section 2.3: a wallet draws the 48 bytes from a random bit generator once, keeps them only in the
   file, and keeps them as those 48 bytes.
3. section 2.3: a wallet checks the recomputed fingerprint against the record before it first writes the
   value and before it activates.
4. section 2.3: a wallet does not activate a successor for a root past its `notAfter`.
5. §14.3: a verifier keeps one succession value per pin, the card's or else the first leaf's under
   that root, and never replaces it.
6. §14.3: a verifier shows its owner a contested root when a later leaf names another value.
7. §14.3: a verifier takes an activation that meets the six conditions.
8. §14.3: a chain under a former root does not resolve to the contact.
9. §9.2: an imported `successor` does not replace a value the host holds.

Changed: §14.2 rule 2 (one exception), §14.4 (an activation is followed, and, with SEP-0008, a fetch
naming a replaced root answers and is taken the same way), §5.3 (the value is kept with a
removed root), §12 (the bound, and conformance). The profile MUST of §14.1 is unchanged in form and
gains the two extensions and the algorithm. Nothing is removed.

### Open questions

1. **In 2.0, or deferred whole.** This SEP ships its pin only with its reader: the activation chain, its
   verification in both ports, its issuance in the wallet and its vectors. If the caps above are not to
   rise, or the Go dependency is not to be taken, the SEP is deferred whole to the generation that brings
   post-quantum leaf signatures, and 2.0 leaves carry no succession value.
2. **Where the successor's secret lives.** Recommended: drawn at random and kept only in the file, as
   written above. It costs a new vault generation and a new file for every person who holds one today,
   and it changes "the file is the backup of the root and nothing else". The other choices are under
   Alternatives: derived from the root's own Ed25519 seed, or, by a later proposal, derived from a
   keepsake the person holds.
3. **The parameter set.** SLH-DSA-SHA2-128s, on size: its 7,856-byte signature is about half the
   192s set's 16,224 and about a quarter of the 256s set's 29,792 (computed from Table 2). It is category
   1, the lowest. The value is fixed in every leaf until activation, so a later change of set means a
   change of value, which every contact shows as contested.
4. **A root that is post-quantum from its first day.** On the wire this SEP already admits it: a verifier
   that accepts a successor root accepts an SLH-DSA root anywhere. What would change is the wallet. A
   derived root is Ed25519 by rule ("a derived root is Ed25519 so that one credential yields one identity
   and not two", `identity.md:51`), and FIPS 205 says the three values "shall be generated using an
   approved random bit generator" (Section 10.1), which a derivation from a passkey's output is not. Such
   an identity would pay the costs of "after activation" from its first day: an 18 KB chain on every
   call a node makes today, and up to about 0.76 s per leaf in the wallet. Whether a new identity may be
   born with such a root, and from what secret, is left open; this SEP specifies only the successor.
5. **Pinning `none`.** As written, `none` is a value like any other: an identity whose first 2.0 leaf
   says `none` and later commits shows as contested at every contact that saw `none`. The other choice,
   taking the first successor value seen after `none`, lets a forger of the root's signature commit an
   identity that never committed. This SEP keeps `none` pinned, so the wallet should commit at the first
   2.0 leaf.
6. **The new bounds.** 16 KiB per certificate is proposed. The wallet's host's body bound and the
   handling of a 24,000-character fragment in the wallet's answer are not measured, and the export's
   4 MiB bound on `contacts.csv` holds about 170 rows of contacts under a successor (computed).

## Wire

An implementation of this SEP does not interoperate with a 1.0 implementation. Every 2.0 leaf carries
the succession extension, and a 1.0 verifier refuses any leaf with an unlisted extension: the profile is
exact (`certificates.md:30-32`), and the unmodified Go port refused leaves carrying it with "leaf
extensions are not exactly the profile" (measured). The generation moves with SEP-0007
(`X-HDTP-VERSION:2`, envelope `v: 2`); if SEP-0007 is rejected, this SEP moves the card's
`X-HDTP-VERSION` alone. `hdtp_export` moves from `1` to `2`, because `contacts.csv` gains a column under
an exact header.

Within 2.0 nothing is negotiated. A contact that pinned an identity before its first 2.0 leaf learns the
value from that leaf. A contact that never held the value, or held another, does not follow an
activation: to it the new root is a stranger, which reaches it by `request_contact` or a new card, as a
new identity reaches anyone today. The break is worth it because the alternative, adding the value later
in the same generation, would let a 2.0 verifier that does not know the value accept leaves that carry
it, and would leave contacts holding nothing at the moment it matters.

## Security

**§14.5's cases.**

| The attacker holds | Today | With this SEP |
|---|---|---|
| **The root**, from a stolen and opened wallet record or backup file | a new identity | unchanged. Under the recommended home, the file holds the successor's 48 bytes too: a thief of the file and its recovery key holds both and is the person. A thief of the record alone does not hold the successor |
| **The root's private key, computed from its public key**, by a classical or a quantum attack on its curve (new row) | indistinguishable from the root's theft: a new identity | until activation, the attacker can move contacts as today, and can issue leaves naming its own successor, which every contact that holds the true value shows as contested. After activation, a contact that held the true value follows the person and refuses the old root as this identity. What remains: contacts that pinned before the identity's first 2.0 leaf, contacts that first saw a forged value, and the window before activation |
| **A forged succession value**, in a leaf signed by a forger of the root (new row) | — | accepted as a leaf, as §14.3 requires; the pin's value does not move, and the owner is shown a contested root. A contact that pinned from no card and saw the forged value first is pinned to it, and its way out is a card from a human channel; a contact that pinned from a card holds the card's value |
| **The successor's secret** (new row) | — | whoever holds it can activate, but only at contacts that already hold its value, which only the person's own leaves give them. Under the recommended home it is in the file alone, which is sealed under the recovery key |
| **A leaf key**, from a host | renewal outranks it | unchanged. A leaf key cannot issue, and an activation needs the successor's signature |
| **A certificate** that reads one way to one parser and another to the next | the exact profile | the exact profile, with each extension's one form and the `CHOICE`'s two alternatives |

**§11's trade-offs.** "Renewal" changes as the table under Specification changes says. "Custodial
hosting" is unchanged: a host holds no root and no successor. **§13.5's.** The post-quantum sentence
changes for the root; leaf signatures stay classical, and a forger of a leaf's signature still acts as
a host until a renewal.

**What the commitment does not reveal.** The value is a SHA-256 digest of a public key that nobody has
seen. The key is hash-based, so its security rests on SHA-2 alone. The reports of late 2026 about
curves and about lattices, as reported, concern neither. LMS and XMSS were set aside because they keep a signing counter, and a
wallet keeps no signing state.

**Intrusion scenarios.** Each is forged before it is signed: a certificate is built with the fault and
then signed by the key named, a wallet request is built with the fault and then submitted. In
`vectors/intrude.mjs`, with the attacker's identity and keys new every run; scenarios 1 to 6 go in a new
category, `succession`, and the others in the category each names (`import` is new):

1. a leaf with the succession extension marked critical, signed by the root: rule 1;
2. a leaf with the succession extension twice: rule 1;
3. a leaf whose successor value is 31 bytes: rule 1;
4. a leaf whose succession value is a third `CHOICE` alternative, `[1]`: rule 1;
5. a leaf with a byte after the value inside its OCTET STRING: rule 1;
6. a root carrying the succession extension: rule 1;
7. (`chain`) a newer leaf at the pinned endpoint, signed by the pinned root (the scenario holds the
   root's key, as a forger of it would), naming the attacker's successor: accepted as a leaf; the pin's
   value does not move; the contested event is raised;
8. (`chain`) an activation chain under the attacker's own SLH-DSA root, whose leaf names the pinned root
   in `replaces`: refused; the pin does not move;
9. (`chain`) an activation chain under the true successor key whose leaf names another root in
   `replaces`: refused;
10. (`chain`) a root certificate carrying the committed key, signed by the attacker's SLH-DSA key, with
    a leaf under it naming the pinned root: refused at rule 2;
11. (`chain`) a true activation offered to a contact whose pin holds `none`: refused;
12. (`chain`) a true activation whose leaf is older than the pinned leaf: refused;
13. (`chain`) a true activation offered after the pinned root's `notAfter`: refused;
14. (`chain`) after an activation has been taken, a newer leaf under the former root, signed by it:
    resolves to no pin; the pin stays on the new root;
15. (`import`) an export row whose `successor` differs from the value the importer holds for that root:
    the held value stays;
16. (`identity`) a signing request whose wallet record holds one value, asked to issue a leaf naming
    another: refused;
17. (`identity`) an activation from 48 bytes whose recomputed fingerprint is not the recorded value (the
    file's bytes altered before it was sealed): refused before any signature;
18. (`identity`) an activation of a root past its `notAfter`: refused before any signature.

Scenarios 1 to 6 are shown red against a profile check with that one check removed; the size measurement's
scratch check refused the cases scenarios 1, 2, 3 and 5 correspond to (measured, Evidence); it was not
given a third alternative to refuse. Scenarios 7 to 15 are shown
red against a verifier without the matching MUST, 16 to 18 against a wallet without its check.

**The controls that must get through.** A newer leaf under the pinned root naming the held value is
accepted with no event; it runs first and changes only the pinned leaf. Then, run last because it
changes the pin: a true activation, the successor's root certificate and a leaf under it naming the
pinned root, offered at the pinned endpoint to a contact that holds the matching value. It is taken; the
new root is pinned, the old one kept as a former root, and the owner is shown the change. A third
control, run on a second contact that missed the activation: a renewed leaf under the successor,
carrying `replaces`, offered as that contact's first sight of the successor, is taken the same way.

## Alternatives

- **Derive the successor from the passkey's output.** A re-bind gives the root a new credential
  (`hosting.md:44`), whose output differs, so the derived successor would change and every contact would
  then show the person's own leaves as contested. Declined.
- **Derive the successor from the root's own seed**, by HKDF-SHA256 with a label of its own and 48 bytes
  of output, split as above. No new state, no new file, and the value survives a re-bind, because the
  root's seed does. What an attack on the curve yields is the private scalar, which RFC 8032 (Section
  5.1.5) computes by hashing the seed, so the seed stays out of reach (by construction; not measured).
  But the successor is then exactly as exposed as the root on the passkey path, whose legs were not read
  at a source for this SEP; it gives nothing for a P-256 root, whose private key is the scalar itself;
  and FIPS 205 asks for the three values from an approved random bit generator (Section 10.1). The measurement
  showed it works and repeats (measured). Open question 2.
- **Derive it from a keepsake**, a secret the person writes down or remembers, under a label of its own
  and stored nowhere. A later proposal on a root regenerated from such a keepsake may offer it as a home
  of the successor's secret; a keepsake of 128 bits matches the 128s set, and a larger set would need a
  larger keepsake. Not specified here.
- **Refuse a leaf that names another value.** A forger copies the true value, and the person's mistake
  becomes permanent. Declined.
- **Ship the value in 2.0 and the activation later.** A pin that nothing in the generation reads or
  verifies is a value nobody can check, and the activation's verifier would then be a new requirement in
  the generation after. Declined: both ends or neither.
- **ML-DSA for the successor.** A lattice signature of about 2.4 KB (ML-DSA-44's 2,420 bytes, as FIPS 204
  gives it; not re-read for this SEP), so an activation chain of about 8 KB rather than 18 KB. It trusts
  newer mathematics, and Go's ML-DSA is internal only, so it too needs a dependency. A hybrid of a
  lattice and a classical signature would need a certificate format for two algorithms that this SEP has
  not read. Declined for the successor, which must outlast a break of either kind; it stays a candidate
  for leaf signatures.
- **FN-DSA-512**, which §13.5 prefers for signatures. Its standard's status and sizes were not read at a
  source; it is reported as still being standardised. A successor committed today cannot wait for it.
- **LMS or XMSS.** Smaller signatures, but a signer keeps a counter, and reusing a state breaks the key;
  a wallet that runs on several devices keeps no signing state.
- **A notice signed by the old root.** The root "signs nothing but certificates" (`index.md:7`), and in
  the case that matters the attacker signs the same notice.
- **Commit to a certificate rather than a key.** The certificate would have to exist years before
  activation, with its dates fixed then. A key commitment fixes only what must not change.
- **A separate file for the successor.** It would keep the root's file "the backup of the root and nothing
  else", and still be a second thing for every person to store. It is a variant of open question 2.

## Overtaken

On 2026-12-24 the owner chose a root that is post-quantum from the start, a hybrid of ML-DSA-65 and
Ed25519 inside the certificate, and a one-time hand-over signed by a trustee for identities that
exist (SEP-0014). This SEP says itself that a root which is already post-quantum needs no successor.
The compiled 2.0 draft (branch `hdtp-2.0`, `docs/2.0-compile-notes.md`, choice 8) keeps only its
succession extension, whose value is `none` or a trustee, with the trustee's tag moved from `[1]` to
`[0]`. Withdrawn by the owner on 2026-12-27 for that reason.

## Evidence

**How it was measured.** All on 2026-12-05, in scratch programs, with nothing written to any repository:

- *SLH-DSA in Rust* (rustc 1.97.0, crate `slh-dsa` 0.2.0, on an x86_64 machine of 4 virtual Xeon cores
  at 2.30 GHz). Its key generation, signing in both modes and verification were run against NIST's
  ACVP-Server JSON for SLH-DSA (release v1.1.0.44): for SHA2-128s and SHA2-192s, key generation 10 of
  10; signature generation 7 of 7 in each of four groups (internal and external pure, each deterministic
  and hedged); signature verification 14 of 14 in the internal and the external pure groups, 2 to be
  accepted and 12 to be refused in each. The pre-hash groups were not run, because the crate has no
  pre-hash interface. The harness was shown to fail with one expected value corrupted in each mode. Times
  are medians of 11 runs, 101 for verification. Two deterministic signatures were equal, two hedged ones
  differed, both verified, and a tampered message was refused.
- *The seed's layout.* The crate takes `SK.seed | SK.prf | PK.seed`, 16 bytes each for 128s, in the
  order of FIPS 205's Algorithm 21. Fed the bytes `00` to `2f`, its hidden three-value entry point and its
  public key generation with a fixed source gave the same key. An HKDF-SHA256 derivation of 48 bytes from
  a 32-byte input gave the same key on every run.
- *SLH-DSA in Go* (Go 1.26.6 with `github.com/cloudflare/circl` v1.6.5). From the same 48 bytes, through
  key generation with a reader, the public keys were equal to Rust's and the deterministic signatures
  identical byte for byte, for 128s and 192s. Go verified Rust's deterministic and hedged signatures and
  refused a flipped bit. circl's own NIST-vector test passed 520 cases and skipped 228 in its default
  run, which leaves out every "s" set; its long run had not finished. A search of Go 1.26.6's and
  1.26.11's sources, API files and documentation for SLH-DSA, FIPS 205 and SPHINCS found nothing.
- *WebAssembly.* The same crate built for `wasm32-unknown-unknown` with rustc 1.92.0, exported through a
  C interface and run in V8 inside Node 22.23.5. Its deterministic signatures were identical to native
  ones, and it verified native signatures of both kinds. Its times were taken while another long test ran
  on the machine, so they are upper bounds.
- *The private key at rest.* In Rust, a 64-byte encoded private key with its `PK.root` part flipped was
  accepted by the crate's conversion, and its signatures failed to verify.
- *Sizes.* A scratch program built 1.0 and 2.0 certificates, CSRs and cards with hdtp-identity's Go port at commit
  2d9f09a (Go 1.26.9), after first rebuilding the 1.0 vectors `root_a` (309 bytes) and `leaf_a` (445) and
  the signed card byte for byte. It added the succession extension in three hypothetical DER forms under
  a placeholder object identifier: `none`, a 32-byte successor, and a third form for a later proposal.
  A scratch profile check accepted the six 2.0 leaves and refused, each as a separate mutant: no
  succession extension, the extension twice, the extension critical, a 31-byte successor, a byte after
  the value, and an unlisted third extension. The unmodified port refused every 2.0 leaf. The SLH-DSA
  root, the activation leaf and the chain were built as DER with a placeholder signature of 7,856 bytes,
  so their sizes are exact and their signatures are not real.
- *TLS.* Mutual TLS 1.3 on loopback with Go 1.26.6's standard library, in the shape the node uses
  (custom verification of the peer's chain, the same chain presented by both sides), with a 614-byte
  Ed25519 chain and with chains padded to about 8 KB and 18 KB. Bytes were counted on the client's
  socket. A chain whose root carried an object identifier Go does not know, a 32-byte key and a random
  7,856-byte signature was carried both ways and the handshake completed; the leaf key was Ed25519. The
  segment count against the initial window is arithmetic, not a measurement.
- *Round trips per call.* A scratch client against a local TLS server through a proxy adding 20 ms each
  way: a new transport and two requests per call, as the node calls today, measured 4.16 round trips; a
  kept transport with one request measured 1.03. The MCP Go SDK v1.8.0, used as the node uses it,
  measured 4.19.
- *The seed's runtime.* Every SLH-DSA name asked of `node:crypto` and WebCrypto in Node 22.23.5 (OpenSSL
  3.5.9 inside) was refused.

**Not measured, and stated as such above.** Any serverless WebAssembly runtime, any browser, any phone;
SLH-DSA key generation alone in WebAssembly; the wallet's answer as a 24,000-character URL fragment; the
size of a signing request at the table's limits; an export holding contacts under a successor; any
real SLH-DSA signature inside a certificate (the sizes use a placeholder); the 256s set (Table 2 only); the effect of the initial
window on a real network.

**Vectors.** Appendix B gains, from one stated 48-byte seed: the successor's public key, its
SubjectPublicKeyInfo and fingerprint; a leaf of each form, `none` and successor, under an Ed25519 root and
a P-256 root; the successor's root certificate and an activation leaf under it, signed deterministically
so that the bytes reproduce; and a re-bind, in which the file is written again and the committed value
does not change. NIST's ACVP vectors for SLH-DSA-SHA2-128s are run by both ports of the identity core in
its gate, the Go port with the long run included. The vectors are generated by Rust and by Go, and
`vectors/check.mjs` holds the block to both. The seed's own generation needs an SLH-DSA implementation
that Node 22.23.5 does not have (the choice under Dependencies).

**Intrusion scenarios.** The eighteen above and the three controls, in the seed and in the identity core's
intrusion suite by name.

**Implementations.** None is built. When this SEP is accepted:

| Holder | Change |
|---|---|
| the specification | section 2.3, §14.1 to §14.4, §9 to §9.2, §5.3, §12, §11, §13.5, the introduction; Appendix B; the scenarios |
| the identity core, both ports | the algorithm (a new dependency in each), the two extensions in the profile, the 16 KiB bound, the activation in chain validation, the 48-byte seed in the vault's next generation, the record's value, the wallet's checks, the `root_cert` bound, the ACVP run |
| the wallet | the commitment at the first 2.0 leaf, the file written again, activation as a deliberate act, the contested and activated events in its book |
| a node | the value in each pin and its travel (export, removed contacts), the contested event, the activation and the re-keying of a contact from the old root to the new, and keeping connections so that an activated chain is not sent with every call |
| SEP-0008 | a fetch naming a replaced root answers the current chain under its successor; its answer cap rises to 64 KiB |
| SEP-0009 | the pointer card carries the succession value |
