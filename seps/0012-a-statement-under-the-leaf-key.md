# SEP-0012: A statement under the leaf key

| | |
|---|---|
| Status | Draft |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-05 |
| Target | 1.1.0, the next 1.x release after 1.0.2 (open question 9) |

## Summary

A host may sign, with its current leaf's key, one new structure: a *statement*. A statement says that
the holder of this leaf, under this root, at this time, vouches for exactly one piece of another
protocol's traffic. It is a compact JWS (RFC 7515) of one fixed shape: a header of exactly three
members, one of them the chain; the claims `jti`, `iat`, `exp`, the name of a *binding* and that
binding's own closed list of claims; an Ed25519 or ECDSA P-256 signature. A binding is a row of a
registry in the specification: which protocol, which claims and how each is computed from that
protocol's bytes, and the checks a verifier makes. The first and only binding of this SEP is an HTTP
request: method, target URI, content digest, Content-Type and Content-Encoding, and the digest of an
access token, in one field, `HDTP-Proof`, for at most 300 seconds. A party that runs the protocol's
small verifier can then recognise the same root on any HTTPS API, an A2A call among them, with no pin,
no fetch and nothing published. A statement is never a proof on the protocol's own MCP surface, and no
pin is read or written because of one. The SEP is optional to implement, as sealing is; it adds a
third conformance class, the *verifier*, which holds no pin. It states plainly what it costs: a
statement shows who is speaking to everyone on the path, and a stolen leaf key signs statements to any
verifier until its `notAfter`.

## Motivation

**An identity cannot be shown outside the protocol's own surface.** A caller proves possession of its
leaf key "in either of two ways — by presenting the chain as its TLS client certificate, or by the
detached signature on a sealed envelope (§13)" (`docs/specification/draft/identity.md:22`, hdtp-spec
566c093). Both carry a call to an HDTP endpoint. Neither reaches a party that is not one: the envelope
is sealed to the recipient's leaf key and carries only `tools/call` or `tools/list`
(`sealed-envelopes.md:39`), and a client certificate is the TLS layer's, which an edge in front of an
ordinary HTTPS API terminates. An agent that acts for a person on another protocol (an HTTPS API, an
A2A agent) has no way to say, in a form the far side can check, that it speaks for that person's root.

**The rule that would have to change.** §13.5: "That key signs exactly four structures — a TLS
handshake, a certificate signing request, a card, an envelope — each distinguishable by its first
bytes, and an implementation **MUST NOT** sign anything else with it" (`sealed-envelopes.md:82`;
requirement `13.5#1`). Any proof under the leaf key changes that sentence. Its first-bytes clause does
not survive a JWS: every compact JWS whose header is a JSON object begins `eyJ`, whatever it says. It
is also already untrue under TLS 1.2, where a server's handshake signature begins with 32 bytes the
connecting client chooses (RFC 5246, Section 7.4.3); SEP-0011 restores it for the handshake by
requiring TLS 1.3, and this SEP replaces the clause by naming each structure by its whole grammar.

**What exists to build on.** Chain validation and the pin decision are already independent of the
transport (hdtp-identity 2d9f09a, `validate_chain` and `decide_chain`). Every existing proof signs over
the chain it speaks for: an envelope's chain is inside the ciphertext its signature covers, a card's
certificate is inside the signed text, and TLS 1.3 signs the transcript. That is what stops a second
root from certifying someone else's leaf key and re-wrapping their signature; the core's `build_leaf`
takes a public key, so such a certificate needs no private key. A statement keeps that property by
carrying the chain inside its protected header.

**What a stock verifier does with this shape.** Measured on 2026-12-05 (Evidence has the method): four
stock JOSE libraries in three languages (PyJWT 2.15.0; go-jose v4.1.9 and golang-jwt v5.4.0 in Go;
jsonwebtoken 12.0.0 in Rust) each verify a statement made under the leaf keys of Appendix B's vectors,
once handed the leaf's key, with `alg` `EdDSA` and `ES256`; each tolerates the unknown header member
and `typ`; and none checks either, reads the chain, or refuses the high-S twin of an ES256 signature.
None accepts `alg` `Ed25519`. So a stock library can do the signature step and nothing else: the
steps that make a statement safe (the exact header, the chain by §14.2, the audience, the replay
record) are the protocol's verifier's.

**What is not attempted.** "Portable" could mean that the unmodified software of each ecosystem shows a
person's identity as trusted. That is not reachable here: every stock verifier read anchors on a
domain, an identity provider or a trust list, and "trust this root" is always the verifier's own
configuration. This SEP gives a party that runs the protocol's verifier the same root over any
HTTPS request, and nothing to a party that does not.

## Specification changes

Sections touched: §2 (`identity.md`), §9 (`hosting.md`), §11 (`security.md`), §12
(`errors-limits-conformance.md`), §13.5 (`sealed-envelopes.md`), §14.2 and §14.5 (`certificates.md`),
the index page (`index.md`), and a new section 15, *Statements* (`statements.md`), with its entry in
the table of contents. Line numbers are those of `docs/specification/draft/` at hdtp-spec 566c093.
Every name below (the structure, its `typ`, the header member, the field, the binding and its claims)
is a proposal (open question 1).

### Section 15, Statements (new page)

