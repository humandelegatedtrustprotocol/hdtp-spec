# SEP-0009: The card as a pointer

| | |
|---|---|
| Status | Accepted (by the owner, 2026-12-27) |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-05 |
| Target | 2.0.0 |

## Summary

A 2.0 card carries no certificate. It names the identity's root by fingerprint, the endpoint, the
hash and `notBefore` of the leaf that was current when the card was written, and the leaf's
succession value (SEP-0010). The chain comes from the invite landing, from a call's own chain, or
from the endpoint by SEP-0008's chain fetch. A card is a pin made over a human channel: the first
chain a receiver judges against it must hash to the card's root and name the card's endpoint; a leaf
older than the card's is refused, a leaf of the same date must be the card's leaf byte for byte, and
a newer leaf is accepted on the root's signature, as a renewal is today. Every rule of
`docs/specification/draft-1/` that byte-compares a card's certificate with a chain, or reads a key or a
date from a card's leaf, is listed below with its replacement. The card stays a vCard that the
person's application reads; it is never written as a web link. A pointer card measured 315 to 374
bytes against 723 today, and 2,436 to 3,142 for a card that kept a 2.0 leaf. This SEP requires
SEP-0007 (which carries the generation) and SEP-0008 (the fetch). It is for every implementation.

## Motivation

**The leaf no longer fits the card's promise.** §3 says: "A leaf is 400–500 bytes of DER, so a card
stays under a kilobyte: a QR a phone reads from a screen, and for print the invite URL (§4) is the
lighter carrier." (`docs/specification/draft-1/contact-cards.md:23`). The 1.0 vectors agree: the
leaves are 432, 445 and 492 bytes and the signed card is 723 bytes (measured, see Evidence).
SEP-0007 puts a hybrid KEM key in every leaf. The leaf then grows from 445 to 1,697 bytes under
MLKEM768-X25519 (X-Wing, x3.81) or 2,146 bytes under MLKEM1024-P384 (x4.82), and SEP-0010's
succession value adds 28, 60 or 122 bytes more (all measured). A card that keeps its leaf is then:

| Card | Bytes (measured) | Smallest QR version, level L / level M (measured) |
|---|---|---|
| 1.0, the vector `signed_card.card` | 723 | 19 / 22 |
| 2.0 with its leaf, X-Wing, no succession value | 2,436 | 37 / none |
| 2.0 with its leaf, X-Wing, succession none / successor / trustee | 2,476 / 2,519 / 2,605 | 37 / 37 / 38; none at M |
| 2.0 with its leaf, MLKEM1024-P384, no succession value | 3,059 | none / none |
| 2.0 with its leaf, MLKEM1024-P384, succession none / successor / trustee | 3,099 / 3,142 / 3,230 | none |
| 2.0 pointer, succession none | 315 | 11 / 13 |
| 2.0 pointer, successor | 374 | 13 (12 by the second QR library) / 15 |
| 2.0 pointer, trustee | 436 | 14 / 16 |

QR version 40, the largest, holds 2,953 bytes at level L and 2,331 at level M in byte mode
(read from a QR library's codeword table; these match the standard's published capacities).
So a card that keeps its leaf is readable as a QR only under X-Wing and only at the lowest error
correction, and under MLKEM1024-P384 not at all. Each is over the kilobyte that the seed's own
intrusion suite holds a card to: "a card stays under a kilobyte" (`vectors/intrude.mjs:426`).

**The specification already names this path.** §13.5: "Two structural changes keep both off the card
and the wire: the card as a pointer — root fingerprint and endpoint, the chain fetched from the
endpoint — and the chain sent once, a leaf fingerprint inside the ciphertext thereafter and
`chain_required` when a receiver lacks it." (`sealed-envelopes.md:82`). The second change is in 1.0
(`sealed-envelopes.md:39-41`). This SEP is the first.

**Root and endpoint alone are not enough.** §13.5's sentence names two values. A card that carried
only those would lose two things the leaf in the card gives today:

- *The first call's key.* Today a sender seals its first call to the leaf key in the card
  (`contact-cards.md:25`; `certificates.md:53`). That key is vouched for by the channel the card came
  by, and not only by the root's signature. With root and endpoint alone, the first key a sender
  uses would rest on the root's signature over whatever the endpoint answers. With the leaf's hash
  on the card, it is the key the channel vouched for whenever the first chain judged is the card's
  own leaf; a newer leaf still rests on the root's signature, as a renewal does.
- *A floor.* Today a receiver pins the card's leaf as the latest one seen (`adding-contacts.md:77`;
  `certificates.md:55`), so §14.3 refuses an older one, and where a card and a chain arrive
  together the chain's leaf must be the card's (`invites.md:22`; `mcp-server.md:68`;
  `sealed-envelopes.md:47`). A former host that still holds a valid, superseded leaf cannot serve it
  to someone who holds a newer card. With root and endpoint alone, a stolen superseded leaf would
  pass at first contact, because §14.3 judges a leaf only against a pin, and a new contact has none.

So the card also names the leaf current when it was written, by hash and by `notBefore`. With
SEP-0010 it also carries the succession value, because a contact that pins from the card should take
that value from the human channel and not from the first leaf it happens to fetch.

**What the fingerprints bind, and what they do not.** A hash in a QR settles which key or which
certificate is meant. It does not make a signature stronger than its algorithm. This SEP says
exactly what each value of the card binds by the channel alone (Security). In short: against
anyone who cannot forge the root's signature, the pointer card binds as much as today's card. Against
someone who can forge the root's signature, the card's leaf fields refuse only a leaf dated at or
before the card's leaf. Such a forger signs a leaf with a later `notBefore` for the card's endpoint,
and a chain newer than the card is accepted on the root's signature, as a renewal is today
(`certificates.md:61`), whether it reaches the receiver before the first call or after it. Nothing in
the card binds that leaf. A root whose signature resists that forger is SEP-0010's subject, not this
one's.

## Specification changes

