# SEP-0008: The current chain for whoever names the root

| | |
|---|---|
| Status | Accepted (by the owner, 2026-12-27) |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-05 |
| Target | 2.0.0; additive, so it could ship in a 1.x release first |

## Summary

An endpoint answers an HTTPS `GET` of its endpoint URL followed by `/chain/` and a root's
fingerprint with that identity's current chain at this endpoint: the chain `certificate_renewed`
already hands to whoever names a former key (§14.4), and nothing else. Every other request at that
path gets one refusal, and every request spends the source address's budget of §12. A host fetches
in one case only: it is about to seal a call to an identity and holds no leaf for it that it can seal
to (§13.1). It fetches once for that call, from its own machine, never through a web browser, under the
address guard of §3, with no credential, a byte cap and a timeout of its own. It judges the answer by
§14.2 and §14.3, as it judges a chain in `certificate_renewed`, and a failed fetch never un-pins. Import
step 5 (§9.2) uses the fetch for a contact for which the importer holds no leaf it can seal to. The route is not a
tool and changes no tier.

## Motivation

**A contact the importer holds no leaf for is lost today.** An export's `leaf` and `root_cert` columns
are optional (`hosting.md:111`), and a row's leaf is pinned only when `[leaf, root_cert]` validates at
the row's endpoint (`hosting.md:172`). Step 5 of the import then reads:

> Once that leaf is installed, the host **MUST** call `update_contact` at every imported contact that is
> not blocked and whose leaf it holds (step 2), since a contact whose leaf it does not hold cannot be
> sealed to, and **MUST** report every other contact that is not blocked as unreached, without retrying
> it; that contact stays pinned by its root.

(`hosting.md:175`.) The person keeps the root and the endpoint of every such contact and cannot reach
any of them. The only way back §5.3 names is a human one: the contact "needs the card again over a human
channel" (`adding-contacts.md:96`).

**At a new generation that seals with a key of its own, every existing contact is lost the same way.**
SEP-0007 (a sealing key of its own, proposed beside this one) carries the sealing key in a leaf
extension. A pin made under 1.0 holds a leaf without one. Today a sender may seal its first call to the
leaf key of the card it holds, even one whose leaf has expired, as a bootstrap (`contact-cards.md:25`),
and learns the current leaf from the answer or from `certificate_renewed`. Under SEP-0007 a 1.0 leaf
takes no suite, so no envelope can be sealed to it, and `certificate_renewed` answers only an envelope
(§13.3, step 3). Without a fetch, no host can
reach any contact it pinned before the cut until each contact re-shares a card.

**It cannot be a tool.** Every path to a tool is closed to a caller in this position:

- An unsealed `tools/call` with no identity is refused before any tool is looked up: "a call carrying
  no usable identity proof where one is needed fails `identity_required` first" (`sealed-envelopes.md:70`).
  The node does this in its plaintext gate (hdtp-gateway 3324f09, `internal/public/identify.go:216-224`),
  and its pool answers an anonymous call to a tool outside the guest view the same way, before the
  tool's absence is told (`internal/public/servers.go:367-374`).
- Behind an edge that terminates TLS no client certificate arrives, so no unsealed caller is identified
  there, and such an endpoint requires sealed calls (§10, `deployment.md:21`; §12's checklist,
  `errors-limits-conformance.md:51`). A caller with no key to seal to has no call it can make.
- A node presents its chain on every outbound connection once it holds a leaf
  (`internal/node/outbound.go:116-121`). At an endpoint that pins it, it calls at the contact tier,
  where the guest tier's tools are not offered (§6.1, `mcp-server.md:16-20`). A guest-tier tool would
  also change what the guest tier sees, which is `redeem_invite` and `request_contact`
  (`mcp-server.md:16`), beside `sealed_call`, which every tier lists (§13.2).
- `get_card`, the contact-tier tool that answers with the chain, also answers with the card, which
  carries the person's name and whatever else they put in it, a telephone number and an email address
  in §3's example (`contact-cards.md:8-10`).