> **15.1 The shape.** A *statement* is a compact JWS (RFC 7515) signed by a host with the key of the
> identity's current leaf. Its protected header has exactly three members: `alg`; `typ`, whose value
> is `hdtp-statement+jwt`; and `hdtp-chain`, an array of exactly two strings, the leaf's and the
> root's DER in base64 (RFC 4648, Section 4), leaf first. The chain **MUST** be carried in the
> protected header and nowhere else. Its claims are exactly `jti` (at least 128 random bits,
> base64url), `iat` and `exp` (integer seconds), `binding` (a name from the registry in 15.2) and that
> binding's claims, each as the registry fixes it. A verifier **MUST** refuse a header with any member
> but these three, `jwk`, `x5c`, `kid` and `jku` among them, and claims with one more or fewer. `exp`
> **MUST** be no later than `iat` plus 300. The header and the claims are written in the canonical
> JSON form of §13.1's protected header.
> The signature is pure Ed25519 with `alg` `EdDSA`, or ECDSA P-256 with SHA-256 and `alg` `ES256`,
> as the 64 bytes R‖S of RFC 7518, Section 3.4; `alg` names the leaf key's own algorithm. A verifier
> accepts either twin of an ECDSA signature (§14.1: a signature that is never compared as bytes "harms
> nobody"), and verifies an Ed25519 signature strictly, so that it has no twin (§14.5).
>
> **15.2 Bindings.** A binding fixes, for one protocol: its closed list of claims and how each is
> computed from that protocol's own bytes; the audience a verifier checks; the time allowed; the
> replay rule; and where in the protocol the statement travels. A binding is added to this registry
> by an enhancement proposal, and only so: a claim whose meaning its caller defines is a signature
> over anything.
>
> | Binding | Claims | Carried in | Audience | Time | Replay |
> |---|---|---|---|---|---|
> | `http-request` | `htm`, the method; `htu`, the target URI; `cd`, the content's digest; `ct` and `ce`, each exactly when the request has the field; `ath`, exactly when the request carries an access token | the request field `HDTP-Proof` | the method and the URI the request was routed to | at most 300 s | (root, `jti`), kept until `exp` |
>
> *The `http-request` binding.* `htu` is the target URI with its query, in the normal form of §14.1
> widened to admit a query and a trailing slash; the query is carried as sent, and a `?` with nothing
> after it is a query, present and empty. `cd` is the base64url SHA-256 of the request's content as
> RFC 9110 defines content (transfer coding removed, content coding kept, which is what RFC 9530's
> `Content-Digest` covers), and of the empty string when there is none. `ct` and `ce` are the values
> of the Content-Type and Content-Encoding fields, each its combined value (RFC 9110, Section 5.3),
> fixed by the client before the statement is signed. `ath` is the base64url SHA-256 of the access
> token, as DPoP's `ath` (RFC 9449, Section 4.2); an access token is the credential of an
> Authorization field of the `Bearer` or `DPoP` scheme. A scheme is matched without regard to case
> (RFC 9110, Section 11.1).
>
> **15.3 Signing.** A host **MUST NOT** sign a statement except for its own identity's agent, with the
> key of the identity's current leaf, while that leaf is within its dates at the moment of signing.
> It **MUST NOT** sign one unless the identity's owner has turned statements on and the owner's
> signing policy admits the target; the policy is off until the owner turns it on. A destination in
> the policy is an origin (scheme, host, port), optionally narrowed to a path prefix. The signer is
> given the binding's claims as typed values (for `http-request`: the method, the URI and the
> digests, never the content or the token) and writes every member itself. It **MUST** refuse a URI
> that is not in the normal form, and does not normalise one. It takes nothing from the party that
> will verify: no challenge, no negotiated coverage. Each statement signed, and each signing request
> the policy refuses, **MUST** be one entry in the identity's audit log: for a statement, the binding,
> the method, the target without its query, the digest of the query, `jti`, the content's digest and
> the policy rule that admitted it; for a refusal, the origin asked for and the reason; never the
> content.
>
> **15.4 Sending.** A client attaches a statement only to the request it was signed for. A client
> **MUST NOT** attach one to a request whose Authorization field is of a scheme other than `Bearer` or
> `DPoP`, and **MUST NOT** follow a redirect with the field attached: a redirect that is followed is a
> new target, which needs a new statement under the same policy. Until a carrier is defined for MCP,
> a client **MUST NOT** attach a statement to a request it makes as an MCP client.
>
> **15.5 Verifying.** A *verifier* holds no pin. It **MUST** verify in this order and refuse at the
> first failure:
>
> 1. a size bound and its budget, before any parsing;
> 2. the exact form: three base64url parts; the header's three members, in canonical form; the exact
>    `typ`;
> 3. the chain, by §14.2. Rule 5's address in question does not arise: a statement's target is never
>    an address in question;
> 4. `alg` is the leaf key's own; then the signature, under the leaf's key and no other;
> 5. the claims, in canonical form: the fixed ones and the binding's, exactly; the binding is one this
>    verifier serves.
>
> Then the binding's checks. For `http-request`, a verifier **MUST** check, in this order:
>
> 6. `htm` is the method received, and `htu` is byte-equal to the public URI of the resource the
>    request was routed to: the origin and any path prefix from the verifier's configuration, never
>    from a request field; the path and query as received;
> 7. `cd` matches the content received; `ct` and `ce` match the fields received, and are present
>    exactly when they are; `ath` is present exactly when the request carries an access token, and
>    matches it; a request with an Authorization field of another scheme is refused;
> 8. `iat` is within 300 s of now, now is before `exp`, and `exp` is no later than `iat` plus 300;
> 9. (root fingerprint, `jti`) is unseen, in a record shared by everything that can accept the same
>    target, kept until `exp`.
>
> A verifier **MUST** record the statement before anything at its target answers, a redirect
> included. A failed verification is one refusal whatever step failed; the reason goes to the
> verifier's own log. What a verification yields is that this request was signed now, for this URI, by the holder of
> a leaf of root R whose endpoint is E. The protocol binds nothing to R for the verifier: no pin on
> first sight, no tie to an account or a token's subject.
>
> **15.6 Where a statement is never a proof.** A statement is not a credential on the MCP surface of §6.
> An agent server **MUST NOT** accept one as a caller's proof, and no pin is read, written or moved
> because of one (§14.3, §5.3).