Sections touched: §2 (`identity.md`), §3 (`contact-cards.md`), §4 (`invites.md`), §5.1 and §5.2
(`adding-contacts.md`), §6.2 (`mcp-server.md`), §11 (`security.md`), §13.2 and §13.5
(`sealed-envelopes.md`), §14.1 to §14.3 and §14.5 (`certificates.md`), `index.md`, and Appendices A
and B. Where SEP-0007 or SEP-0008 also changes the clause quoted below, this SEP's text is written
over theirs, and the table says so; where SEP-0007, SEP-0008 or SEP-0010 changes another clause of
the same sentence or line, both apply, and the table gives the text that results.

### The card

§3's example and table become:

```
BEGIN:VCARD
VERSION:4.0
FN:Alina Rao
TEL:+91 98x xx xx xxx
EMAIL:alina@example.com
X-HDTP-VERSION:2
X-HDTP-ROOT:sha256:kfs9kG6xSsWaNtvWZsVnAWnGithg_HgKN4dbfWOGC1A
X-HDTP-ENDPOINT:https://agent.alina.example/mcp
X-HDTP-LEAF:sha256:uFB6REKI_2klMtfOuumP3DNsoty7gSQSDBXUUqgGE6E
X-HDTP-LEAF-NOT-BEFORE:2026-09-01T00:00:00Z
X-HDTP-SUCCESSION:none
END:VCARD
```

| Property | Required | Meaning |
|---|---|---|
| `X-HDTP-VERSION` | yes | Protocol major version: `2`, and nothing else (SEP-0007) |
| `X-HDTP-ROOT` | yes | The identity: the root's fingerprint (§2), in its one spelling |
| `X-HDTP-ENDPOINT` | yes | The endpoint of the leaf named below, in the normal form of §14.1. It says where to reach the identity and where to fetch its chain; it carries no authority of its own |
| `X-HDTP-LEAF` | yes | `sha256:` and the base64url of the SHA-256 of the DER of the leaf certificate that was current when the card was written, the whole certificate and not its key, in the spelling of a fingerprint (§2) |
| `X-HDTP-LEAF-NOT-BEFORE` | yes | That leaf's `notBefore`, as an RFC 3339 date-time in UTC with seconds and `Z`, and no fraction |
| `X-HDTP-SUCCESSION` | yes, with SEP-0010 | That leaf's succession value (§14.1) as text: `none`, or `successor;` followed by the fingerprint (§2) the leaf's succession extension holds. This text form is this SEP's; the value, the extension and the rule by which a contact pins it are SEP-0010's. A third form, if a later proposal adds one, is that proposal's to define; the one measured below was `trustee;`, a hash, an address and an identifier, separated by `;` |