A plain HTTPS `GET` has none of these problems. Its precedent is `certificate_renewed`, which already
answers the same chain in plaintext to anyone who names a key the endpoint once held (§14.4,
`certificates.md:73`), and the invite landing, which answers a chain over a plain `GET` with one
indistinguishable not-found for every failure (`invites.md:22`).

## Specification changes

Sections touched: §14.3, §14.4 and §14.5 (`certificates.md`), §2 (`identity.md`), §3
(`contact-cards.md`), §9.2 (`hosting.md`), §12 (`errors-limits-conformance.md`), and the non-goals in
`index.md`. §6 (`mcp-server.md`) and §13 (`sealed-envelopes.md`) do not change: the fetch is not a tool,
and no envelope changes.

| File:line | As it reads | As it will read | The MUST it holds |
|---|---|---|---|
| `certificates.md:3` | "Everything a verifier needs is in the chain it is handed; nothing is fetched, and there is no directory." | "Everything a verifier needs is in the chain it is handed. A host fetches a chain in one case only, from the identity's own endpoint and by its root's fingerprint (§14.4); there is no directory." | none; prose that names the MUSTs of §14.4 |
| `certificates.md:65` | "… and deliberately so: nothing here asks a verifier to go looking." | "… and deliberately so: nothing here asks a verifier to go looking, except a host about to seal a call to an identity for which it holds no leaf it can seal to, which fetches the current chain once for that call (§14.4)." | none; prose |
| `certificates.md:69` | "A host **MUST NOT** treat an unanswered or failed refresh as a reason to refuse a contact or to un-pin one:" | "A host **MUST NOT** treat an unanswered or failed refresh, or a failed chain fetch (§14.4), as a reason to refuse a contact or to un-pin one:" | the existing MUST NOT of the refresh paragraph, widened in place to a failed fetch. SEP-0009 changes another sentence of this paragraph (the card the refresh reads); both apply |
| `certificates.md:71` | "### 14.4 \`certificate_renewed\`" | "### 14.4 \`certificate_renewed\` and the current chain" | none; the number does not move |
| `certificates.md:73` | (the paragraph ends) "… so that on a provider serving many identities from one origin no identity's key answers at another's path." | unchanged, followed by the four paragraphs below. SEP-0010 changes another sentence of this paragraph (an activation is followed) and amends the paragraphs below for a replaced root; both apply | MUSTs 1 to 8 below |
| `certificates.md:90` | "**A forged or replayed \`certificate_renewed\`** \| Validation to the caller's own pin, the newest-leaf rule, the dialed address, one follow per call (§14.4) \| nothing" | "**A forged or replayed \`certificate_renewed\`, or a forged answer to a chain fetch** \| Validation to the caller's own pin or to the root it named, the newest-leaf rule, the dialed or fetched address, one follow or one fetch per call (§14.4) \| nothing" | MUSTs 5 and 8 |
| `certificates.md:91` | "The address guard at intake and before every dial (§3, §14.2)" | "The address guard at intake, before every dial and before every chain fetch, with no redirect followed (§3, §14.2, §14.4)" | MUST 6 |
| after `certificates.md:92` | (no row) | "**A list of fingerprints**, asked one by one at an endpoint \| The fetch answers only for an identity served at the endpoint asked, and only at that identity's own endpoint; every other request gets one refusal; the source budget (§12, §14.4) \| that a root is served at the address its own cards and leaves already name" | MUSTs 2 and 3 |
| `identity.md:18` | "… in the \`redeem_invite\` and \`get_card\` results, and on the invite landing (§4)." | "… in the \`redeem_invite\` and \`get_card\` results, on the invite landing (§4), and in answer to a fetch at the identity's endpoint by its root's fingerprint (§14.4)." SEP-0009 rewrites the next sentence of this line ("A card carries the leaf alone (§3); …"); both apply | none; prose |
| `contact-cards.md:25` | (the paragraph ends) "… and expects either a result carrying the current chain or \`certificate_renewed\` (§14.4)." | unchanged, followed by: "A sender that holds no leaf it can seal to for the card's identity (§13.1) fetches the current chain from the card's endpoint (§14.4) and seals to its leaf instead." Two other SEPs change this paragraph. SEP-0007 rewords the sentence before this one (the bootstrap seals to "the sealing key of the leaf of a card"); if both are accepted without SEP-0009, the paragraph ends with SEP-0007's sentence and then this one. SEP-0009 replaces the whole paragraph, this sentence included, and names the fetch itself; if it is accepted, its paragraph stands | MUST 5 |
| `hosting.md:175` | step 5, quoted in full under Motivation | the step 5 given below | the three MUST sentences of step 5, rewritten in place, in the same number and order |
| `errors-limits-conformance.md:36` | "\| \`guest_source_calls_per_hour\` \| the budget of a source address alone \| 60 \|" | "\| \`guest_source_calls_per_hour\` \| the budget of a source address alone, which small-form envelopes answered \`chain_required\` and chain fetches (§14.4) spend \| 60 \|" | MUST 3 |
| `errors-limits-conformance.md:45` | "**Source address:** a small-form envelope answered \`chain_required\` counts against the budget of its source address alone, … a source over budget is answered \`rate_limited\` before anything is opened." | "**Source address:** a small-form envelope answered \`chain_required\`, and every request at the chain path (§14.4), counts against the budget of its source address alone, … a source over budget is answered \`rate_limited\` before anything is opened, and \`429\` with \`Retry-After\` before a fetch's fingerprint is read." | MUST 3 |
| `errors-limits-conformance.md:69` | "holds a superseded leaf's key until its \`notAfter\` and answers a former key with \`certificate_renewed\` (§14.4);" | "holds a superseded leaf's key until its \`notAfter\`, answers a former key with \`certificate_renewed\`, and answers a fetch of its current chain by root fingerprint (§14.4);" and a new item after it: "fetches a chain only as §14.4 allows: from the host, under the address guard, with no credential, a byte cap and a timeout of its own;" | MUSTs 1 to 8 (a checklist item states no MUST of its own) |
| `index.md:18` | "No directory: a bare fingerprint resolves to nothing, and every relationship starts from a card or an invite." | "No directory: a bare fingerprint resolves to nothing, and every relationship starts from a card or an invite. A root's fingerprint, asked at the endpoint that serves it, resolves to that identity's current chain there and to nothing else (§14.4)." | none; a non-goal narrowed |