### The MUSTs this adds

S1 to S7 change the closed list of §13.5, which today reads: "That key signs exactly four
structures — a TLS handshake, a certificate signing request, a card, an envelope — each
distinguishable by its first bytes, and an implementation **MUST NOT** sign anything else with it"
(`sealed-envelopes.md:82`). S8 to S12 add rules for a client and a verifier, which sign nothing, and
change no existing sentence except the sentences of §14.2 that the table below maps to S10
(`certificates.md:44`, `:50`, `:53`). S13 changes `identity.md:22`. Where a MUST changes another
sentence, that sentence is quoted beside it.

1. **S1** (15.1): a statement's chain is carried in the protected header and nowhere else. It holds
   the property every existing proof has, a signature over the chain it speaks for (Q2, case (b)).
2. **S2** (15.1): a verifier refuses a header with any member but `alg`, `typ` and `hdtp-chain`, and a
   claim set with a claim more or fewer. It changes `certificates.md:51` ("the leaf's key is then the
   proven key: the key `sig` is verified under (§13), the key a client certificate presents, and the
   key to seal to"): the key a statement is verified under is that one and no other (Q2, case (a)).
3. **S3** (15.1): `exp` no later than `iat` plus 300.
4. **S4** (15.3): a host signs a statement only with the current leaf's key, within its dates. It
   leaves unchanged the sentence of `hosting.md:7` that reads "a host **MUST** stop using the key of a
   leaf that has expired and **MUST** destroy it", and makes it checkable where statements are signed;
   the line's renewal clause changes (table below).
5. **S5** (15.3): a host signs only when the owner has turned statements on, only for an admitted
   target. It changes `hosting.md:5` ("the identity's data — contacts, threads, media, invites,
   settings, audit log"): the signing policy is one of those settings.
6. **S6** (15.3): the signer refuses a URI not in the normal form.
7. **S7** (15.3): one audit entry per statement, with the members listed and never the content, and
   one per signing request the policy refuses, with the origin asked for and the reason.
8. **S8** (15.4): a client does not attach a statement to a request under another Authorization
   scheme, and does not follow a redirect with it attached.
9. **S9** (15.4): no statement on a request a client makes as an MCP client, until a carrier is
   defined.
10. **S10** (15.5): a verifier follows steps 1 to 5 in order, then the binding's.
11. **S11** (15.5): for `http-request`, steps 6 to 9, with the audience from configuration, never from a
    request field (Q2, cases (c) and (d)).
12. **S12** (15.5): a verifier records a statement before anything at its target answers.
13. **S13** (15.6): an agent server does not accept a statement as a caller's proof. It changes
    `identity.md:22` ("a caller proves possession of its leaf key in either of two ways") to "a caller
    of an endpoint proves possession of its leaf key in either of two ways" (table below), and makes
    the count explicit.

### Changes to existing sentences

From a sweep of every draft page at 566c093.

| File:line | As it reads | As it will read | The MUST it holds |
|---|---|---|---|
| `sealed-envelopes.md:82` (§13.5; `13.5#1`) | "That key signs exactly four structures — a TLS handshake, a certificate signing request, a card, an envelope — each distinguishable by its first bytes, and an implementation **MUST NOT** sign anything else with it." | "That key signs exactly five structures — a TLS 1.3 handshake, a certificate signing request (PKCS #10), a card (§3), an envelope (`protected ‖ enc ‖ ct`, §13.1) and a statement (a compact JWS of the one shape of section 15) — and an implementation **MUST NOT** sign anything else with it." The first-bytes clause goes. SEP-0011 changes the same sentence to name TLS 1.3; both apply | `13.5#1`, S1 to S7 |
| `certificates.md:94` (§14.5, the unlocked wallet) | "the leaf key signs nothing but its four structures (§13.5)" | "the leaf key signs nothing but its five structures (§13.5)" | `13.5#1` |
| `certificates.md:44` (§14.2) | "`envelope_invalid` in an envelope, a refused handshake for a client certificate, `bad_request` for a card:" | "`envelope_invalid` in an envelope, a refused handshake for a client certificate, `bad_request` for a card, the refusal of section 15 for a statement:" | S10 |
| `certificates.md:50` (§14.2 rule 5) | "When the verifier knows which address is in question — the URL it dialed, the endpoint it pinned, the endpoint in the card — the URI **MUST** equal it byte for byte" | unchanged, followed by: "A statement has no address in question: its target is never one (section 15)." | S10 |
| `certificates.md:51` (rule 6) | "the key `sig` is verified under (§13), the key a client certificate presents, and the key to seal to." | "the key `sig` is verified under (§13), the key a client certificate presents, the key a statement is verified under (section 15), and the key to seal to." | S2 |
| `certificates.md:53` | "It trusts the fingerprint it pinned and the rules above." | unchanged, followed by: "A verifier of statements holds no pin; what it learns is a root and an endpoint, not a contact (section 15)." | S10, S13 |
| `certificates.md:67` (§14.3) | "an attacker holding a leaf key stolen from a host can call a contact that has not heard of the renewal" | "... can call a contact that has not heard of the renewal, and can sign statements to any verifier until that leaf's `notAfter`, since a verifier of statements hears of no renewal (section 15)" | — |
| `certificates.md:82` (§14.5, a leaf key) | "The key is reached only at its one address, can claim no other" ... "contacts that exchange nothing until then ...; ciphertext recorded to that key (§13.5)" | the first clause gains: "and, where the host signs statements, signs them for any origin until the leaf expires"; the last column gains: "every verifier of statements, until the leaf's `notAfter`" | — |
| `certificates.md:83` (§14.5, the current host) | "bounded to one address and one date by the leaf" | "bounded to one address and one date by the leaf, except that it can sign statements for other origins; a conforming host only inside the owner's policy (section 15)" | S5 |
| `certificates.md:84` (§14.5, a former host's leaf) | "contacts the new host never reached, until the leaf expires" | "contacts the new host never reached, and every verifier of statements, which hears of no move, until the leaf expires" | — |
| `security.md:13` (§11, revocation) | "A contact that has not seen a newer leaf accepts the older one until its `notAfter` (§14.3)" | "... until its `notAfter` (§14.3); a verifier of statements, which holds no pin, accepts it until then in every case" | — |
| `hosting.md:7` | "the new leaf outranks the stolen one with every contact it reaches (§14.3)" | "... with every contact it reaches (§14.3); no renewal reaches a verifier of statements (section 15)" | — |
| `hosting.md:5` | "the identity's data — contacts, threads, media, invites, settings, audit log" | unchanged, followed by: "The signing policy for statements, where the host signs them, is one of those settings (section 15)." | S5 |
| `identity.md:18` | "It travels everywhere identity must: as the TLS client certificate chain, inside a sealed envelope ..., in the `redeem_invite` and `get_card` results, and on the invite landing (§4)." | the list gains: "and in the protected header of a statement (section 15)" | S1 |
| `identity.md:20` | "Then the leaf's key is the identity's voice at that address" | "Then the leaf's key is the identity's voice at that address, and, in a statement, to a party elsewhere, with no address in question (section 15)" | — |
| `identity.md:22` | "a caller proves possession of its leaf key in either of two ways" | "a caller of an endpoint proves possession of its leaf key in either of two ways"; a statement is not a third (section 15) | S13 |
| `identity.md:11`, `sealed-envelopes.md:5`, `index.md:7` | the leaf key's three jobs: TLS, envelope signatures, sealing | unchanged where the list is a summary; `identity.md:11` gains "and, where the host signs them, statements (section 15)" | — |
| `index.md:5` | "It is built from mutual TLS, X.509 certificates and MCP tools, with one addition: a sealed envelope (§13)" | unchanged: a statement is not part of how two agents talk; read again when this SEP is accepted | — |
| `hosting.md:64` (§9.1) | "It **MUST** show the person the asking origin, the `recipient` as the host's own claim, the endpoint, the validity and whether the host is new." | unchanged in this SEP (open question 5) | — |
| `errors-limits-conformance.md:61` (§12) | "An implementation advertising `X-HDTP-SEAL: optional\|required` additionally implements §13" | followed by: "A host that signs statements additionally implements section 15's 15.1, 15.3 and 15.4. A *verifier* of statements implements 15.1, 15.2 for the bindings it serves, and 15.5, and holds no pin; it need be neither an agent server nor a wallet." The error table is not touched: it lists the codes of tool results (line 3), and a statement's refusal is not one | S1 to S12 |
| `security.md` (§11, the table) | its rows | a new row, *Identity on another protocol*: "A statement under the current leaf (section 15), bound to one request, fresh and recorded · Who is speaking is shown to every party on the path; a stolen leaf key signs statements until `notAfter`; a verifier hears of no renewal"; the replay, renewal and custodial rows read again | — |
| `index.md`, table of contents | items 1 to 14 and two appendices | gains "15. Statements" | — |

Read against the design and left as they are: `certificates.md:61`, `:63` and `:65` (§14.3's rule and
how a newer leaf arrives) and `errors-limits-conformance.md:67` and `:68` ("from any exchange"; the
new-address flow), because no statement reaches a pin; `certificates.md:3` and `index.md:18`
("nothing is fetched", "no directory"), true while the chain travels by value and nothing is
published; `sealed-envelopes.md:39`, which no statement touches; the sentences about calls on the
protocol's own doors (`adding-contacts.md:51`, `architecture.md:29`, `mcp-server.md:5`,
`security.md:7`); §3 to §6; §9's ceremony; §13.1 to §13.4; §14.1; §14.4. The repository's design
principles say "Never invent a parallel message protocol": a statement is not a message protocol
and is refused on the protocol's own surface; whether that reading stands is the maintainer's call.

### Open questions

1. **The names.** The structure, its `typ`, the header member, the field and the claims are all
   proposals.
2. **JWS or RFC 9421.** The proposal is JWS (Alternatives). A probe that would send both through a real
   edge and compare what survives did not run; the choice rests on the reasons in Alternatives and on
   the measurement that four stock libraries verify the JWS shape. The proposal: run that probe before
   this SEP leaves Draft.
3. **`EdDSA` or `Ed25519`.** RFC 9864 (October 2025, read at the RFC Editor on 2026-12-05) marks the
   JOSE identifier `EdDSA` Deprecated and registers `Ed25519`. Its definition of Deprecated (Section
   4.4) says the replacement "SHOULD be utilized in new deployments in preference to the deprecated
   identifier, unless there exist documented operational or regulatory requirements that prevent
   migration away from the deprecated identifier". Measured: four of four stock libraries accept
   `EdDSA` and none accepts `Ed25519` (Evidence). The proposal: `EdDSA`, with that measurement as the
   documented requirement, and `Ed25519` when stock libraries accept it. A verifier of the protocol's
   own needs no library, so the choice matters only to verifiers built on stock ones.
4. **A key of its own.** One structure under the leaf key now, or wait for a signing key of its own in
   the next generation (Alternatives). The proposal: now, on the conditions this SEP meets.
5. **The ceremony.** Whether §9.1's list of what a wallet shows gains a line about statements. The
   proposal: none in 1.x: it would be a MUST for every wallet, this SEP is optional, and a signing
   request tells a wallet nothing about what the asking host implements. The consent is the owner's
   act at the host (15.3), which covers a leaf issued before this SEP as well.
6. **The policy's levels.** Off, then a question to the owner on the first use of each origin. Whether
   a third level, any HTTPS origin with each first use shown, is offered at all.
7. **A verifier that follows renewals.** Whether a verifier may keep, per root, the newest leaf it has
   accepted and refuse an older one, by §14.3's order and its rule for equal dates. It can only refuse
   more, and it is the one way a verifier with no pins could follow a renewal. It costs a record per
   root seen; anyone can make a root, so the record needs a bound, and a bounded record can be
   flushed, which narrows the case and does not close it. The proposal: yes, as an option.
8. **MCP as a carrier.** MCP's authorization text (revision 2026-07-28, "Token Handling") says clients
   "MUST NOT send tokens to the MCP server other than ones issued by the MCP server's authorization
   server" and servers "MUST NOT accept or transit any other tokens". Whether a proof beside the access
   token is a "token" there is MCP's to say. MCP's authorization-extensions repository carries an
   experimental DPoP profile, a signed proof in a field of its own beside the access token, which is
   the precedent for writing the statement up as an extension. Until one of the two is settled, S9
   holds. A host cannot hold it for its agent: to a host, an MCP endpoint is one more HTTPS URL.
9. **The timing.** 1.1.0 with SEP-0011, after 1.0.2 is released, or later, with the next generation's
   work. GOVERNANCE calls a Z "a correction or clarification"; a new signed structure is neither, so
   it is not proposed for a 1.0.z.
10. **A host that judges statements against its pins**, so that a contact is recognised over another
    protocol. Not in this SEP. It would need the pin decision taken from the core's one place as a
    third door, with every address effect withheld (under `accept_new_hosts: auto`, §5.3, a newer leaf
    at another endpoint re-pins without the owner, and a statement must never move an address);
    §14.3's sentence on a new address (`certificates.md:61`) and §12's new-address clause scoped to
    match; and an audience the host itself holds, because one supplied in the call lets a statement
    relayed from another service pass as the contact.
11. **The raw signer.** hdtp-identity's contract has a raw `sign` that takes any key and any bytes
    (`CONTRACT.md:140`; the Go port's `callSign`, `go/api_keys.go:95`). The reference implementation
    does not call it, or the Go port's other general signers, with a leaf key outside its tests: they
    are called in four test files and nowhere else (hdtp-gateway 3324f09); CSRs and envelopes go
    through typed functions, TLS through Go's `crypto/tls`, and the card through a signer of the
    node's own (`internal/identity/manager.go:26-30`). A wallet may need the raw signer for the root
    key, which it is free to sign certificates with. The proposal: hold `13.5#1` by a guard in each
    implementation (a test that the leaf key reaches a signer in exactly the listed places) and leave
    the contract as it is. The stricter choice replaces `sign` by typed functions for a wallet's uses,
    which changes a released library's public API.
12. **Credentials the statement does not bind.** S8 refuses a statement on a request under any
    Authorization scheme but `Bearer` and `DPoP`, while a cookie, a field of its own, the query and the
    content stay open, and the query and the content's digest are shown to every receiver (Security).
    The choices: keep S8 and state the rest as a cost (the proposal); drop S8 and treat every other
    scheme as the cookie case; or add a rule that a client must not attach a statement to a request
    that carries a credential in its query or its content, which a client can only follow where it
    knows which parts are credentials.

## Wire

No member of the card, the envelope or the export moves, and no version number moves:
`X-HDTP-VERSION`, an envelope's `v` and an export's `hdtp_export` stay as they are. Two
implementations of which one signs statements and one does not interoperate as before: a statement
never travels between two HDTP endpoints as a proof (S13).

A server that does not know the field is expected to ignore it. That was not measured: no stock
server, client or edge was run with the field (Evidence). What a stock HTTP client does with the
field on a redirect to another origin was read, not run: the Fetch standard removes only the
Authorization field on such a redirect, and Go 1.26.6's client drops six credential fields, none of
them a field of this protocol's (`net/http/client.go`; both read by an earlier reader of this
proposal, not re-read for this draft), so a client sends `HDTP-Proof` on unless it
is written not to (S8).

Costs, against the speed rule SEP-0007 proposes (no round trip added to a message between contacts
that know each other; at most 4 KB more for a message and its answer): a statement adds no round trip
and touches no message between contacts. It adds one field of 1,784 bytes under an Ed25519 leaf and
1,992 under a P-256 leaf, for a target URI of 37 characters and without `ct`, `ce` and `ath`
(measured). A POST with JSON content and an access token adds `ct` and `ath`, about 100 bytes more
(computed from base64url: about 32 characters for a `ct` of `application/json` and about 70 for
`ath`; not measured). It grows by about four bytes for every three of URI (computed from base64url;
measured: 8 characters more gave 11 bytes more). The verifier's cost is one chain validation and one
signature check per request, and a replay record kept for 300 s; neither was timed.

## Security

**§14.5, case by case.**

- *A leaf key, from a host.* Worse: the key now also signs statements, for any origin, accepted by
  every verifier until the leaf's `notAfter`, because a verifier holds no pin and hears of no renewal.
  A contact still learns of a renewal at its next exchange. What bounds the case is the leaf's
  lifetime, the person's own choice (§2), and open question 7's option.
- *The current host, rogue.* It can sign statements at origins outside the leaf's one address, which
  the row's "bounded to one address" no longer covers. A custodial host could sign without the owner's
  consent, as it can already answer in the person's name. What the person can check is the audit
  entries (method and target of each statement, never its content), and those are the host's own.
- *A former host's leaf.* Every verifier of statements, which hears of no move, until the leaf
  expires. A conforming former host has destroyed the key (§9).
- *An unlocked wallet, driven by a page.* Unchanged: the wallet signs certificates with the root and
  never a statement. The row's "four structures" becomes five.
- *The wire, as a carrier or edge.* A statement is readable by every carrier and every receiver: it
  shows the root's fingerprint, the endpoint and the person's chosen name (the root certificate's
  subject), linkable across destinations for as long as the root lives. An envelope carries none of
  the three in the clear. Web Bot Auth's draft warns its own users of exactly this correlation of a
  person across origins ("This protocol is not suited to such deployments"; read by an earlier
  reader, not re-read for this SEP).
- *The root, a CSR, a certificate read two ways, a card altered in transit, a forged
  `certificate_renewed`, a hostile address, free roots, a planted row.* Unchanged.

**Cross-structure forgery.** With the first-bytes clause gone, what keeps the five structures apart is
their grammars. A statement's signed input is ASCII base64url text, a dot and more of it, whose first
part decodes to a JSON object of exactly three members. None of the other four is of that form: a
certificate signing request's signed input is DER and a TLS 1.3 handshake's begins with 64 bytes of
0x20 (RFC 8446, Section 4.4.3); a card's is the vCard text exactly as sent (`contact-cards.md:27`);
an envelope's is `protected ‖ enc ‖ ct`, decoded, and so begins with the raw bytes of a canonical
JSON object, `{`, where a statement's begins with base64url (`sealed-envelopes.md:16`). Under TLS 1.2 a server's handshake signature begins with 32 bytes a client
chooses; no forgery through it is known, and SEP-0011 removes the case. A statement cannot pass as a
client assertion, an ID token or an access token at a conforming verifier, which requires `iss`,
`sub` or `aud`, none of which a statement has, nor as a DPoP proof, which must carry `jwk`.
RFC 8725, Section 3.12, asks that the validation rules for different kinds of JWT be mutually
exclusive; a statement meets it by its type, its required claims and its header, and not by a key of
its own.

**What remains, stated plainly.**

- **The policy does not bound where a statement is shown.** The agent holds the statement and sends
  it, and what an agent reads can steer it. Whoever receives one learns who is speaking. It cannot use
  it at any other target. At the statement's own target it can use it once, for that same request
  and before it expires, if the target had not yet recorded it and the request carried no access
  token in its Authorization field; a token carried in the query is no protection, because whoever
  receives the statement reads it from `htu`. S8 and S12 bind conforming software and nobody else, and
  an edge in front of a verifier can still redirect first.
- **A statement shows a digest of the access token.** For a random token that is harmless, and DPoP
  shows the same. The binding takes no other credential: an Authorization field of another scheme,
  `Basic` among them, is a credential the statement does not bind, so a client attaches no statement
  to such a request (S8). The rule refuses some schemes whose credentials would leak nothing, and a
  credential in a cookie or a field of its own is not covered either, so it can be swapped or added
  under a statement. Treating every other scheme as the cookie case instead is the alternative (open
  question 12).
- **A statement shows the query in the clear and a digest of the content.** `htu` carries the query
  as sent, and `cd` is a plain SHA-256, which can be guessed when the content is (a password a person
  chose, in a login form). A credential carried in the query or in the content is therefore shown to
  every party that receives the statement, and kept with it (open question 12).
- **A statement is evidence anyone can check, for good.** An envelope's signature covers ciphertext; a
  statement's covers a readable description of one request, and whoever keeps it can show it to
  anyone.
- **The far party has to run the verifier.** Nothing here finds such a party, or tells one that the
  protocol exists.
- **One key for TLS, envelopes, sealing and statements**, against the general advice not to use one key
  for unrelated operations (RFC 7517, Section 4.3, says so of a key's declared operations).
- **A careless verifier is not protected.** One that checks the signature and skips the exact header,
  the claims or the audience accepts what a conforming one refuses; all four stock libraries measured
  do exactly that much and no more. A verifier package is the answer the project can give; nobody can
  be made to use it.
- **An agent can be steered** to say things at an admitted origin, and they go out signed. The policy
  bounds the targets a statement can name, not what is said there.
- **Replay inside 300 s** at a verifier whose replicas share no record. Step 8 accepts an `iat` up to
  300 s ahead of the verifier's clock, so a statement from a signer whose clock runs fast is accepted
  for up to 600 s of the verifier's own time; a tighter bound on an `iat` ahead of now (60 s, for
  instance) is the alternative.
- **What `http-request` does not cover:** the response; every other header field, a session identifier
  among them; streamed content. The host signs digests it is given, so that the content hashed is the
  content sent is the agent's to answer for. A statement can be stripped in transit and the request
  goes on unsigned; a response that depended on one must be marked uncacheable by its server. Where
  any of that matters, the sealed envelope remains the carrier.
- **An edge that rewrites what is covered causes a false refusal:** the path, the query, the content
  coding, a Content-Type it sets or changes, an Authorization field it replaces or strips. The
  verifier has to sit where the request arrives as sent. Whether any real edge keeps a statement byte
  for byte, and the largest field it passes, was not measured.
- **Everything here is classical cryptography.** A statement under a post-quantum leaf carries a much
  larger chain: the next generation's leaf is estimated at four to five times today's, near the 8 kB
  some servers allow one field (estimated; not measured), and a chain with post-quantum signatures on
  both certificates cannot ride a header. Naming the chain instead of carrying it is the next
  generation's to design, on SEP-0008's fetch.

**Intrusion scenarios**, for `vectors/intrude.mjs` and an implementation's harness. Each forged input is
forged before it is signed, never patched afterwards. The signer's identity is a new root every run.
A run that never reaches the verifier reports `UNREACHED` and fails. Each is refused unless marked:

1. a replay of an accepted statement;
2. another path on the same origin;
3. another tenant's path behind the same verifier, with a request field naming the first tenant's
   prefix;
4. another query, a token carried in the query swapped among them; an empty query against none, and
   none against an empty one;
5. another method;
6. changed content; another Content-Type or Content-Encoding value; either field added or removed;
7. an access token swapped, added or removed, under `Bearer` written in lower case as well;
8. an Authorization field of another scheme;
9. the chain re-wrapped under a second root that certifies the same leaf key;
10. a header carrying an attacker's `jwk` over a victim's chain, signed by the attacker;
11. any further header member; the chain outside the protected header;
12. a claim more or fewer; another binding's name; claims not in canonical form;
13. expired; an `iat` further ahead than the window; a lifetime over 300 s;
14. DER where R‖S is expected;
15. a statement signed under a leaf past its `notAfter`, with the chain otherwise valid;
16. the statement's signed bytes offered to the envelope's, the card's and the CSR's verifiers;
17. a statement offered as a caller's proof to an agent server's `tools/list`;
18. *the control, which must get through, and runs last*: a genuine statement under a new root, at its
    own target, accepted; and both ECDSA twins of one genuine statement, the second refused as a
    replay of the first (one `jti`).

Every new check is shown red on the code as it was.

## Alternatives

- **An RFC 9421 HTTP message signature for requests.** It is the standard for exactly this: its tag
  sits in the signed bytes and its verifiers select by it, and a field of this protocol's own can be
  a covered component, so it could carry the chain. Two reasons often given against it do not separate
  the two: an edge that rewrites a covered component causes a false refusal under either, and the
  correlation warning of its deployed profile applies to a statement as much. What separates them: one
  field against several; the same signed shape serves a binding that is not HTTP; less parsing to
  hand-write in two ports; and four stock JOSE libraries verify the JWS shape today (measured). The
  probe that would compare what survives a real edge did not run (open question 2).
- **A signing key of its own.** The next generation's leaf could carry a signing key beside the sealing
  key SEP-0007 proposes (one certificate, one ceremony); the TLS key would then sign only handshakes
  and CSRs, and statements, envelopes and cards could move to a post-quantum algorithm without waiting
  for TLS stacks. The case for waiting is that no JWS should sit under the key that also does TLS and
  opens envelopes. The case for not waiting: the structures stay apart by grammar (Security), and the
  conditions under which a statement can sit under the leaf key (the TLS 1.3 floor of SEP-0011, no key
  member in the header, the verification key the leaf's and no other, the target bound to the routed
  request in a stated normal form) are each met here. The header member `hdtp-chain` is the protocol's
  own, not `x5c`, whose two registered forms require the first certificate's key to be the signing
  key, so the shape carries over to a key of its own unchanged, with `typ` naming the generation
  (open question 4).
- **The ecosystem route: publish, and speak each ecosystem's own format.** The identity publishes a key
  set, an OAuth client metadata document and an A2A Agent Card, and the leaf key signs those
  ecosystems' own token kinds (an OAuth client assertion; a DPoP proof; an Agent Card signature). It
  is the only route by which unmodified software verifies anything, and it is a different promise: a
  stock verifier concludes "the agent at this URL", so the URL is what is trusted, not the root, and a
  former host that keeps serving a key at the old URL is accepted indefinitely. It needs a document
  others fetch (against "nothing is fetched" and "no directory", `certificates.md:3`, `index.md:18`)
  and a second kind of token under the one key. Not in this SEP; whether the protocol ever offers it
  is a separate decision, which no probe answers.
- **A credential per protocol** (for instance an S/MIME certificate for mail beside the leaf). A
  certificate of another shape fails §14.2 rule 1 and is not a leaf; a second conforming leaf breaks
  §9's rule that a wallet "**MUST NOT** issue a second while one is live except as its replacement"
(`hosting.md:36`);
  and a credential per protocol with a scope is a delegate key with a grant, which the protocol does
  not have. It buys no stock acceptance either: a personal root is untrusted by every stock verifier.
  Signed S/MIME mail cannot ride the leaf (RFC 8550 has a receiver check the certificate's key usage
  and name), so mail, if it comes, comes as a later binding of the statement or with a credential of
  its own in the next generation.
- **DPoP itself in its own field.** It must carry `jwk`, and it binds a token to the key.
- **A `Client-Cert` field** (RFC 9440). It is a proxy's assertion of a TLS client certificate, and a
  conforming proxy strips a client's own.
- **A published key set or `jku`.** A fetch, against "nothing is fetched".
- **A DID as the name.** `did:x509` hashes the certificate, not the key, so a root certificate signed
  again changes it, and it resolves by RFC 5280; the protocol has no DIDs (`index.md:5`).
- **Short-lived proof keys under the leaf**, or the host as an intermediate authority. The first is a
  delegate key; the second is ruled out by §14.5: a leaf key "can neither issue nor move".
- **Widening the envelope.** It is sealed to the recipient's HDTP key, carries only an MCP call, and
  must arrive within 300 s.

## Deferred

The compiled 2.0 draft (branch `hdtp-2.0`, `docs/2.0-compile-notes.md`, choice 12) leaves this SEP out.
It serves the A2A binding, which no proposal has written yet, and in 2.0 its statement would carry a
chain of about 14 KB in an HTTP header. In 2.0 the leaf key no longer signs (SEP-0018), so a statement
would be signed by a key of purpose `sign`, and `EdDSA` becomes `Ed25519` (RFC 9864). It returns with
the A2A binding.

## Evidence

**Measurements.** Made on 2026-12-05 in scratch space, with no change to any repository. A Node.js
script built statements under the leaf keys of Appendix B's vectors (`leaf_a`, Ed25519; `leaf_b`,
P-256), with the header and claims of 15.1 and `http-request`'s `htm`, `htu` and `cd` (the `ct`,
`ce` and `ath` claims were not made). Controls: the vectors' `leaf_a` key re-signed the vectors'
signed card and reproduced its `card_sig` byte for byte; each leaf key matched its certificate; each
chain passed the vectors' §14.2 validator.

