# SEP-0011: The transport

| | |
|---|---|
| Status | Accepted (by the owner, 2026-12-27) |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-05 |
| Target | 1.1, the next 1.x release after 1.0.2 |

## Summary

Every connection between two hosts is TLS 1.3, and its key exchange is a hybrid post-quantum group.
A caller refuses to complete a handshake below TLS 1.3, and so does an endpoint that terminates TLS
itself. A caller offers `X25519MLKEM768` (RFC 10024) and sends its key share in the first
ClientHello. An endpoint supports `X25519MLKEM768` and does not agree on a classical group when the
caller offers a hybrid it supports. No wire member moves. The SEP states what this protects and what
it does not: it protects what crosses a connection that ends at the host, against a recorder who
later breaks one of X25519 and ML-KEM-768; it does nothing for what an edge reads, for what is
stored, for metadata, or for authentication, which stays classical.

## Motivation

**The text claims TLS 1.3 and no rule requires it.** §11 relies on "TLS 1.3 between the two
endpoints" for wire privacy (`security.md:9`, the same sentence in 1.0's `security.md:9`). No
sentence of §2, §10 or §12 says which TLS version a peer link uses, and no MUST names a key
exchange. The reference implementation accepts TLS 1.2 on every peer link.

**Where the node sets a TLS minimum.** hdtp-gateway at 3324f09, every `MinVersion` outside tests and
outside the vendored tunnel library: ten statements, each `tls.VersionTLS12`. Five are peer links
in the sense of this SEP: a connection that carries a call between two hosts, fetches an invite
landing, or carries such a call's bytes behind an edge the implementation runs.

| File:line | What it configures | Peer link |
|---|---|---|
| `internal/public/listener.go:322` | the public listener (`TLSConfig`, :320-326), taken by `internal/node/node.go:1179` and served at `node.go:1577`; it also receives an ingress's onward leg, pinned at `node.go:1190` | yes, endpoint |
| `internal/outbound/client.go:164` | every outbound call to a peer (`tlsConfig`, :162-209, used by `HTTPClient`, :216-228) | yes, caller |
| `internal/cli/contactinit.go:223` | the fetch of an invite landing at a peer's endpoint (`offerClient`, :218-226; §4) | yes, caller |
| `internal/ingress/acme.go:95` | the ingress's public listener in terminate mode, where a caller's TLS ends (passed as `Public` at `internal/cli/ingresscmd.go:298`) | yes, endpoint at an edge the implementation runs |
| `internal/ingress/terminate.go:131` | the ingress's onward leg to the node (`DialNode`, :117-150), which carries the caller's decrypted bytes | yes, the leg behind that edge |
| `internal/tunnel/probe.go:145` | the node's probe of its own endpoint's reachability | no; it checks what a caller sees |
| `internal/internalui/server.go:373` | the owner's internal surface (`LoadTLS`, :362-374) | no |
| `internal/cli/healthcheck.go:79` | the health check of that internal surface | no |
| `internal/cli/ingresscmd.go:404` | the ingress's pairing listener | no |
| `internal/ingress/pairing.go:198` | the node's side of pairing with its ingress | no |

The vendored tunnel library builds its own TLS configurations with no minimum
(`third_party/frp/pkg/transport/tls.go:97` and `:129`), so they take Go's default, which is TLS 1.2
(Go 1.26.6, `crypto/tls/common.go:784-791`). Whether that layer is in use on a given deployment was
not checked; the onward leg inside it has its own TLS, listed above. The node sets no
`CurvePreferences` and no `ClientSessionCache` anywhere (grep over its `.go` files at 3324f09), and
no node test asserts a TLS version or a group.

**What two nodes agree on today.** Measured on 2026-12-05 with Go 1.26.6, standard library only, on
loopback (Evidence has the method):