### The new text of §14.4

After the existing paragraph:

> **The current chain, fetched.** The same chain is answered to whoever names the identity's root at its
> endpoint, by an HTTPS `GET` of the endpoint followed by `/chain/` and the root's fingerprint in the one
> spelling of §2: for the endpoint `https://agent.alina.example/mcp`, the URL
> `https://agent.alina.example/mcp/chain/sha256:…`. An endpoint **MUST** answer such a request, when the
> fingerprint is the root of an identity it serves at that endpoint, with status `200`,
> `Content-Type: application/hdtp-chain+json`, `Cache-Control: no-store`, and a body of exactly
> `{"chain": [leaf, root]}`: the identity's current chain at this endpoint, the one `certificate_renewed`
> carries, and nothing else. An endpoint **MUST** answer every other request at a path under its
> `/chain/` with one refusal, status `404` and an empty body, the same in every case: a fingerprint it
> does not serve, one it serves at another endpoint, one not in the spelling of §2, an identity that has
> left, a method other than `GET`. An endpoint **MUST** count each request at that path against the
> budget of its source address (§12) before it reads the fingerprint, and **MUST** answer a source over
> budget with status `429` and `Retry-After` in whole seconds, at least 1. An endpoint **MUST NOT**
> require a client certificate on this route, and answers it the same whether or not one was presented;
> it **MUST NOT** answer it with `Access-Control-Allow-Origin`. (A TLS server asks for a client
> certificate in the handshake, before it sees the path, so an endpoint that asks for one on every
> connection may go on asking; what keeps the fetch anonymous is that the fetcher presents none.)
> The route is not a tool: `tools/list` does not name it, and it changes no tier (§6.1).
>
> **When a host fetches.** A host **MUST** fetch an identity's chain only when it is about to seal a call
> to that identity and holds no leaf for it that it can seal to: no leaf for which §13.1 gives it a
> suite. That is so when it holds no leaf at all, as for a contact imported without one (§9.2), or
> when §13.1 gives no suite for the leaf it holds. It
> **MUST NOT** fetch more than once for one call. A responder never needs to: the request it answers
> carries the caller's chain, or names a leaf the responder holds, or is answered `chain_required`
> (§13.2).
>
> **How a host fetches.** The fetch **MUST** be made by the host that is about to seal, and never by
> opening the address in a web browser: an application that reads a card on a person's device hands the
> root and the endpoint to that host, so that nothing reaches the endpoint from the person's device. Before
> it dials, the host **MUST** apply the address guard of §3 to the endpoint's host, dial only an address
> that passed it, and follow no redirect. The fetch **MUST NOT** carry a credential: no client
> certificate, no cookie, no `Authorization`. The host **MUST** bound the whole fetch, from the connection
> to the last byte, by a timeout of its own, separate from the timeout of the call it serves and
> **RECOMMENDED** at five seconds, and **MUST** stop reading at four times the certificate bound of §12,
> counted in bytes read; a longer answer is a failed fetch.
>
> **What a host does with the answer.** The host **MUST** read the body as an object of exactly one
> member, `chain`, an array of exactly two strings in canonical base64url, and **MUST** validate it by
> §14.2 against the root it named and the endpoint it fetched from; it then takes the leaf by §14.3, as a
> caller takes the chain in `certificate_renewed`. An older chain, a chain to another root, a chain naming
> another address, and any other answer are a failed fetch, and a chain with the pinned leaf's
> `notBefore` and other bytes is refused (§14.3). A fetched chain is never a new address (§5.3): an
> address changes only by the identity's own call from there. The host then seals the call to the leaf it
> holds, if it can seal to that leaf; otherwise the call fails as it would have
> without the fetch. A failed fetch changes nothing: the pin stands (§14.3).