- *Stock libraries.* PyJWT 2.15.0, go-jose v4.1.9, golang-jwt v5.4.0 and jsonwebtoken 12.0.0 (Rust,
  `rust_crypto` backend), each handed the leaf's public key: all four verified `EdDSA` and `ES256`,
  the high-S twin included; all four refused `alg` `Ed25519` (PyJWT: "Algorithm not supported";
  golang-jwt: "signing method (alg) is unavailable"; jsonwebtoken: "unknown variant `Ed25519`";
  go-jose at parse or at verify); all four tolerated `hdtp-chain` and the `typ`, and checked neither. A
  one-character change to the payload was refused by the three libraries it was run against (not run
  in Rust). Node's `jose` was not run: no copy was installed.
- *Sizes.* 1,784 bytes (Ed25519, `EdDSA`; header 1,428, payload 268), 1,787 (`Ed25519`), 1,992 (ES256;
  header 1,636), for `htu` `https://api.example.com/t1/orders?x=1`, without `ct`, `ce` and `ath`;
  8 characters more of URI gave 1,795 and 2,003 (11 bytes more).
- *Refusals.* A verifier following 15.5 in order, and four verifiers each wrong in one place, both
  leaves: the genuine statement was accepted by all five and, offered again, refused by the right one
  at step 9. (a) An attacker's `jwk` over the victim's chain, signed by the attacker: accepted as the
  victim's root by a verifier that takes the key from `jwk`; refused by the right one at step 2, and
  without `jwk` at step 4. (b) A second root certifying the victim's leaf key: accepted as the
  attacker's root only by a design that carries the chain outside the signature; the right verifier
  credited the victim's root, and the compact token re-wrapped under the second root was refused at
  step 4 by the right verifier and by the wrong design's verifier (the two run on it). So the re-wrap is stopped by S1, not by a check a
  verifier could skip. (c) A statement for one path at another path of the same origin, and (d) one
  tenant's at another tenant's verifier with a request field naming the first prefix: accepted by
  verifiers that check only the origin or take the prefix from the request; refused by the right one at
  step 6, and (d)'s statement accepted at its own tenant.