The values are read from the leaf and nothing else: `X-HDTP-ROOT` is its `authorityKeyIdentifier`
(which is the root's fingerprint, `certificates.md:13`), `X-HDTP-ENDPOINT` its one
`subjectAltName` URI, `X-HDTP-LEAF-NOT-BEFORE` its `notBefore`, and `X-HDTP-SUCCESSION` its
succession extension. The example's values are those of `leaf_a` and `root_a` of Appendix B, with
`TEL` and `EMAIL` added: `X-HDTP-LEAF` is the SHA-256 of `leaf_a`'s 445 bytes of DER. `leaf_a` is a
1.0 leaf; the 2.0 vector names a 2.0 leaf instead. The cards measured below carried the leaf key's
fingerprint in that line, which has the same 50 characters, so their sizes hold.

`X-HDTP-LEAF` hashes the whole certificate because the certificate is what the card vouches for: the
leaf key, SEP-0007's sealing key, the endpoint, the dates and the succession value, as the root
signed them. It is a different value from the leaf key's fingerprint that `kid` and an envelope's
`leaf` member carry (`sealed-envelopes.md:13`, `:41`), and the text keeps the two apart by name.

### The card as a pin

A new paragraph of §3 replaces "What a card anchors …" (`contact-cards.md:25`):

> What a card anchors is the **root fingerprint** and the **endpoint**, and, as a floor, the leaf
> that was current when it was written. *Pinning* a card means recording the root, the endpoint, the
> leaf's hash and the leaf's `notBefore`, and the card's `X-HDTP-SUCCESSION` where it carries one
> (§14.3). Trust in them equals trust in the channel
> that carried the card. A card holds no key, and nothing is sealed to an identity until a chain has
> been judged against the card. A receiver **MUST** judge the first chain it takes for a card's
> identity as follows, and **MUST** take no leaf from it and seal nothing when it fails: the chain
> validates (§14.2) with the card's `X-HDTP-ROOT` as the fingerprint held and the card's `X-HDTP-ENDPOINT` as
> the address in question; a leaf whose `notBefore` is earlier than the card's
> `X-HDTP-LEAF-NOT-BEFORE` is refused; a leaf whose `notBefore` equals it is accepted only if its
> certificate hashes to the card's `X-HDTP-LEAF`; a leaf whose `notBefore` is later is accepted, as a
> renewal is (§14.3). The chain comes with the invite landing (§4), with a call the identity makes, or
> from the endpoint by the chain fetch (§14.4). A card whose leaf has expired is still a valid
> bootstrap for that root at that address: the chain it brings is newer.

This is §14.3 applied to a leaf known by its hash: "A leaf whose `notBefore` is earlier than the
pinned leaf's is **superseded**: … and nothing is sealed to it. … Equal `notBefore` and equal bytes
is the pinned leaf; a verifier **MUST** refuse a leaf with an equal `notBefore` and different bytes."
(`certificates.md:61`). Where the chain came by the fetch or the landing, the refusal is the
receiver's alone and nothing goes on the wire: the receiver tells its owner that the card and the
endpoint disagree. Where it came with a call, the call is refused with the code that door uses today.

### A card that comes with a chain

Wherever a card and a chain arrive together, they are one peer's documents only if the card names
the chain's leaf. Today that is a byte comparison with `X-HDTP-CERT`. It becomes:

> A card that comes with a chain **MUST** name that chain: its `X-HDTP-ROOT` is the chain's root
> fingerprint, its `X-HDTP-LEAF` is the hash of the chain's leaf, and its `X-HDTP-ENDPOINT`,
> `X-HDTP-LEAF-NOT-BEFORE` and, with SEP-0010, `X-HDTP-SUCCESSION` are that leaf's.

It holds for a served card (`get_card`, `redeem_invite` and the invite landing: the server writes
the card from its current leaf, and §3's signed card requires it) and for a card a caller passes as
an argument (`redeem_invite`, `request_contact`, `contact_accepted`, `update_contact`: the card is
checked against the chain that proved the call). The refusal codes do not change: `envelope_invalid`
for a guest's sealed call (`sealed-envelopes.md:47`), `bad_request` for `update_contact`
(`mcp-server.md:68`) and at card intake (`errors-limits-conformance.md:15`).

### Not a web link

A new sentence of §3, after "The card a phone shares natively …" (`contact-cards.md:49`):

> A card is vCard text, in a file, a message or a QR code, and is read by the person's own
> application, which passes it to their host. A writer **MUST NOT** write a card as a URL, or put
> one in a QR code in its place. The fetch of the card's chain is the host's (§14.4).

The reason is privacy. A phone's camera app commonly offers to open a web address in a browser, and
the browser then asks the identity's host, or the edge in front of it, before the person has decided
anything. That request carries the scanner's network address. A vCard makes no request: a camera
offers to save it, and the person's host asks the endpoint later, on the person's word. What a
camera app does with either form was not observed on a phone for this proposal. An invite (§4)
stays a URL, as today: a person who shares an invite chooses a landing page.

### The sentences this changes

The table quotes each sentence as it reads in `docs/specification/draft/` at hdtp-spec 566c093.
"—" in the last column means the sentence states no requirement of its own. Long sentences are
quoted to the clause that changes, and the rest stays as it is.

| file:line | As it reads | As it will read | The MUST it holds |
|---|---|---|---|
| `contact-cards.md:3` | "An HDTP contact card is a standard **vCard 4.0** (RFC 6350) with three extension properties, …" | "… with six extension properties, …" (five without SEP-0010). SEP-0007 makes it two; this text replaces that | — |
| `contact-cards.md:5-15` | the example with `X-HDTP-VERSION:1`, `X-HDTP-CERT:MIIBkTCC…` and `X-HDTP-SEAL:required` | the example above | — |
| `contact-cards.md:19-21` | the rows of `X-HDTP-VERSION`, `X-HDTP-CERT` ("The identity's current leaf certificate, base64url DER (§14.1). It carries the endpoint, the leaf key, the issuing root's fingerprint and the validity dates — everything a card must say about identity and reachability, and the signature that binds them, in one") and `X-HDTP-SEAL` | the table above | §3: the card's properties |
| `contact-cards.md:23` | "A leaf is 400–500 bytes of DER, so a card stays under a kilobyte: a QR a phone reads from a screen, and for print the invite URL (§4) is the lighter carrier. A root is never in a card: the leaf names it by fingerprint (its issuer key identifier, §14.1), and the root itself arrives with the first exchange." | "A card names its root and its leaf by hash and carries no certificate, so it stays under a kilobyte: about 300 to 400 bytes before a telephone number or an address is added, a QR of version 11 to 13 at the lowest error correction and 13 to 15 at the next. The chain arrives with the first exchange, or is fetched (§14.4)." SEP-0007 gives the text this line reads if this SEP is rejected | — |
| `contact-cards.md:23` | "An implementation **MUST NOT** write any other `X-HDTP-*` property, and **MUST** ignore any it reads — an endpoint, a key, a gateway: the address and the key are the leaf's, and there is no gateway." | "An implementation **MUST NOT** write any other `X-HDTP-*` property, and **MUST** ignore any it reads — a certificate, a key, a gateway: a key comes only from a chain judged against the card, and there is no gateway." | §3: no other property written; unknown ones ignored |
| `contact-cards.md:25` | "What a card anchors is the **root fingerprint** and the **endpoint** — both read from the leaf, and both outliving it. … A sender **MAY** seal its first call to the leaf key of a card whose leaf has expired — as a bootstrap only, pinning nothing until a chain validates — and expects either a result carrying the current chain or `certificate_renewed` (§14.4)." | the paragraph under "The card as a pin". The bootstrap MAY goes: there is no key on a card to seal to. SEP-0007's rewording of it, and the sentence SEP-0008 adds after it, are replaced | §3: the first chain judged against the card; nothing sealed before |
| `contact-cards.md:27` | "Wherever a card is served — by `get_card`, by `redeem_invite`, and on the invite landing (§4) — it comes with `card_sig` and the identity's chain (§2). … A receiver validates the chain (§14.2), checks that the card's `X-HDTP-CERT` is the chain's leaf, and verifies `card_sig` under that leaf's key over the card text it received." | "… A receiver validates the chain (§14.2), checks that the card names the chain (§3), and verifies `card_sig` under that leaf's key over the card text it received." | §3: a card that comes with a chain names it |
| `contact-cards.md:41` | "A receiver **MUST** reject a card without `X-HDTP-CERT`, one whose certificate does not parse as §14.1 describes — no issuer key identifier or one that is not the 32 bytes a key identifier is, no endpoint or several, a validity longer than 398 days — and a card whose `X-HDTP-VERSION` names a major version it does not implement, each with `bad_request`. … An *expired* leaf is not a reason to reject: the root and the endpoint are what the card is for." | "A receiver **MUST** reject, with `bad_request`, a card that lacks one of the required properties or carries one twice; whose `X-HDTP-ROOT` or `X-HDTP-LEAF` is not a fingerprint in its one spelling (§2); whose `X-HDTP-ENDPOINT` is not one `https` URL in the normal form of §14.1; whose `X-HDTP-LEAF-NOT-BEFORE` is not a date-time of the form above that exists; whose `X-HDTP-SUCCESSION` is not a value of SEP-0010; or whose `X-HDTP-VERSION` names a major version it does not implement. … A card whose leaf has expired is not a reason to reject: the root and the endpoint are what the card is for." | §3: strict intake |
| `contact-cards.md:43` | "… so a reader **MUST** read `X-HDTP-CERT` as follows: its value also takes every following line that does not start a property, blank lines included, and every space, tab, CR and LF is removed from it. … a certificate cut short then fails to parse (§14.1), and one with a character changed either fails to parse or reads as a certificate its root did not sign, as a card altered in transit does." | "… so a reader **MUST** read every `X-HDTP-*` property as follows: …(the same rule)… None of the values contains any of the four removed characters, so this gives back what the writer wrote unless another character was changed or lost, or a continuation line that lost its leading space itself reads as the start of a property (a value holding `:` or `;`, as an endpoint and a trustee value do, can be cut there); a value cut short or changed then fails its form, or names a root or a leaf that no chain matches, as a card altered in transit does." | §3: reading a damaged card (SEP-0001's rule, widened) |
| `contact-cards.md:45` | "A receiver **MUST** also refuse, at intake and again before every dial, an endpoint whose host resolves to a loopback, link-local or private address …" | unchanged. The endpoint it reads at intake is now `X-HDTP-ENDPOINT`, and the fetch of SEP-0008 is a dial | §3: the address guard |
| `contact-cards.md:49` | "The card a phone shares natively as "contact QR" is therefore already an HDTP identity. …" | unchanged, followed by the sentence under "Not a web link" | §3: a card is never a URL |
| `adding-contacts.md:37` | "Note over AS: chain valid (§14.2)? leaf = card_B's X-HDTP-CERT?" | "Note over AS: chain valid (§14.2)? card_B names the chain (§3)?" | §3, §13.2 |
| `adding-contacts.md:40` | "Note over BA: validate chain_A · pin A's root and endpoint · save vCard to phone book" | "Note over BA: validate chain_A · card_A names it · pin A's root, endpoint and leaf · save vCard to phone book" | §3 |
| `adding-contacts.md:51` | "… either way the server validates the chain and checks its leaf is the one in the submitted card …" | "… either way the server validates the chain and checks that the submitted card names it (§3) …". SEP-0007 changes another clause of this sentence; if both are accepted: "No further exchange is needed: **B proved possession of B's leaf key** in step 4 — by the signature on the sealed `redeem_invite` (§13), and by the chain as the client certificate where TLS reaches the server; either way the server validates the chain and checks that the submitted card names it (§3) — and **A's chain reached B signed, over the endpoint A personally handed out** in the QR. Sealed calls from here on." | §3, §13.2 |
| `adding-contacts.md:67` | "BA->>AS: request_contact(card_B, note)  [mTLS: B's chain]" | a step before it, "BA->>AS: fetch the chain (§14.4); judged against card_A (§3)", because the request is sealed to A's sealing key (SEP-0007) and the card holds none | §3: nothing sealed before a chain |
| `adding-contacts.md:72` | "Note over BA: caller's root = the issuer of the certificate<br/>in the vCard B already holds · endpoint = the card's" | "Note over BA: caller's root = the card's X-HDTP-ROOT · endpoint = the card's · leaf no older than the card's" | §3 |
| `adding-contacts.md:75` | "… the `contact_accepted` caller is accepted only with a chain that validates to the root the card's certificate names, at the endpoint it names." | "… the `contact_accepted` caller is accepted only with a chain that validates to the root the card names, at the endpoint it names, with a leaf no older than the card's (§3)." | §3 |
| `adding-contacts.md:77` | "In both flows the thing pinned is the **root fingerprint** the card's leaf names as its issuer, together with the **endpoint** the leaf names, and the leaf itself as the latest one seen. … "the same key" in the notes above means the leaf key of a chain that passes, not merely the key the card shows." | "In both flows the thing pinned is the **root fingerprint** and the **endpoint** the card names, and the leaf of the first chain that passes §3's judgement, as the latest one seen; until a chain passes, the card's leaf hash and `notBefore` stand in its place as the floor. … "the same key" in the notes above means the leaf key of a chain that passes; a card shows no key." | §3, §14.3 |
| `identity.md:18` | "A card carries the leaf alone (§3); the root arrives with the first exchange, and nothing about it needs to be trusted in advance, because it is accepted only if it hashes to the fingerprint the leaf names as its issuer." | "A card carries no certificate (§3): it names the root and the leaf by hash. The chain arrives with the first exchange, or is fetched (§14.4), and nothing about it needs to be trusted in advance, because it is accepted only if its root hashes to the fingerprint the card names and its leaf is no older than the card's." SEP-0008 changes the sentence before it on this line (it adds the fetch to where a chain travels); both apply | §3 |
| `identity.md:24` | "**Server side (who am I calling):** the endpoint is the pinned leaf's subject alternative name — a card carries no separate address, and a wallet signs no leaf without one." | "… the endpoint is the pinned leaf's subject alternative name. A card names it too, unsigned, and the chain's leaf must name the same address byte for byte (§3, §14.2); a wallet signs no leaf without one." | §14.2 rule 5 |
| `identity.md:26` | "A contact that sealed to an expired leaf learns the current one the same way — which is what keeps a card printed a year ago usable, as long as the address on it still stands." | "A card printed a year ago stays usable as long as the address on it still stands: the chain judged against it is newer than the leaf it names (§3)." SEP-0007 changes an earlier sentence of this paragraph (a superseded leaf's sealing key is kept too); both apply | — |
| `invites.md:22` | "… gets `{"card","card_sig","chain"}` — the signed card and the issuer's chain (§2), whose leaf **MUST** byte-equal the card's `X-HDTP-CERT` and which the redeemer **MUST** validate (§14.2) before use, so it can seal its very first call." | "… the signed card and the issuer's chain (§2), which the card **MUST** name (§3) and which the redeemer **MUST** validate (§14.2) before use, so it can seal its very first call." | §3, §4 |
| `mcp-server.md:48` | "`card` (string: the redeemer's vCard text, §3)" | unchanged; the card is bound to the call's chain by §3 and §13.2 | §3: a card that comes with a chain names it |
| `mcp-server.md:68` | "The caller's chain is the authority: the card's certificate **MUST** equal the chain's leaf, and a card that names another root or carries a certificate that is not that leaf **MUST** be refused `bad_request`, the card-intake code of §3" | "The caller's chain is the authority: the card **MUST** name the chain (§3), and a card that names another root or another leaf **MUST** be refused `bad_request`, the card-intake code of §3" | §6.2 `update_contact` |
| `mcp-server.md:70` | "`card`, `card_sig` and `chain`: the identity's current signed card and chain (§3, §2)" | unchanged; "current" now means the card names the chain's leaf (§3) | §3 |
| `sealed-envelopes.md:47` | "A guest's sealed `redeem_invite`/`request_contact` is bound three ways inside the opened payload: `chain` **MUST** validate (§14.2), `sig` **MUST** verify under its leaf key, and its leaf **MUST** byte-equal the `card` argument's `X-HDTP-CERT`." | "… `chain` **MUST** validate (§14.2), `sig` **MUST** verify under its leaf key, and the `card` argument **MUST** name it (§3): its `X-HDTP-ROOT` the chain's root, its `X-HDTP-LEAF` the hash of the chain's leaf." | §13.2: the guest binding |
| `sealed-envelopes.md:82` | "Two structural changes keep both off the card and the wire: the card as a pointer — root fingerprint and endpoint, the chain fetched from the endpoint — and the chain sent once, a leaf fingerprint inside the ciphertext thereafter and `chain_required` when a receiver lacks it." | "The card is a pointer (§3): root, endpoint and the current leaf by hash, the chain fetched from the endpoint; and the chain is sent once, a leaf fingerprint inside the ciphertext thereafter and `chain_required` when a receiver lacks it." SEP-0007, SEP-0010 and SEP-0011 change other sentences of this line; each applies, and SEP-0007's row gives the sentences it shares with SEP-0011 | — |
| `certificates.md:11` | "… a verifier refuses the other twin as outside the profile, at card intake as much as in a chain." | "… a verifier refuses the other twin as outside the profile, in a chain; a card holds no certificate, and a twin of the card's leaf has another hash (§3)." | §14.1: low-S |
| `certificates.md:47` | "When the verifier already holds a fingerprint for the identity in question — from a pin, or from the issuer key identifier of a card's certificate — the two **MUST** be equal." | "… — from a pin, or from a card's `X-HDTP-ROOT` — the two **MUST** be equal." SEP-0010 adds a sentence after this one; if both are accepted: "When the verifier already holds a fingerprint for the identity in question — from a pin, or from a card's `X-HDTP-ROOT` — the two **MUST** be equal. The one exception is an activation (§14.3), where the root hashes to the successor value the pin holds." | §14.2 rule 2 |
| `certificates.md:50` | "When the verifier knows which address is in question — the URL it dialed, the endpoint it pinned, the endpoint in the card — the URI **MUST** equal it byte for byte …" | "… — the URL it dialed, the endpoint it pinned, a card's `X-HDTP-ENDPOINT` — the URI **MUST** equal it byte for byte …" | §14.2 rule 5 |
| `certificates.md:53` | "The rules govern a chain the verifier validates; the key a sender seals its first call to is read from a card, needs no validation, and may belong to an expired leaf (§3)." | "The rules govern every chain; a sender seals its first call to the sealing key of a chain it judged against the card (§3), never to anything a card carries." SEP-0007's rewording is replaced | §3: nothing sealed before a chain |
| `certificates.md:55` | "… a pending contact's leaf taken from a card was never validated against a root (§3: a card carries none), so there the bound rests on the wallet that issued the leaf." | "… every leaf a verifier holds came in a chain it validated, a pending contact's included (§3), so the bound holds for every pin." | §14.2 rule 4 |
| `certificates.md:69` | "The host calls that contact's `get_card` (§6.2), validates the chain it answers to the pinned root at the pinned endpoint (§14.2), checks that the card's certificate is the chain's leaf, verifies `card_sig` (§3), and then takes the leaf by the rule above." | "… validates the chain it answers to the pinned root at the pinned endpoint (§14.2), checks that the card names the chain (§3), verifies `card_sig` (§3), and then takes the leaf by the rule above." SEP-0008 changes another sentence of this paragraph (a failed fetch never un-pins); both apply | §14.3: refresh |
| `certificates.md:89` | row "**A card altered in transit** so that its leaf is the same certificate in other bytes — an ECDSA signature swapped for its twin — …" / "§14.1 admits one twin only, the low-S one, and refuses the other at card intake; …" | row "**A card altered in transit**, one of its values changed" / "Each value is judged against the chain: another root fails rule 2, another endpoint rule 5, another leaf hash at the card's date the comparison of §3, and a date moved later refuses the real leaf as older than the card (§3); a twin of the leaf in a served chain has another hash (§14.1)" / "a date moved earlier, which lowers the floor to that date: the card then binds what a card written on that date would bind. Every other change is refused, which its sender notices" | §3, §14.1 |
| `security.md:11` | "Invite redemption anchored to the issuer-distributed URL; card signature by the issuer's leaf key; the card's certificate names its issuer" | "…; card signature by the issuer's leaf key; the card names the root and the current leaf by hash (§3)" | — |
| `index.md:9` | "A contact card is a standard vCard with three `X-HDTP-*` properties, one of them the leaf certificate." | "A contact card is a standard vCard whose `X-HDTP-*` properties name the identity's root, its endpoint and its current leaf, by hash where they can (§3)." SEP-0007's rewording is replaced | — |
| Appendix A, `appendix-a-examples.md:29`, `:35`, `:38` | cards with `X-HDTP-CERT:MIIB…`; "the leaf is the card's `X-HDTP-CERT`" | regenerated pointer cards; "the card names the chain" | — |
| Appendix B, `appendix-b-test-vectors.md:446-450` | `signed_card` with `X-HDTP-CERT` | a pointer card signed by `leaf_a`'s 2.0 successor, and the vectors under Evidence | — |

`certificates.md:91` ("**A card** naming a hostile, internal, or borrowed address") is SEP-0008's to
change (it adds the fetch to the address guard's row); this SEP changes nothing more in it, and the
address guard now reads `X-HDTP-ENDPOINT` at intake.
`certificates.md:3` ("nothing is fetched, and there is no directory") is SEP-0008's to change.
`errors-limits-conformance.md:57` ("emits and imports vCards with the `X-HDTP-*` properties") is
true as it stands.

### The MUSTs this adds, changes or removes

1. §3 (changed): a card carries each required property exactly once and in its one form, and a
   receiver refuses any other card with `bad_request`.
2. §3 (added): a writer takes every value from the leaf current when it writes.
3. §3 (changed): an implementation writes no other `X-HDTP-*` property and ignores any it reads; a
   key is never read from a card.
4. §3 (added): the first chain for a card's identity is judged against the card (root, endpoint,
   floor, hash at equal date), and nothing is pinned or sealed when it fails.
5. §3 (removed): "A sender **MAY** seal its first call to the leaf key of a card whose leaf has
   expired".
6. §3 (added): a card that comes with a chain names it. This replaces five comparisons with
   `X-HDTP-CERT`: §3's signed card, §4's landing, §6.2's `update_contact`, §13.2's guest binding and
   §14.3's refresh, and the notes of §5.1 that restate them.
7. §3 (changed): SEP-0001's reading rule covers every `X-HDTP-*` property.
8. §3 (added): a card is never written as a URL.
9. §14.2 rules 2 and 5 (changed): they read the card's `X-HDTP-ROOT` and `X-HDTP-ENDPOINT`.
10. §3 (added, with SEP-0010): pinning a card records its `X-HDTP-SUCCESSION`; the value is held
    equal to the first chain's when that chain's leaf is the card's (MUST 6), and SEP-0010's §14.3
    keeps it.

### The succession value

This SEP owns the card's text form of the succession value (the property table above); SEP-0010 owns
the value itself, the leaf extension that carries it, and the rule by which a contact pins it. The
two SEPs state one rule for which value comes first:

- **The card's value is the one pinned.** A contact that pins an identity from a card pins the card's
  `X-HDTP-SUCCESSION` with it, and SEP-0010's §14.3 keeps it and never replaces it. A contact that
  pins from no card, as a contact pinned before the cut does, pins the value of the first leaf it
  accepts under that root (SEP-0010).
- **It is held equal to the first chain's.** When the first chain's leaf is the card's leaf, the hash
  already binds the value inside it. A card whose `X-HDTP-SUCCESSION` differs from the extension of
  the leaf it names is a card that does not name its chain (§3), and is refused as such when that
  leaf arrives: nothing is taken from the chain, and where the card came with a call, the call is
  refused as that door refuses today. Its writer wrote a value its root never signed.
- **A differing later value is accepted and shown as contested, never refused.** When the first
  chain's leaf is newer than the card's and names another value, the leaf is accepted, as a renewal
  is (§14.3), the card's value stays pinned, and the contact is shown the root as contested, by
  SEP-0010's rule for any later leaf that names another value. It is not refused for differing: the
  person may have changed the value after the card was written, and a refusal would lock that person
  out.

### Cost

Held to the speed rule proposed with SEP-0007. This SEP adds nothing to a message between two
contacts that know each other. Once per contact: a contact made from an invite fetches nothing, since
the landing carries the chain (`invites.md:22`); a contact made from a card passed by hand needs one
fetch before its first sealed call, which is SEP-0008's and is counted there. The card itself shrinks
from 723 bytes to 315 to 374 (measured) and no longer depends on the KEM chosen in SEP-0007: every
value on it is a hash, a date or an address (read from the property table above).

### Open questions

1. **The property names.** The names above were used to measure and are proposals. Shorter names
   would shrink the card by a few bytes each; these say what they are.
2. **A hash of the certificate, or of the leaf key.** This SEP proposes the certificate (Alternatives).
3. **1.0 cards at the cut.** Proposed: void, as SEP-0007 makes them (`X-HDTP-VERSION:1` is refused).
   The other choice reads a 1.0 card's leaf for its root, endpoint, hash and `notBefore` only.
4. **Error-correction level.** A pointer card fits at level M (versions 13 to 15, measured). Whether
   §3 recommends a level is open; today it says nothing.

## Wire

An implementation of this SEP does not interoperate with one of 1.0. It moves no version number of
its own: SEP-0007 moves `X-HDTP-VERSION` to `2`, and a 2.0 card is a different card. A 1.0 reader
refuses a pointer card with `bad_request` twice over, for the version and for the missing
`X-HDTP-CERT` (`contact-cards.md:41`). A 2.0 reader refuses a 1.0 card for its version, and would
ignore its `X-HDTP-CERT` line if it read on. Every card handed out under 1.0 is void at the cut,
printed ones included; this was true under SEP-0007 alone. The export does not change:
`contacts.csv` carries leaves and root certificates, not cards (`hosting.md:98`, `:111`), so
`hdtp_export` stays for this SEP (SEP-0010 moves it for a column of its own).

The break is worth it because the alternative card does not fit its carrier. With its leaf, a 2.0
card is 2,436 to 3,142 bytes (measured): a QR at level L under X-Wing only, none under
MLKEM1024-P384, and over the kilobyte §3 promises in every case.

If this SEP is rejected, SEP-0007 stands alone: the card keeps its leaf, and `contact-cards.md:23`
is amended to say the card is about 2.4 to 2.5 KB, readable as a QR at level L only, under X-Wing.

## Security

What each value of a card binds, by the channel that carried it and nothing else:

| Value | Binds | Does not bind |
|---|---|---|
| `X-HDTP-ROOT` | which key is the identity: a chain whose root hashes to another value is refused | anything, against someone who can forge the root's signature: they sign any leaf under the same key, and its fingerprint is the same |
| `X-HDTP-LEAF` with `X-HDTP-LEAF-NOT-BEFORE` | the exact leaf current when the card was written, with its key, its sealing key, its endpoint and its succession value; no older leaf passes, and no other leaf of that date. This holds even against a forger of the root's signature, who has no need of such a leaf | a leaf newer than the card. It is accepted on the root's signature alone, as a renewal is today. A forger of that signature dates its leaf later, and whenever its chain reaches the contact, before the first call or after it, at the endpoint or in a call that names it, nothing in the card binds the newer leaf. It also does not say whether the card's leaf key was stolen: that is §14.5's second row, unchanged |
| `X-HDTP-ENDPOINT` | nothing by itself: the chain's leaf must name it byte for byte (rule 5), so it is only where to ask | — |
| `X-HDTP-SUCCESSION` | the value the person chose when the card was written, which SEP-0010 makes the value pinned from the card. A forger of the root's signature cannot change it for this contact without the contested event | a contact that pinned the identity from a chain and never had the card |
| `FN` | nothing (`contact-cards.md:29-39`, unchanged) | — |

So against a forger of the root's signature, the card's leaf fields protect nothing the forger needs:
the first call's key rests on the root's signature whenever a newer chain reaches the sender before it
seals, and a card printed before the last renewal always gives a first call whose key rests on the
root's signature alone. That is why the question of a post-quantum root belongs with SEP-0010 and
cannot be answered by the card.

What changes for the cases of §14.5:

| The attacker holds | Before | After |
|---|---|---|
| **The root** | unchanged | unchanged. The card's leaf fields do not help: a root holder issues a leaf with a later `notBefore` |
| **A forger of the root's signature** (new row) | everything a root holder can do; a first call is sealed to the card's leaf key unless a newer forged chain reaches the sender first | the same: the leaf fields refuse only a forged leaf dated at or before the card's, and the forger dates its leaf later. The succession value on the card is the only thing it cannot change silently |
| **A leaf key**, from a host | contacts that exchange nothing until a renewal; the first call from a card holding that leaf is sealed to it | the same. A new contact holding a card written after the renewal refuses the stolen leaf at the floor |
| **A former host's leaf**, still valid after a move | contacts the new host never reached | the same. A new contact holding a card written after the move refuses the old leaf at the floor, as today §14.3 refuses a leaf older than the card's |
| **The wire**, as a carrier or edge, swapping one value of a card in flight | the endpoint and the key were signed inside the leaf | the endpoint is not signed on the card. A swapped endpoint leads to a chain that must hash to the card's root, name the swapped endpoint and be no older than the card's leaf: only a leaf the root signed for that address after the card was written passes. Swapping the whole card is the residual of §11, "the same trust as sharing a phone number", unchanged |
| **A card altered in transit** | refused by the low-S rule for a twin | refused by the comparison with the chain (§3), with one residue: an `X-HDTP-LEAF-NOT-BEFORE` moved earlier, with the leaf hash left as it was, lowers the floor, and when the real leaf is newer than the moved date its hash is never compared. It buys nothing that swapping the whole card does not; `certificates.md:89` as rewritten above |
| **A card** naming a hostile, internal, or borrowed address | the address guard at intake and before every dial | the same, and before the fetch |
| **The endpoint, or its edge, at the first fetch** (new row) | nothing was fetched | learns that some host is about to contact the identity. SEP-0008 states it. A web link would also have told it the scanner's address; the vCard does not |

**Intrusion scenarios.** Each is forged before it is signed or sealed: a card is written with its
fault and then signed by the leaf key where it is served, a certificate is built with its fault and
then signed by the root, and a guest's call is built with its card and then sealed and signed. In
`vectors/intrude.mjs`, in the category named:

1. (`card`) a card without `X-HDTP-ROOT`: `bad_request`;
2. (`card`) a card whose `X-HDTP-ROOT` ends in a character with non-zero spare bits: `bad_request`;
3. (`card`) a card whose `X-HDTP-LEAF` has 42 base64url characters after `sha256:`: `bad_request`;
4. (`card`) a card whose `X-HDTP-LEAF-NOT-BEFORE` is `2026-02-30T00:00:00Z`: `bad_request`;
5. (`card`) a card with `X-HDTP-ROOT` twice: `bad_request`;
6. (`card`) a card whose `X-HDTP-ENDPOINT` has a trailing slash: `bad_request`;
7. (`card`) a card whose `X-HDTP-ENDPOINT` is `https://[64:ff9b::7f00:1]/mcp`: `bad_request`, and
   nothing is fetched;
8. (`card`) a 1.0 card, `X-HDTP-VERSION:1` with `X-HDTP-CERT`: `bad_request`;
9. (`carrier`) a valid card of root A with an `X-HDTP-CERT` line appended in flight, holding a leaf
   of root M: ignored; the root read is A's and no key is taken. This replaces the scenario "an
   unknown endpoint property on a card is ignored; the address comes from the leaf"
   (`vectors/intrude.mjs:421`), which the new card reverses;
10. (`card`) a URL in place of a card, the text an invite QR holds: `bad_request`, and nothing is
    fetched;
11. (`chain`) a chain, signed by the root, whose leaf's `notBefore` is a day earlier than the card's:
    refused, nothing pinned, nothing sealed;
12. (`chain`) a chain, signed by the root, whose leaf has the card's `notBefore` and another sealing
    key: refused, nothing pinned;
13. (`chain`) a chain whose root is not the card's: refused at rule 2;
14. (`chain`) a chain, signed by the card's root, whose leaf names another endpoint than the card's:
    refused at rule 5;
15. (`chain`) a card whose `X-HDTP-SUCCESSION` is `none`, naming a leaf whose extension holds a
    successor, with that leaf's chain fetched: refused, nothing taken from the chain;
16. (`guest`) a sealed `request_contact` whose card names the chain's root and the previous leaf of
    that root: `envelope_invalid`;
17. (`guest`) a sealed `redeem_invite` whose card names another root than the chain's:
    `envelope_invalid`;
18. (`card`) a `get_card` answer whose card names a leaf older than the chain's, `card_sig` valid
    under the chain's leaf: the refresh is refused and the pin does not move;
19. (`card`) an `update_contact` whose card names the chain's root and another leaf, over the
    contact's valid chain: `bad_request`;
20. (`card`) an invite landing whose card names a leaf other than its chain's: refused, nothing
    pinned;
21. (`chain`) a card whose `X-HDTP-SUCCESSION` names successor X, and a chain, signed by the card's
    root, whose leaf is newer than the card's and names successor Y: the leaf is accepted, the pinned
    value stays X, and the root is shown as contested.

**The controls that must get through**, run last because they change state, with a new attacker
identity on every run of a live battery: (a) a pointer card whose leaf is the current one; its chain
fetched, judged and pinned; a sealed `request_contact` carrying that card, sealed to the chain's
sealing key: answered `pending`. (b) The same with a card written before a renewal: the chain is
newer than the card, accepted, and the request answered `pending`. Without (b), a receiver that
refused every chain newer than the card would pass scenarios 11 to 14 and lock out everyone who
renews.

## Alternatives

- **Keep the leaf in the card.** It needs no fetch for a hand-passed card and keeps the first call's
  key vouched for by the channel even when the card is old. It costs a card of 2,436 to 3,142 bytes,
  a QR at level L under X-Wing only and none under MLKEM1024-P384 (measured). It is the coherent
  fallback if this SEP is rejected (Wire).
- **Root and endpoint only**, as §13.5 first wrote it. Without the two leaf lines (64 and 45 bytes
  with their line ends) the measured 315-byte card would be 206 bytes (computed). It loses the floor
  and the first call's key (Motivation). Declined.
- **The leaf key's fingerprint in place of the certificate's hash.** It is the value `kid` already
  carries. It does not bind SEP-0007's sealing key, the endpoint or the succession value, so a
  forger of the root's signature could serve a leaf with the same key and the same date and another
  sealing key. The certificate's hash binds all of them, at the same length. Declined. The gain is
  narrow: the same forger can as easily date its leaf later, which neither value refuses (Security).
- **A bare web link** to the endpoint with the fingerprints in it, about 160 bytes (estimated; not
  measured). A camera app opens it in a browser, which tells the endpoint
  the scanner's address before anyone consented, and it carries neither the name nor the succession
  value. Declined. Invites stay links, as today.
- **Read 1.0 cards as pointers at the cut.** It keeps printed 1.0 cards usable. It keeps a second
  card reader in every 2.0 implementation for the life of the generation. Open question 3.
- **Sign the pointer card with the root.** The root would sign something other than a certificate,
  which "signs nothing but certificates" (`index.md:7`) excludes, and a root signature on a card adds
  nothing a chain judged against the card does not. Declined.

## As the 2.0 draft takes it

The compiled 2.0 draft (branch `hdtp-2.0`, `docs/2.0-compile-notes.md`) takes this SEP as section 3, with these changes:

- `X-HDTP-SUCCESSION` is `none` or `trustee;…`: the form `successor;` went with SEP-0010 (choice 8).
- An `X-HDTP-*` property that an implementation does not know is preserved as well as ignored.
- Where the first leaf is later than the card's, its succession value replaces the card's and nothing is
  contested, since no leaf has proved the card's: the owner's decision of 2026-12-30.
- A chain that comes with a `switch` from the card's root is judged by section 16.5, and taken on the
  owner's word.
- `card_sig` is made by the signing key, whose credential comes with the card as `card_cred` (SEP-0018).

## Evidence

**How it was measured.** On 2026-12-05, in a scratch program with Go 1.26.9 and hdtp-identity's Go
port at 2d9f09a, with nothing written to any repository. As controls, the port's builders and the
measurement's own rebuilt the vectors `root_a` (309 bytes), `leaf_a` (445 bytes) and the signed card (723
bytes) byte for byte. The 2.0 leaf was `leaf_a`'s fields with the KEM key in one extension and the
succession value in another, under invented identifiers, signed by `root_a`; the cards with a leaf
were the port's card encoder with the version changed to `2`; the pointer cards were written with the
property names above, folded at 75 octets as RFC 6350 does, with `FN:Alina Rao` and the 31-character
endpoint of the vectors and no `TEL` or `EMAIL`. A real card is larger by its name, its address and
whatever else its owner adds. Each card's QR version is the smallest that holds its text, read from
two QR libraries (rsc.io/qr v0.2.0 in pure byte mode, and github.com/skip2/go-qrcode in mixed modes),
which agreed on every version but one (the successor pointer card at level L: 13 and 12). The
capacities were read from the first library's codeword table and match the standard's published
byte-mode capacities. The succession value in its trustee form used a 32-byte hash, a 40-character
`https` address and a 16-byte identifier; that form is not proposed by any of these SEPs, its
encoding is for a later proposal to fix, and the sizes move with it.

**Vectors.** Appendix B's 2.0 block gains a pointer card for `leaf_a`'s 2.0 successor in each
succession form, signed as a served card, with the chain it names; a chain newer than the card; a
chain older than it; and a chain of the card's date with another sealing key. `vectors/check.mjs`
holds the first card's values to the leaf they name, so the vector cannot drift from its leaf.

**Intrusion scenarios.** The twenty-one above and both controls, in the seed and in hdtp-identity's
intrusion suite by name. Each refusal is shown red against a reader or a receiver with that one check
removed; scenarios 11 and 12 are also shown red against a receiver that judges the first chain only by
§14.2, which is what a pointer card of root and endpoint alone would get. Scenario 9 replaces
`vectors/intrude.mjs:421`; the scenarios that read a card's certificate today
(`vectors/intrude.mjs:404`, `:418-426`, `:482-490`) are rebuilt on the pointer card, and "a card stays
under a kilobyte" (`:426`) is kept.

**Battery.** Planned, not built: a conformance battery against a running host gains scenarios 16,
17 and 19 and control (a).

**Implementations.** Every reader that compares a card's certificate with a chain, read at
hdtp-spec 566c093, hdtp-identity 2d9f09a and hdtp-gateway 3324f09:

| Holder | Where it reads the card's leaf today | Change | State |
|---|---|---|---|
| the seed | `vectors/lib/card.mjs`; the signed card's check, `vectors/check.mjs:192-193`; `vectors/intrude.mjs:35`, `:404`, `:418-426`, `:482-490` | the pointer card, its intake and its judgement | to do |
| hdtp-identity, Rust | the card codec, `crates/hdtp-identity/src/card.rs:51`, `:186`; the guest binding, `src/envelope/decide.rs:266`; refresh, `src/refresh.rs:111`; the card's JSON answer, which carries the certificate, `src/api/cards.rs:33` | each, by hash | to do |
| hdtp-identity, Go | `go/card.go:29`, `:166`; `go/envelope.go:874`; `go/refresh.go:133`; `go/api_cards.go:63` | the same | to do |
| the node (hdtp-gateway 3324f09) | intake, `internal/contacts/vcard.go:24`; the call's card against the proven leaf, `internal/contacts/manager.go:220`; `update_contact`, `:469`; a pending contact's leaf taken from the card, `internal/contacts/initiate.go:50-58`, `:89`, `:129-136`; the invite offer, `internal/cli/contactinit.go:177`; refresh, `internal/node/refresh.go:238` | each reads the card's root and leaf hash; a pending contact holds the floor until a chain arrives; a hand-passed card triggers the fetch | to do |
| a hosted implementation | not read for this proposal | the same | to do |