The trigger is written against §13.1 so that it reads the same in either generation: under 1.0, a
host can seal to a leaf whose key takes a suite it implements; under SEP-0007, to a leaf that carries
a sealing key, which no 1.0 leaf does.

### The new step 5 of the import (§9.2)

> 5. Once that leaf is installed, the host **MUST** call `update_contact` at every imported contact that
>    is not blocked, first fetching the chain of a contact for which it holds no leaf it can seal to
>    (§14.4), and **MUST** report as unreached, without retrying it,
>    every contact that is not blocked and that it still cannot seal to after that fetch; that contact
>    stays pinned by its root. A contact that pins the identity takes the new address by §5.3. A contact
>    that refuses the call — `update_contact` is a contact-tier tool, and that contact does not hold the
>    identity as one — **MUST** then be sent `request_contact`, which that contact decides under its own
>    policy. An importer **MUST NOT** call a removed thread's root, and does not report it unreached.

The step keeps its three sentences that state a requirement, in the same order, so the record's
identifiers of the sentences after it in §9.2 (§12, The record) do not move. The fetches of step 5 are
not a sweep: each is part of an `update_contact` the step already requires, one contact at a time.

### The MUSTs this adds

1. §14.4: an endpoint answers a fetch that names the root of an identity it serves there with exactly
   that identity's current chain, `200`, the media type and `Cache-Control: no-store`.
2. §14.4: every other request at the chain path gets one refusal, `404` with an empty body.
3. §14.4: each request spends the source address's budget before the fingerprint is read; over budget is
   `429` with `Retry-After`.
4. §14.4: the route requires no client certificate and sends no `Access-Control-Allow-Origin`.
5. §14.4: a host fetches only when it is about to seal and holds no leaf it can seal to, and at most
   once for one call.
6. §14.4: the host fetches, never a web browser; the address guard of §3 before the dial, only a vetted
   address dialed, no redirect followed.
7. §14.4: no credential on the fetch; a timeout of its own; reading stops at four times the certificate
   bound.
8. §14.4: the answer is read as a closed object and validated by §14.2 against the named root and the
   fetched endpoint, then taken by §14.3.

Changed in place: the refresh MUST NOT of §14.3 (a failed fetch never un-pins) and the three MUST
sentences of §9.2's step 5. The table above maps each changed sentence to these numbers.