Not measured: any edge (no statement was sent through one); any stock server or client with the field;
what stock clients do with the field on a redirect, or write into Content-Type at send time; any A2A
SDK; the time to sign or verify; a Workers runtime, a phone or a browser.

**Vectors.** New vectors in Appendix B: one statement per leaf type under the vectors' keys, with a
fixed `jti` and time, and its refusals; the intrusion scenarios above in `vectors/intrude.mjs`.

**The MUST registry.** hdtp-identity's `PROOFS.md` lists 101 normative sentences for 1.0, each beside
what holds it. `13.5#1` is held today "*node, by declaration*" (`PROOFS.md:198`); this SEP moves it to
a test: in each implementation, that the leaf key reaches a signer in exactly the listed places, and in
the core the list of functions that sign, held by a test. S1 to S3, S6 and S10 to S12 are held by the
core's vectors and intrusion scenarios in both ports; S4, S5, S7 and S13 by a host's tests in the
registry's `gateway:` form; S8 and S9 by the client the core ships with the verifier, where one is
built, and otherwise named as the implementation's.

**Implementations.**

| Holder | Change | State |
|---|---|---|
| hdtp-identity | `statement_sign` and `statement_verify` in both ports and the contract (`CONTRACT.md`, `contract/contract.json`), with a parity case; ECDSA as 64 bytes R‖S, written and strictly read, where everything the core signs today is DER; `hdtp statement verify` in the CLI; `js/musts.json` and `PROOFS.md`; the note under `sign` (`CONTRACT.md:143`, "`sign` is the leaf key's one signing primitive; a host signs exactly four structures with it"), which is not true of today's callers either (open question 11). No JOSE library and no new dependency: both ports already have a canonical JSON writer and base64url | to do |
| a verifier package | the binding's checks, the replay record, the configured origin and prefix, and the rule that it records before its target answers; where it lives is open | to do |
| the node (hdtp-gateway) | one signing operation on the owner's own tool surface, behind its policy point, with the policy (off by default), its question to the owner, one audit entry per statement and the guard for `13.5#1`; TLS 1.3 on its peer links (SEP-0011) before or with it. Its prose restates §13.5's sentence in four places, each of which changes: `SECURITY.md:43`, `SPEC.md:1253`, `docs/crypto-review-brief.md:68-73`, `docs/threat-model.md:139-143` | to do |
| a hosted implementation | the same operation, policy, audit entry and guard | not observed |
| the seed | a verifier for the vectors | to do |