| Case | Version and group agreed | Handshake round trips |
|---|---|---|
| default client, default server, both with a TLS 1.2 minimum (the node's shape) | TLS 1.3, `X25519MLKEM768` | 1 |
| the client withholds `X25519MLKEM768` | TLS 1.3, `SecP256r1MLKEM768` | 1 |
| the server alone withholds `X25519MLKEM768` | TLS 1.3, `SecP256r1MLKEM768`, after a HelloRetryRequest | 2 |
| the client offers only `SecP384r1MLKEM1024` and classical groups | TLS 1.3, `SecP384r1MLKEM1024` | 1 |
| the server alone offers only `SecP384r1MLKEM1024` and classical groups | TLS 1.3, `SecP384r1MLKEM1024`, after a HelloRetryRequest | 2 |
| either side's preference order reversed | unchanged: the order is ignored on both sides | 1 |
| both sides capped at TLS 1.2 | TLS 1.2, `X25519` | 2 |
| only the server capped at TLS 1.2 | TLS 1.2, `X25519` | 2 |
| a TLS 1.2 side restricted to hybrid groups | handshake failure | — |
| TLS 1.3, no group in common (the client offers only `X25519MLKEM768`, the server only `SecP384r1MLKEM1024`) | handshake failure | — |
| default sides under `GODEBUG=tlsmlkem=0` | TLS 1.3, `X25519` | 1 |

So two nodes get a hybrid group today, by Go's default and by nothing in the text. A peer whose stack
stops at TLS 1.2 gets `X25519`, because no hybrid group exists below TLS 1.3 (Go 1.26.6,
`crypto/tls/common.go:1282-1284` removes the TLS 1.3-only groups). One environment variable on the
operator's machine removes the hybrids without a word. This was inferred from the code and the measurement;
it was not observed between two running nodes.

**What rides on TLS alone in 1.x.** A card whose `X-HDTP-SEAL` is `none`, or absent, which means
`none` (`contact-cards.md:21`), tells senders they "**MUST NOT** seal" (§13.4, `sealed-envelopes.md:78`).
The node sends every call to such a peer in plaintext (`internal/outbound/client.go:363-368`). The
content of those calls is protected by the TLS key exchange and nothing else. So are a
`certificate_renewed` answer, which is "answered, in plaintext" (§14.4, `certificates.md:73`), every
`tools/list`, every invite landing, and the certificates: under TLS 1.2 the caller's chain, sent as its
client certificate, and the endpoint's own chain where it presents one (§2, option (b)) cross in the
clear, so a passive observer learns which root calls which. TLS 1.3 encrypts them: "All handshake
messages after the ServerHello are now encrypted" (RFC 8446, Section 1.2).

**A sentence of §13.5 is false under TLS 1.2.** §13.5 says of the leaf key: "That key signs exactly
four structures — a TLS handshake, a certificate signing request, a card, an envelope — each
distinguishable by its first bytes, and an implementation **MUST NOT** sign anything else with it"
(`sealed-envelopes.md:82`). Where a host presents its chain as the server certificate (§2, option
(b)) and the handshake is TLS 1.2, the server signs `client_random[32]`, `server_random[32]` and the
key exchange parameters, in that order (RFC 5246, Section 7.4.3; for the elliptic-curve exchange
these keys use in TLS 1.2, RFC 8422, Section 5.4). The first 32 bytes are chosen by
whoever connects. No forgery is known: the next 32 bytes are the server's own random. But the
sentence is not true of that structure. Under TLS 1.3 the signature is computed over "A string that
consists of octet 32 (0x20) repeated 64 times", the context string, a zero byte and the content
(RFC 8446, Section 4.4.3), and the sentence holds.

## Specification changes

Sections touched: §2 (`identity.md`), §10 (`deployment.md`), §11 (`security.md`), §12
(`errors-limits-conformance.md`), §13.5 (`sealed-envelopes.md`), §14.5 (`certificates.md`), and the
non-goals of the index page (`index.md`). Line numbers are those of `docs/specification/draft/` at
hdtp-spec 566c093.

**§2, a new paragraph after "Server side"** (after `identity.md:24`):

> **Transport.** A *peer link* is a TLS connection that carries a call from one host to another,
> fetches an invite landing (§4), or carries such a call's bytes between an edge and the host behind
> it when the implementation runs both (§10). A peer link is TLS 1.3. A caller **MUST NOT** complete
> a handshake on a peer link at any earlier version, and an endpoint that terminates TLS itself
> **MUST NOT** either. A caller **MUST** offer the hybrid group `X25519MLKEM768` of RFC 10024 and
> send a key share for it in its first ClientHello. An endpoint that terminates TLS itself **MUST**
> support `X25519MLKEM768`, and **MUST NOT** agree on a group other than RFC 10024's three hybrids
> (`X25519MLKEM768`, `SecP256r1MLKEM768`, `SecP384r1MLKEM1024`) when the caller offers one of them
> that it supports. An edge run by someone else is not held to these rules; an operator who puts one
> in front of a host **SHOULD** choose one that keeps them. A hybrid group protects what crosses the
> connection against a recorder who later breaks one of its two halves. It does not protect what an
> edge reads, what either end stores, the addresses, timing and sizes of the connection, or the
> authentication, which is the leaf's classical signature (§13.5).

The version rule binds the caller as well as the endpoint so that it holds on every link a
conforming caller opens, whoever runs the far end. The group rules name one group to offer and three
that count, so that either side can check the other: a caller that offers only hybrid groups finds an
endpoint that cannot agree on one by a failed handshake (measured where the two sides had no group in
common, the last row of the table in Motivation; an endpoint with no hybrid at all was not run), and a Go implementation reads the group agreed from `tls.ConnectionState.CurveID`.

**Changes to existing sentences.**

| File:line | As it reads | As it will read | The MUST it holds |
|---|---|---|---|
| `identity.md:24` (after) | (nothing) | the paragraph above | T1 to T5 below |
| `deployment.md:23` | "either passing TLS through untouched or terminating public TLS and re-originating over mutually pinned mTLS to the home machine" | "either passing TLS through untouched or terminating public TLS and re-originating over mutually pinned mTLS to the home machine; where it terminates, both legs are peer links and hold §2's transport rules" | T2, T4, T5 at the ingress's listener; T1, T3 on its onward leg |
| `security.md:9` | "TLS 1.3 between the two endpoints; sealed envelopes past terminating edges (§13)" | "TLS 1.3 with a hybrid key exchange between the two endpoints (§2); sealed envelopes past terminating edges (§13)". SEP-0007 changes the same cell for 2.0; if both are accepted: "Every call sealed (§13.4); TLS 1.3 with a hybrid key exchange between the two endpoints (§2)" | T1 to T5 |
| `security.md:10` | "Nothing: HDTP has no post-quantum cryptography. The path is set (§13.5): sealing first, as a hybrid key the leaf carries and one suite; the card as a pointer and the chain sent once, so the change touches neither card nor wire" | "A hybrid key exchange on every peer link (§2). The envelope has no post-quantum cryptography; the path is set (§13.5): sealing first, as a hybrid key the leaf carries and one suite; the card as a pointer and the chain sent once". The clause "so the change touches neither card nor wire" goes: a hybrid key in the leaf grows the leaf, which is in the card and in every chain. SEP-0007 rewrites this row for 2.0; if both are accepted: "A hybrid post-quantum KEM in every leaf, and every call sealed to it (§13.1, §14.1); a hybrid key exchange on every peer link (§2)" | T3 to T5 |
| `security.md:10`, last column | "Sealed traffic recorded today can be decrypted by an adversary that later has a quantum computer" | "Anything recorded where TLS ends before the host (at an edge run by someone else, or on a link whose far end does not keep §2) can be decrypted by an adversary that later has a quantum computer; authentication stays classical". If SEP-0007 is also accepted: "what is not sealed (metadata, an export a person downloads), and the TLS layer where it ends before the host or on a link whose far end does not keep §2; classical signatures" | — |
| `sealed-envelopes.md:82` | "**Post-quantum: not provided.** The path is set so that the change is small." | "**Post-quantum: on the transport only.** A peer link's key exchange is hybrid (§2); the envelope's is not. The path for the envelope is set so that the change is small." SEP-0007 replaces these two sentences and the one after them in 2.0; if both are accepted: "**Post-quantum: sealing and the transport.** Sealing is a hybrid KEM key in the leaf (§14.1) and one suite: recorded ciphertext stays closed if either ML-KEM-768 or X25519 holds. A peer link's key exchange is hybrid (§2). Signatures are classical, and a forger who breaks them later can act as a host until its leaf is renewed (§14.5)." | T3 to T5 |
| `sealed-envelopes.md:82` | "That key signs exactly four structures — a TLS handshake, a certificate signing request, a card, an envelope — each distinguishable by its first bytes, and an implementation **MUST NOT** sign anything else with it." | "That key signs exactly four structures — a TLS 1.3 handshake, a certificate signing request, a card, an envelope — each distinguishable by its first bytes (a TLS 1.3 handshake signature begins with 64 bytes of 0x20, RFC 8446, Section 4.4.3), and an implementation **MUST NOT** sign anything else with it." SEP-0007 leaves this sentence as it is and changes the one before it ("One leaf key does TLS and signatures"); both apply | the existing MUST NOT, which T1 and T2 make true of the handshake |
| `certificates.md:87` | "messages tied to one recipient leaf for its life; no forward secrecy; nothing post-quantum yet (§13.5)" | "messages tied to one recipient leaf for its life; no forward secrecy at the envelope; nothing post-quantum in the envelope yet (§13.5); an edge reads what is not sealed". SEP-0007 changes the same cell; if both are accepted: "messages tied to one recipient leaf for its life; no forward secrecy at the envelope; classical signatures (§13.5); an edge reads what is not sealed" | — |
| `certificates.md:87` (after) | (nothing) | a new row: "**A recording of the wire**, read later with a quantum computer · A hybrid key exchange on every peer link (§2) · what an edge run by someone else terminates; a link whose far end does not keep §2; envelopes recorded behind an edge (§13.5); addresses, timing and sizes; classical authentication". With SEP-0007, "envelopes recorded behind an edge (§13.5)" goes from that list: every envelope is then sealed to a hybrid KEM | T1 to T5 |
| `errors-limits-conformance.md:51` (after) | (nothing) | a new item: "- speaks TLS 1.3 and no earlier version on every peer link, offers `X25519MLKEM768` as a caller, and as an endpoint that terminates TLS itself agrees on a hybrid group whenever the caller offers one (§2);" | T1 to T5 |
| `index.md:21` | "No post-quantum cryptography; §13.5 records the path to it." | "No post-quantum cryptography but a peer link's key exchange (§2); §13.5 records the path for the envelope." SEP-0007 changes the same line for 2.0; if both are accepted: "- No post-quantum signatures: sealing (§13.1) and a peer link's key exchange (§2) are post-quantum; signatures are classical (§13.5)." | — |

`security.md:15` ("TLS between the endpoints" for replay) and `mcp-server.md:3` ("under the mTLS
rules of §2") do not change; the rules they point to now include the version.

### The MUSTs this adds

1. T1, §2: a caller does not complete a handshake on a peer link below TLS 1.3.
2. T2, §2: an endpoint that terminates TLS itself does not either.
3. T3, §2: a caller offers `X25519MLKEM768` and sends its key share in the first ClientHello.
4. T4, §2: an endpoint that terminates TLS itself supports `X25519MLKEM768`.
5. T5, §2: that endpoint does not agree on a classical group when the caller offers a hybrid of
   RFC 10024 that it supports.

The SHOULD for an operator's edge is not a MUST because no rule of this text can reach an edge run by
someone else, and a caller cannot tell an edge from the host.

### Which groups count, and what withholding costs

RFC 10024 (Standards Track, August 2026, read at the RFC Editor on 2026-12-05) defines three groups:
`X25519MLKEM768` (0x11EC), `SecP256r1MLKEM768` (0x11EB) and `SecP384r1MLKEM1024` (0x11ED). Its IANA
"Recommended" column reads Y for the first and N for the other two. All three count for T5. Go 1.26
offers all three by default, in a fixed order with `X25519MLKEM768` first (Go 1.26.6,
`crypto/tls/defaults.go:29-33`); its documentation says "The order of the list is ignored"
(`crypto/tls/common.go:801`). A Go server picks a hybrid group first if one is available
(`handshake_server_tls13.go:201-203`), and a Go client sends a key share only for the first group of
its fixed order, plus that hybrid's classical half as a fallback share when that group is enabled too
(`handshake_client.go:144-159`).

T3 and T4 name `X25519MLKEM768` because it is the group two default Go endpoints agree on in one
round trip, and the only one of the three marked recommended. An endpoint that wanted
`SecP384r1MLKEM1024` would have to withhold both `X25519MLKEM768` and `SecP256r1MLKEM768`: withholding
the first alone lands on `SecP256r1MLKEM768` (measured), because the order is ignored. Withheld on the
server side only, it costs every default Go caller a HelloRetryRequest, two round trips in place of
one (measured, both for `SecP256r1MLKEM768` and for `SecP384r1MLKEM1024`). With the client offering
only `SecP384r1MLKEM1024` among hybrids, its ClientHello was 1,991 bytes against 1,483 and the server's
first flight 2,687 against 2,142 (measured). A rule that no change adds a round trip to a message
between two contacts excludes that preference as a requirement; T4 therefore forbids withholding
`X25519MLKEM768`.

The case for preferring the P-384 hybrid is that its classical half is a larger curve and its
lattice half ML-KEM-1024, the larger parameter set of FIPS 203. Readers of a US government advisory of
1 December 2026 also report that it flags elliptic curves other than P-384 or P-521; that advisory
could not be read at its source (its site answered HTTP 403 on 2026-12-05), and this SEP does not rely
on it.

### Open questions

1. **Refuse a classical agreement.** Should a caller also refuse to send a request on a peer link whose
   agreed group is not a hybrid? It would close the case of an endpoint that ignores T4 and T5, at the
   cost of every endpoint behind an edge that offers no hybrid. Which deployed edges offer one was not
   observed. The proposal: not in 1.x; reconsider with the envelope's generation.
2. **Admit the P-384 hybrid preference.** Should an endpoint that offers `SecP384r1MLKEM1024` and
   withholds `X25519MLKEM768` be conforming, at one extra round trip for every default caller? This
   goes with the choice of the envelope's KEM in SEP-0007: under MLKEM768-X25519 there, the two
   layers match as proposed here; under MLKEM1024-P384 there, someone will ask for the TLS group to
   match. The proposal: no, by the round-trip rule above.
3. **The timing.** 1.1 with this SEP, after 1.0.2 is released, or this SEP inside 1.0.2.
4. **The operator's edge.** SHOULD, as proposed, or a MUST that a hosted implementation would have to
   prove of its edge.
5. **The chain fetch of SEP-0008.** If SEP-0008 is accepted, its fetch is an HTTPS GET from one host to
   another that is neither a call nor an invite landing, so the definition of a peer link above does not
   reach it, although SEP-0008 leaves the recorder of that fetch to this SEP. The proposal: whichever of
   the two lands second adds the fetch to the definition.
6. **A second round trip by choice.** T4 and T5 do not stop an endpoint that supports `X25519MLKEM768`
   from choosing another hybrid when the caller offers both, which costs a caller whose key share is for
   `X25519MLKEM768` a HelloRetryRequest. A Go endpoint does not do so (measured: a server whose list
   names `SecP384r1MLKEM1024` first still agreed on `X25519MLKEM768` in one round trip); other stacks
   were not measured. Should an endpoint be required to agree on the hybrid the caller sent a key share
   for?

## Wire

No member of the card, the envelope or the export moves, and no version number moves:
`X-HDTP-VERSION`, an envelope's `v` and an export's `hdtp_export` stay as they are.

An implementation of this SEP does not interoperate with a peer that speaks only TLS 1.2: the
handshake fails. That is a break at the transport, not in HDTP's own wire, and it is worth it for three
reasons. 1.0 already states TLS 1.3 as what wire privacy relies on (1.0's `security.md:9`), so a peer
at TLS 1.2 does not give what the text says it gives. No hybrid group exists below TLS 1.3. And the
leaf key's handshake signature is distinguishable by its first bytes only under TLS 1.3.

The group rules break nothing. A conforming caller still offers classical groups beside the hybrid,
and a conforming endpoint still agrees on a classical group with a caller that offers no hybrid. Two
conforming implementations always agree on a hybrid group: the caller offers `X25519MLKEM768`, the
endpoint supports it and must not choose a classical group. Default Go 1.26 endpoints already do (measured);
other stacks were not measured.

Costs, against rules 1 and 2 of the speed rule SEP-0007 proposes (no round trip added to a message
between contacts that know each other; at most 4 KB more for a message and its answer):

- **Round trips.** None added. A TLS 1.3 handshake took one round trip where a TLS 1.2 one took two
  (measured). Withholding `X25519MLKEM768` on the server side would add one (above), which T4 forbids;
  choosing another hybrid while supporting it would too, which nothing forbids (open question 6).
- **Bytes.** The hybrid adds 1,232 bytes to the ClientHello (1,483 against 251) and 1,088 to the
  server's first flight, 2,320 bytes per handshake in all (measured, mutual TLS 1.3 with a 614-byte
  Ed25519 chain: 4,437 bytes against 2,117 with `X25519` alone). Two default Go nodes pay this today.
- **Per call.** The node opens a new connection for every call (`callTool` builds a new client and transport,
  `internal/outbound/client.go:308-309` and `:216-228`)
  and resumes none (no `ClientSessionCache`), so it pays a full handshake, and the bytes above, on every
  call. In the node's shape a call took 4.16 round trips with a scratch client and 4.19 with the real
  MCP client library, counting the TCP connect; with a kept transport and one request, 1.03 for every
  call after the first (measured). Keeping connections is
  not part of this SEP; it would pay the handshake once per connection.
- **Processor time** of a hybrid handshake was not measured.
- **Reach.** A browser or client without TLS 1.3 can no longer open an invite landing. How many there
  are was not measured.

## Security

**§14.5, case by case.**

- *The wire, as a carrier or edge.* A carrier that records a peer link now has to break both X25519
  and ML-KEM-768 to read it later. Today two default Go nodes already agree on a hybrid, but by default
  only: a peer at TLS 1.2, or one whose hybrids are switched off, gives the carrier `X25519` alone. It sees no certificate chain on a TLS 1.3 link. An edge that terminates TLS reads what
  it read before; this SEP gives it nothing and takes nothing from it. The row's "what remains" says so
  (table above).
- *A recording of the wire, read later with a quantum computer* (new row). Stopped on every peer link
  that ends at a conforming host. Not stopped: where an edge run by someone else ends TLS, where the far
  end does not keep §2, for envelopes recorded behind an edge (their KEM is classical, §13.5), for
  metadata, and for anything stored.
- *A leaf key, from a host.* Unchanged. The TLS key exchange is ephemeral under TLS 1.3 as under ECDHE
  in TLS 1.2, so a stolen leaf key opens recorded envelopes, never recorded TLS.
- *An unlocked wallet, driven by a page.* The row relies on "the leaf key signs nothing but its four
  structures (§13.5)". Under TLS 1.3 the handshake structure has a fixed prefix of 64 bytes of 0x20;
  under TLS 1.2 its first 32 bytes were the connecting party's choice. This SEP makes the row's premise
  true of the handshake.
- *The root, the current host, a former host's leaf, the sign-up page, a CSR, a certificate read two
  ways, a card altered in transit, a forged `certificate_renewed`, a hostile address, free roots, a
  planted row.* Unchanged.

**§11.** The wire privacy row stops claiming more than a rule requires. The harvest row gains a
mechanism and keeps its residual for the envelope.

**§13.5.** "No forward secrecy" is about the envelope and stays. "Post-quantum: not provided" becomes
true of the envelope only. "Metadata is not nothing" stays: the ClientHello, which carries the server
name, is sent before any key is agreed, and addresses, timing and sizes are visible on every link.

**What this SEP does not promise.**

- Post-quantum authentication. The leaf's TLS signature is Ed25519 or ECDSA P-256 (`identity.md:16`).
  An attacker who can break it at the time of a call can stand in the middle of that call. A hybrid
  key exchange stops a recorder, not an active attacker with the computer in hand.
- Anything behind an edge it does not run. A hosted implementation's edge was not observed.
- The export a person downloads, which "is **not encrypted**" (§9.2, `hosting.md:72`), and anything else
  either end stores.
- The owner's own interface and any other surface that is not a peer link.
- Forward secrecy at the envelope layer.

**Intrusion scenarios.** These live at the TLS layer, so they cannot be written in
`vectors/intrude.mjs`, which calls the seed's receiver in process with no TLS stack (its `scenario`
helper, `vectors/intrude.mjs:55`). They are written for an implementation's harness and for a
conformance battery run against a deployed endpoint. Each forged input is forged when the handshake is
built, never patched afterwards. The caller's identity is a new root every run. A run that never
reaches the TLS layer (no TCP connection) reports `UNREACHED` and fails; it is not a finding.

1. *A caller capped at TLS 1.2*, its ClientHello built by a client configured with a maximum of
   TLS 1.2. The endpoint refuses the handshake and records nothing of the caller. Holds T2.
2. *An endpoint capped at TLS 1.2*, configured so before it listens. A conforming caller refuses the
   handshake and no request byte leaves it. Holds T1.
3. *A middlebox that removes the hybrid groups*: it rewrites the caller's ClientHello in transit,
   before the endpoint's CertificateVerify signs the transcript, deleting the three hybrids from
   `supported_groups` and `key_share`. The endpoint signs a transcript the caller never sent, and the
   caller refuses the handshake. Holds the downgrade protection T3 relies on.
4. *An endpoint that withholds `X25519MLKEM768`*, configured so before it listens. A caller that offers
   `X25519MLKEM768` and classical groups, with a key share for `X25519MLKEM768` (and its X25519 fallback
   share) and no other, records the group and round trips: anything but `X25519MLKEM768` in one round
   trip is reported as a breach of T4.
5. *An endpoint that offers no hybrid*, configured so. A caller that offers only the three hybrids
   gets a failed handshake, reported as a breach of T4.
6. *A caller whose key share is classical*: its ClientHello, built so, offers `X25519MLKEM768` and
   `X25519` and carries a key share for `X25519` alone. A conforming endpoint answers with a
   HelloRetryRequest for `X25519MLKEM768` (a Go server sorts hybrids ahead of the group it holds a share
   for, `handshake_server_tls13.go:225-231`; read, not run); agreeing on `X25519` is reported as a
   breach of T5.
7. *The control, which must get through, and runs last*: a caller with a new root, TLS 1.3 only,
   offering `X25519MLKEM768` and nothing else, completes in one round trip, reads `X25519MLKEM768` as
   the group, and then calls `tools/list` on that connection and gets an answer. A receiver that
   refuses every connection fails this one.

Against the endpoint under test, scenarios 1, 4, 5, 6 and 7 apply; 2 and 3 test a caller.

## Alternatives

- **Offer and prefer, in 2.0, as a SHOULD.** Go's default already offers and prefers a hybrid
  (measured), so the sentence would change no implementation and could not be checked. It would leave
  unsealed content exposed through all of 1.x, and it is not a wire change, so it has no reason to wait
  for a new generation.
- **Keep TLS 1.2 and add the hybrids.** Not possible: the hybrid groups are TLS 1.3 only, and a TLS 1.2
  side restricted to them fails to handshake (measured; Go 1.26.6, `crypto/tls/common.go:1282-1284`).
- **Require `SecP384r1MLKEM1024`.** It costs a HelloRetryRequest with every default Go caller when the
  endpoint withholds the others, and 508 more bytes in the ClientHello and 545 in the server's flight
  (computed from the measured flights above). Open question 2.
- **Refuse classical agreements outright.** Open question 1.
- **Rely on sealing.** In 1.x sealing is a card's choice (§13.4), and a card that says `none` forbids it.
  SEP-0007 seals every call, but only from 2.0. Even with every call sealed, the chains,
  `certificate_renewed`, `tools/list`, invite landings and, if SEP-0008 is accepted, its chain fetch
  ride on TLS alone.
- **Leave the minimum to each implementation.** That is today's state: the text claims TLS 1.3, the
  reference implementation accepts TLS 1.2, and one environment variable removes the hybrids.

## As the 2.0 draft takes it

The compiled 2.0 draft (branch `hdtp-2.0`, `docs/2.0-compile-notes.md`) takes this SEP as section 2,
with one change: the hybrid group is a MUST where the implementation controls TLS and a SHOULD where a
server runtime hides the choice (choice 18). Endpoints use an ordinary web certificate; no certificate
of the HDTP chain is presented in TLS (choice 3).

## Evidence

**Measurements.** Measured on 2026-12-05 with Go 1.26.6 (standard library only) on loopback, on Linux.
A `crypto/tls` client and server in one Go program, each configured as one row of the table
in Motivation, completed a handshake; each side's `ConnectionState` gave the version and the group, and
the bytes and flights were counted on the client's socket. A HelloRetryRequest shows as a 99-byte
server flight and a second ClientHello. The mutual-TLS byte counts used a node-shaped pair: the client
verifies with a custom callback and always sends its certificate, the server requests any client
certificate, both present the same two-certificate Ed25519 chain of 614 bytes, and the counts were
taken with the default groups and with `X25519` alone. The call-time figures came from a scratch client
calling a local TLS 1.3 server with mutual authentication over HTTP/1.1 through an in-process proxy that
added 20 ms each way, with the TCP connect counted as one round trip, twenty calls per shape: a new transport and two requests per call, as the node
does, and a kept transport with one request; and the go-sdk v1.8.0 client used as the node uses it, ten
calls. The node's `go.mod` names Go 1.26.6 with toolchain go1.26.9 (`go.mod:3`, `:5`); the defaults
were read in Go 1.26.6's source and not re-read for 1.26.9.

Not measured: a non-Go peer (Node's TLS, rustls, a browser), any deployed edge, a Workers runtime, a
TLS 1.3-only Go endpoint against a TLS 1.2 client (scenario 1 has not been run), the processor time of
a handshake, and any network other than loopback.

**Vectors.** None. Appendix B holds no TLS, and this SEP moves nothing it holds.

**The MUST registry.** hdtp-identity's `PROOFS.md` lists every normative sentence with what holds it.
hdtp-identity's library has no TLS (its CLI's live intrusion run dials an endpoint as a test tool, not
as a peer, and sets neither a version nor a group), so T1 to T5 are held by a node, naming its tests in the
`gateway:` form the registry already uses. Proposed names: `TestAPeerLinkRefusesTLS12` (T1, T2, as
scenarios 1 and 2), `TestAPeerLinkAgreesOnAHybridGroup` (T3, T4, T5, as scenarios 4 to 7, asserting
`ConnectionState.CurveID` on both sides), and `TestTheProbeSeesWhatACallerSees` for the reachability
probe. Each is shown red first: with `MinVersion` back at TLS 1.2, with `CurvePreferences` set to
`X25519`, and under `GODEBUG=tlsmlkem=0`. Under that setting the default list carries no hybrid, and an
explicit `CurvePreferences` only filters the default list (Go 1.26.6, `crypto/tls/common.go:1270-1286`,
`defaults.go:21-35`), so the implementation cannot configure the hybrids back; a test of the agreed
group is what catches it.

**Implementations.**

| Holder | Change | State |
|---|---|---|
| the node, peer links | `MinVersion: tls.VersionTLS13` at `internal/public/listener.go:322`, `internal/outbound/client.go:164`, `internal/cli/contactinit.go:223`, `internal/ingress/acme.go:95` and `internal/ingress/terminate.go:131`; the comments that say TLS 1.2 (`listener.go:316`, `client.go:211`, `acme.go:92`) change with them | to do |
| the node, groups | no `CurvePreferences` (Go's default satisfies T3 to T5); the two tests above; a refusal to start, or a loud warning, when `GODEBUG` removes the hybrids, is an implementation's choice | to do |
| the node, reachability probe | `internal/tunnel/probe.go:145` and its comment (`probe.go:127`) follow T1, so the probe never reports reachable an endpoint that conforming callers refuse | to do |
| the node, other surfaces | `internalui/server.go:373`, `cli/healthcheck.go:79`, `cli/ingresscmd.go:404`, `ingress/pairing.go:198`: not peer links; not required by this SEP | none |
| a hosted implementation | its own calls out, as a caller (T1, T3); its edge, as open question 4 | not observed |
| the seed | none: it holds no TLS | — |