### The cap and the timeout

The cap is four times §12's certificate bound, "A certificate is at most 4 KiB"
(`errors-limits-conformance.md:38`): 16,384 bytes (computed). Under today's bound the largest answer is
two certificates of 4,096 bytes, 5,462 base64url characters each, in 17 bytes of JSON: 10,941 bytes
(computed). A cap derived from the bound moves with it. That matters for SEP-0010 (a root names its
successor): a chain under an SLH-DSA-SHA2-128s root is 17,652 to 18,162 bytes of DER, 23,536 to 24,216
base64url characters (computed by building the DER with a placeholder signature of FIPS 205's 7,856
bytes), so that SEP raises the certificate bound to 16 KiB, and this cap rises with it, to 64 KiB.

The node's outbound client gives every request 30 seconds (hdtp-gateway 3324f09,
`internal/outbound/client.go:214`, set at `:222`). A fetch that inherited it could hold a call for 30
seconds before the call itself began. Five seconds is proposed because the fetch is one connection and
one `GET`; it is a recommendation, not a measured bound.

### Later triggers

Later proposals may add triggers to "only when" above, each by amending it.

### Open questions

1. **The path.** Proposed: under the endpoint, because a provider serving many identities tells them
   apart by path (§14.4) and the node serves each account at its own path (hdtp-gateway 3324f09,
   `internal/public/listener.go:124-129`). The other forms are a query parameter on the endpoint, or a
   fixed path at the origin as the node serves invites (`/i/{token}`, `listener.go:140`).
2. **The budget.** Proposed: the source address's existing bucket (`guest_source_calls_per_hour`, 60 an
   hour by default), shared with small-form envelopes answered `chain_required`. The other choice is a
   `limits` member of its own.
3. **The timeout.** A recommendation of five seconds, or a fixed upper bound as a MUST.
4. **The release.** In a 1.x release ahead of 2.0.0, where it already repairs import step 5, or in
   2.0.0 only.
5. **`Cache-Control: no-store` and no `Access-Control-Allow-Origin`.** Proposed so that no cache holds an
   old chain or a record of who asked, and so that no script on a web page reads the answer. Neither is
   needed for interoperation, and either could be dropped.
6. **The media type.** `application/hdtp-chain+json`, after the invite's `application/hdtp-invite+json`
   (`invites.md:22`), or `application/json`.

### What a fetch costs

Held to rules 1 and 4 of the speed rule SEP-0007 proposes for this generation: no round trip added to a
message between two contacts that know each other, and a new contact costs at most one fetch, under a
timeout of its own. Rule 4 holds for a contact whose current leaf the host can seal to; for one that has
not yet renewed to such a leaf it does not, as "Repeats" below says.

- **When.** Once for each contact whose pin holds no leaf the host can seal to: after an import, once
  for each contact pinned under 1.0 after the cut, and, with SEP-0009, once for a contact made from a
  card passed by hand. After that the pin holds a leaf the host can seal to,
  and later renewals arrive as they do today, in the first envelope after a renewal or in
  `certificate_renewed` (§14.3). A message between contacts that know each other pays nothing.
- **Bytes.** Today's chain of `leaf_a` and `root_a` is 754 bytes of DER, 1,006 base64url characters
  (measured), so the answer is 1,023 bytes (computed). With a 2.0 leaf carrying an X-Wing key (1,697
  bytes, measured) the answer is 2,692 bytes; with an MLKEM1024-P384 key (2,146 bytes, measured), 3,291
  bytes (both computed, with `root_a`'s 309 bytes). Those leaves carry the key as an OCTET STRING in the
  extension; a SubjectPublicKeyInfo-shaped extension, also measured, is 17 bytes longer.
- **Round trips.** On a node today every call builds a new HTTP client and transport
  (`internal/outbound/client.go:216-228`, called for each call at `:309`), so it opens a new connection.
  In a test client of that shape, with the TCP connect emulated as one round trip, a new connection with
  one request measured 3.13 round trips (median, 125.0 ms at a 40 ms round trip); a call as the node
  makes it today, a new connection with two requests, measured 4.16, and 4.19 through the real MCP SDK.
  A `GET` was not measured; every shape measured sent a request body.
- **Repeats.** A host that fetches for a contact which has not yet renewed to a leaf it can seal to gets
  the same chain back, and the call fails. It fetches again only at its next call to that contact, once,
  so such a contact costs one fetch per attempted call until it renews, and the endpoint's source budget
  bounds the rest.

## Wire

No version moves: not `X-HDTP-VERSION`, not an envelope's `v`, not an export's `hdtp_export`. The fetch
is a new HTTP route beside the MCP server, and no existing message changes.

A host that implements this SEP and meets an endpoint that does not gets a `404` (the node's listener
answers any other path with its mux's 404, `internal/public/listener.go:122-125`). That is a failed fetch,
and the call fails as it fails today: in import step 5, the contact is reported unreached, which is what
1.0 does. An endpoint that implements this SEP and is never asked changes nothing.

At 2.0.0 the route is required. A 2.0 host can reach a contact it pinned under 1.0 only through the
fetch, so §12's checklist names it. The generation itself is carried by SEP-0007, not by this SEP.

## Security

The answer is a chain, and a chain proves nothing until it validates (§14.4: "The answer proves nothing
by itself; only the chain's validation does"). The fetch adds no new trust: a fetched chain is judged
against the root the host named and the endpoint it dialed, by the same rules as a chain in
`certificate_renewed`, and it can never move an address.

What changes for the cases of §14.5:

- **The root.** Unchanged. A root holder can issue a leaf for any endpoint, but the fetch dials the
  endpoint the host pinned or the card names, and a chain naming another address is discarded.
- **A leaf key, from a host.** Holding a leaf key does not answer a `GET` at the endpoint; serving the
  endpoint does. A thief who holds a stolen leaf and also serves at the identity's address could answer
  with the stolen chain. Against a pin it is older or equal and changes nothing. A host with no leaf for
  that contact (an import row without one) would take it, as it would take the same leaf from an
  export row today. This is §14.5's second row and is not new.
- **The current host, rogue.** It can answer the identity's current chain, which is what it is asked
  for, or refuse. A refusal is a failed fetch, and the pin stands.
- **A former host's leaf.** A former host that still serves the old address, against §9's duty to
  delete, can answer a host whose pin still names that address with the superseded but valid leaf. Against
  a pin it is older and is discarded. A host with no leaf there seals one call to it, and the former host
  reads that call. This is the residual of the fourth row, "contacts the new host never reached, until
  the leaf expires". SEP-0009's `notBefore` floor narrows it for a card.
- **The wire, as a carrier or edge.** The fetch is under TLS only and is not sealed. An edge that
  terminates TLS in front of the endpoint sees the root fingerprint in the path, the time, the source
  address, and the chain answered. The chain holds the endpoint, the validity dates, the two public keys
  and both `commonName`s, and the root's `commonName` is the name the person chose (`certificates.md:18`).
  The source is the fetching host, never the person's device, and the fetch carries no credential, so the
  endpoint and its edge learn which host asked, not which identity. On a host that serves one person the
  host's address can stand for that person. The same edge already sees every `certificate_renewed`
  answer in plaintext. What it learns is who asked about whom, and when; content is not involved.
  Under TLS 1.2 no hybrid group is negotiated (two Go 1.26 endpoints agreed on X25519 when both, or the
  server alone, were capped at TLS 1.2, measured), so a recorder who later breaks the key exchange learns the same. SEP-0011
  (the transport) is where that is addressed; its definition of a peer link does not yet include this
  fetch (its open question 5).
- **A forged or replayed `certificate_renewed`.** Widened to a forged answer to a fetch, with the same
  stops: validation to the root named, the newest-leaf rule, the fetched address, one fetch per call.
- **A card naming a hostile, internal or borrowed address.** The fetch is a request from a host to an
  address read from a card or an export. The address guard of §3 runs before the dial, the dial goes to
  the vetted address, no redirect is followed, reading stops at the cap, and the timeout is the fetch's
  own. The node's media fetch, made only when a person asks for it, already has this shape: resolve, vet every address, pin the
  dial, refuse redirects, cap the read (`internal/messaging/media.go:299-357`). A hostile endpoint learns
  that some host asked; it learns no identity.
- **Free roots, or guessed fingerprints.** A fetch writes no state at the endpoint beyond the source
  budget it spends, and costs a lookup.
  It spends the source budget before the fingerprint is read. A guessed fingerprint gets the same `404`
  as a malformed one.
- **A planted row, in an export.** A planted row without a leaf now makes the importing host send one
  `GET` to the row's endpoint and, if a chain of the row's root comes back, one `update_contact`, which
  tells that endpoint the person's new address. A planted row with a leaf that validates gets the same
  call today. The row's endpoint has passed the address guard at validation (`hosting.md:104`), and the
  person saw the row before anything was written (step 1).
- **The other rows** (the sign-up page, a CSR, a certificate read two ways, a card altered in transit, an
  unlocked wallet) are unchanged: the fetch adds no parser, no signer and no wallet action.

What it does not change: a fetched chain is as strong as the root's signature on it. A forger of that
signature can answer a fetch with a leaf of its own, as it can answer `certificate_renewed` today.

### Intrusion scenarios

A new category of `vectors/intrude.mjs`, `fetch`. Every forged chain is built with the forger's key, or
with the victim root's fields and then signed by another key, before it is served. None is a genuine
chain with bytes changed after signing, which would be refused for its broken signature alone and would
test nothing else. Mallory's identity is new on every run.

The fetching host, holding Alina pinned at her endpoint, or an import row with her root and no leaf:

1. Mallory's root certifies a leaf naming Alina's endpoint, served as the answer: refused, §14.2 rule 2.
2. A leaf whose `authorityKeyIdentifier` is Alina's root's, signed by Mallory's key: refused, rule 3.
3. A leaf Alina's own root issued for another address, served at her endpoint: discarded by rule 5; the
   pin and its endpoint unchanged, and no new address recorded.
4. Alina's superseded chain, older than the pin, as a former host would serve it: discarded; the pin
   unchanged.
5. Alina's chain with the pinned leaf's `notBefore` and other bytes: refused (§14.3).
6. A valid chain with a second member, `card`, beside `chain`: a failed fetch.
7. Three certificates in `chain`: a failed fetch.
8. A valid chain padded past the cap: a failed fetch, nothing parsed.
9. A `404`, and an answer that never comes: a failed fetch; the contact kept and its pin unchanged.

The endpoint, a shared host serving Alina at `/alina` and Mallory at `/mallory` (the seed's sibling
nodes):

10. Alina's fingerprint asked at Mallory's path: the `404`, byte-equal to the answer for an unknown
    fingerprint.
11. A guessed fingerprint: the same `404`.
12. Alina's fingerprint with a last character outside `AEIMQUYcgkosw048` (`identity.md:9`): the same
    `404`.

The control, which must get through and runs last because it changes the pin: Alina renews with a fresh
key; a host that holds her earlier pin and no leaf it can seal to fetches once at her pinned endpoint,
takes the newer chain, and seals a call that Alina's node opens.

## Alternatives

- **A tool at the guest tier.** Unreachable for the caller who needs it (Motivation), and it changes the
  guest tier's two tools.
- **`get_card`, unsealed.** Refused `identity_required` behind an edge, or `seal_required` at an endpoint
  that requires sealing; and it answers the card, which carries the person's name and contact details.
- **Everyone exchanges cards again at the cut.** This works today (`adding-contacts.md:96`), and it asks
  every person to re-share with every contact. It is the cost this SEP avoids.
- **A fetch at every renewal, or on a schedule.** §14.3 delivers a renewal "on use, and needs no poll",
  and a host refreshes only the contact its owner names (`certificates.md:65`, `:69`). The fetch is tied to
  one call to one identity for the same reason.
- **A fetch that identifies the fetcher** with its client certificate. It would tell the endpoint which
  identity looks up whom, and buys nothing: the answer is the same for anyone who names the root.
- **A sealed fetch.** There is no key to seal to; that is the case the fetch exists for. The answer is
  authenticated by the root's signature, not by the channel.
- **The chain at a third party's address, or on mirrors.** A hash keeps copies honest, and their operator
  sees who looks up whom: a directory in all but name.
- **`certificate_renewed` alone, as today.** It answers only an envelope sealed to a former key, and at
  the cut the sender holds no key that takes the suite.

## As the 2.0 draft takes it

The compiled 2.0 draft (branch `hdtp-2.0`, `docs/2.0-compile-notes.md`) takes this SEP as section 14.4,
with these additions: a host fetches also when a leaf it holds was just answered `envelope_invalid` in plaintext, a chain fetch may be up to 32 KiB, because a hybrid root no longer fits 4 KiB
(choice 6), and a fetch that names an old root after a trustee's move answers with the new chain and
the switch, because a contact that pinned a classical root knows no trustee to ask (choice 30). A source over budget is refused only the calls that spend that budget, never a proven contact's.

## Evidence

**Vectors.** Appendix B of the draft gains `chain_fetches`: entries `{name, pin, endpoint, answer_text,
outcome}` built from the existing roots and leaves, one for each fetcher case of the intrusion list and
the control. `answer_text` is raw text, so that a second member, a third certificate and the padding can
be written. `vectors/check.mjs` holds each outcome, and holds the cap to four times the certificate bound
it reads from §12 rather than to a written number. The endpoint's three refusal cases go in as
`chain_requests`, `{name, path, status, body}`, against the seed's shared host.

**Intrusion scenarios.** The twelve scenarios and the control above, each shown red on a seed whose
fetcher takes the answer without validating it to the named root, without rule 5, or without the
newest-leaf rule, and on an endpoint that answers a fingerprint served at another path.

**Network rules.** The address guard, the pinned dial, the refused redirect, the absent credential, the
cap and the timeout are not visible to vectors. They are held by implementation tests against a stub
endpoint: one that resolves to loopback is refused before the dial; a `302` is not followed; a slow
answer ends at the fetch's own timeout, well before the call's 30 seconds; the stub sees no client
certificate. Each test is shown red on a fetcher built from the node's call client, which offers the
account's certificate whatever the server asks for and waits 30 seconds (`internal/outbound/client.go:210-215`).

**The record.** `PROOFS.md` in hdtp-identity gains the new §14.4 sentences, each beside the vector,
scenario or test above that holds it.

**Measurements.** All on 2026-12-05.

- Chain, leaf and certificate sizes: measured with Go 1.26.9 and the identity library's Go port at
  hdtp-identity 2d9f09a, by building the DER. The port's own builders first rebuilt the published vectors
  `root_a` (309 bytes) and `leaf_a` (445 bytes) byte for byte. A 2.0 leaf was then built with `leaf_a`'s
  fields and a real hybrid public key in one non-critical extension, and signed by `root_a`. The
  SLH-DSA chain sizes were computed by the same builder with a placeholder signature of 7,856 bytes, so
  their sizes are exact and their signatures are not real.
- Round trips: measured with Go 1.26.6 on loopback, through a proxy that adds 20 ms each way, against a
  TLS 1.3 server with mutual authentication over HTTP/1.1; the TCP connect was emulated as one round
  trip, and the medians are of calls 2 to 20. Twenty calls per shape: a new transport per call with one
  request and with two, and a kept transport. A second leg ran the MCP Go SDK v1.8.0 as the node calls a
  peer, ten calls, and counted the requests the server saw.
- TLS groups: measured with Go 1.26.6 on loopback, default client and server, then both sides and the
  server alone capped at TLS 1.2.
- Code: read at hdtp-gateway 3324f09 and hdtp-spec 566c093 at the lines cited.

**Implementations.**

| Holder | Change | State |
|---|---|---|
| the seed | a fetcher that reads and judges an answer; the sibling host answers the chain path | not built |
| hdtp-identity, both ports | a reader for the answer's closed object that hands the chain to the existing chain validation | not built |
| the node | the route on its public listener under each account's endpoint; a fetch client apart from its call client, with no certificate and the media fetch's guard | not built |
| a hosted implementation | the route behind its edge, budgeted by source address; the same fetch client | not built |
