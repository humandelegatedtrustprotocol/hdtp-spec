## 14. Certificates and key credentials

Two X.509 certificates, one rule about which leaf is newest, one answer for a caller holding an old key, and one signed object by which a leaf's key certifies the host's working keys. Everything a verifier needs is in what it is handed. A host fetches a chain in the two cases of §14.4 only, from the identity's own endpoint and by its root's fingerprint; there is no directory.

### 14.1 Profile

Both certificates are X.509 v3 (RFC 5280). The keys and signatures they may hold:

| Key | Algorithms |
|---|---|
| root | `id-MLDSA65-Ed25519-SHA512` (1.3.6.1.5.5.7.6.48) of RFC 10073: a 1,984-byte key, the ML-DSA-65 key then the Ed25519 key, and a 3,373-byte signature in the same order |
| leaf key, and a key of §14.6 | Ed25519 (RFC 8410), or ECDSA P-256 with SHA-256, the key written as its uncompressed point (RFC 5480, Section 2.2) |
| sealing key | X-Wing (MLKEM768-X25519, HPKE KEM `0x647a`): 1,216 bytes, the 1,184-byte ML-KEM-768 encapsulation key then the 32-byte X25519 public key |

A key has one encoding, so it has one SubjectPublicKeyInfo and one fingerprint (§2). A verifier **MUST** refuse an Ed25519 key of small order: one signature can verify under it for every message. An algorithm is added to this table by an enhancement proposal, and only so. From then on any leaf may carry it, whatever the leaf before it carried: nothing about the root or a pin changes, and no key's algorithm is ever negotiated in a call. A verifier **MUST** refuse a certificate with an algorithm it does not implement, so such a proposal also says how a host learns that a contact reads the new one, by a new member of the `get_card` result for example, whose absence means this table as it stands. A proposal can also end an algorithm, by a date after which every verifier refuses it.

Every certificate is signed by a root, so every certificate's `signatureAlgorithm` is `id-MLDSA65-Ed25519-SHA512`, with no parameters. A verifier takes the algorithm from the issuer's key, never from the certificate. The identifier inside the `tbsCertificate` and the outer one **MUST** be byte-equal, as RFC 5280, Section 4.1.1.2, requires. A signature verifies as RFC 10073 says, with an empty application context, and **MUST** be refused when either half fails.

A **key identifier** is the 32-byte SHA-256 of the SubjectPublicKeyInfo — the bytes a fingerprint (§2) encodes — used for `subjectKeyIdentifier` and `authorityKeyIdentifier` alike, so the leaf's issuer key identifier *is* the root's fingerprint.

| | Root | Leaf |
|---|---|---|
| issued by | itself | the root |
| `subject` | one `commonName`, a UTF8String of 1 to 64 characters, untrusted (§3) — the wallet fills it with the person's chosen name | the same form, untrusted |
| `issuer` | the bytes of its own `subject` | the bytes of the root's `subject` |
| `serialNumber` | random, at least 64 bits; for a keepsake root, derived (§2.3) | random, at least 64 bits |
| validity | `notBefore` at creation; `notAfter` `99991231235959Z`, RFC 5280's "no well-defined expiration", unless the person sets an end date for the identity, which may be any instant not before `notBefore` and which a wallet refuses when it has already passed | `notBefore` the later of one hour before issuance and one second after the previous `notBefore` this wallet gave a leaf of the platform — the wallet knows every leaf it issued, so a verifier whose clock runs a little behind still accepts, and no leaf is superseded by its own predecessor; `notAfter` at most 398 days after `notBefore`, **RECOMMENDED** one year, and no later than the root's `notAfter` |
| `basicConstraints` | critical; `cA` true; `pathLenConstraint` 0 | critical; `cA` false |
| `keyUsage` | critical; `keyCertSign` only | critical; `digitalSignature` only |
| `subjectAltName` | — | exactly one `uniformResourceIdentifier`: the endpoint, an `https` URL in RFC 3986 normal form — lowercase scheme and host, no default port, dot segments removed, percent-encoding uppercase and minimal, a non-empty path, no userinfo, query, fragment or trailing slash — the one string the host advertises and callers dial |
| `subjectKeyIdentifier` | its key identifier | its key identifier |
| `authorityKeyIdentifier` | — | the root's key identifier, and nothing else |
| sealing key | — | not critical: `HDTPSealingKey` |
| platform | — | not critical: `HDTPPlatform` |
| succession | — | not critical: `HDTPSuccession` |

The last three are HDTP's own extensions, each required in a leaf, once. Their object identifiers are to be assigned. In DER:

```
HDTPSealingKey ::= OCTET STRING (SIZE (1216))

HDTPPlatform ::= SEQUENCE {
    platformId  OCTET STRING (SIZE (16)),
    epoch       INTEGER (0..4294967295) }

HDTPSuccession ::= CHOICE {
    none        NULL,
    trustee [0] IMPLICIT SEQUENCE {
        record      OCTET STRING (SIZE (32)),  -- SHA-256 of the trustee's first record (§16.2)
        address     IA5String,                 -- its https URL, in the endpoint's normal form, at most 256 bytes
        lineage     OCTET STRING (SIZE (16)) } }
```

A **platform ID** and an **epoch** are the wallet's (§9). The **succession value** says who may move this identity to another root: nobody, or the trustee it names (§16). `none` is written out, so leaving the value off is no way to shed a trustee. A verifier **MUST** refuse a sealing key whose ML-KEM-768 half fails the modulus check of FIPS 203, Section 7.2, or whose X25519 half is a low-order point (§13.1).

A root of this profile is about 5.6 KB of DER, a leaf about 5.2 KB. A **chain** is the leaf followed by the root and nothing else; a verifier **MUST** refuse any other length.

The profile is exact. A certificate is not an HDTP certificate if it carries any of these:

- an extension not listed here, critical or not, a duplicated extension, or an extension of a leaf in a root;
- a name of another shape;
- a signature algorithm other than its issuer key's own;
- a validity field that is not a date that exists (`260230120000Z` is refused, not read as 2 March);
- an extension whose value is not the type given above or in RFC 5280 (a `keyUsage` that is not a BIT STRING, a `subjectAltName` that is not a SEQUENCE), or does not fill its OCTET STRING;
- a `basicConstraints` that is anything but DER's own three spellings of it: empty, `TRUE`, or `TRUE` and a path length read in full;
- a non-minimal DER length, or a byte after its end.

An exact profile closes the whole class of things one parser sees and another does not, rather than one instance at a time. There is no CRL, no OCSP and no policy: revocation is the next leaf (§14.3), and expiry is expiry.

### 14.2 Chain validation

A verifier handed a chain **MUST** apply these in order and **MUST** refuse at the first failure — `envelope_invalid` in an envelope, a failed fetch for a chain it fetched (§14.4):

1. The chain has exactly two certificates, and each matches §14.1 exactly — the first as a leaf, the second as a root: the fields, the algorithms, the extensions and their criticality, nothing more, in strict DER with nothing after the end. A single self-signed certificate is not a chain, and is refused: there is no root above it to pin.
2. The second is a root: self-signed, its signature verifying under its own key, `cA` true, `keyCertSign` set. Its key identifier is computed from its key as §14.1 defines, never read from the certificate, and its fingerprint is the identity. When the verifier already holds a fingerprint for the identity in question — from a pin, or from a card — the two **MUST** be equal.
3. The first is a leaf: its signature verifies under the root's key, its `issuer` is byte-equal to the root's `subject`, its `authorityKeyIdentifier` equals the root's computed key identifier, `cA` false, `digitalSignature` set.
4. The verifier's clock is not past the root's `notAfter`, and is within the leaf's `notBefore` and `notAfter`; the leaf's `notAfter − notBefore` is at most 398 days; and the leaf's `notAfter` **MUST NOT** be after the root's.
5. The leaf's `subjectAltName` holds exactly one URI, an `https` URL: the endpoint. When the verifier called or fetched, or judges a card, the address in question is the URL it dialed or the card's, and the URI **MUST** equal it byte for byte — both are the normal form of §14.1, so nothing is normalised at comparison time. A mismatch is a refusal, never a warning. In a call that came in, the address is the caller's own statement, and an endpoint other than the pinned one is §5.3's or §5.4's to judge. The address guard of §3 — no loopback, link-local or private host; never the verifier's own endpoint from a guest — applies before any dial.
6. The leaf's key is then the key that verifies this host's key credentials (§14.6), and its sealing key is the key to seal to. It verifies nothing else: an envelope or a card signed with the leaf's key itself is refused.

A verifier never trusts a host, a card, or a provider. It trusts the fingerprint it pinned and the rules above. The rules govern every chain; a sender seals its first call to the sealing key of a chain it judged against the card (§3), never to anything a card carries.

Rule 4 reads the root's `notAfter` and **never** its `notBefore`. The `notAfter` is the identity's end: a root without an end date carries `99991231235959Z` and never reaches it, and past an end date its person set, every chain under the root is refused. A leaf cannot outlive its root, and that bound is what ends a pinned leaf with its root in the small form of §13.2, which is judged against the pinned leaf alone. An end date is the person's own sunset for the identity, not a defence: whoever holds the root key can sign another root certificate for the same key with a later `notAfter`, and it carries the same fingerprint. The root's `notBefore` carries no trust, because what identifies the person is the fingerprint of the key and not a date the same key wrote. A verifier therefore **MUST NOT** refuse a chain on the root's `notBefore` — including a root whose `notBefore` is later than the leaf's, which is the ordinary case for a new identity, since §14.1 backdates a first leaf up to an hour for clock skew while the root was made minutes ago. RFC 5280 path validation leaves the dates of a self-signed trust anchor out of its checks, though some validators read them; so an implementation that reaches for a general X.509 path validator may accept a root past its `notAfter`, which HDTP refuses, or refuse chains a conforming HDTP implementation accepts, and a parser differential is a parser differential whichever direction it runs in (§14.1).

The 398-day ceiling is the verifier's rule, not the issuer's setting: a longer leaf is one every conforming contact refuses. How long a leaf lasts beneath it is the person's own decision, and a wallet asks them for it (§9.1). The ceiling is the one thing that withdraws a host's authority without anybody's cooperation, since a newer leaf outranks the old one only with contacts it reaches (§14.3).

### 14.3 The newest leaf wins

For each pinned identity a verifier keeps one entry per platform ID: the endpoint, the epoch, and the latest leaf it accepted. Leaves of one platform are ordered by epoch and then by `notBefore`. A leaf that comes earlier in that order than the pinned one is **superseded**, whatever its dates: a caller presenting it is answered as a blocked caller is — at the guest tier, with nothing recorded, shown to the owner or accepted — so that a host the person has left cannot come back as a request in their name; a result carrying it is `envelope_invalid`, and no request is sealed to it. A leaf that comes later, at the pinned endpoint, replaces the pinned one as it passes — a renewal; at another endpoint it is a new address (§5.3). Equal epoch, equal `notBefore` and an equal `tbsCertificate` is the pinned leaf, whatever the bytes of its signature, since whoever breaks one half of a hybrid can make another; a verifier **MUST** refuse a leaf that equals the pinned one in both and differs in its `tbsCertificate`, and one that comes later and carries the pinned leaf's key: a renewal brings fresh keys (§9), and one key id names one sealing key.

A leaf of one platform never supersedes, renews or moves another. A leaf whose platform ID the verifier has not seen is a new platform (§5.4). A verifier **MUST** keep at most 16 platforms for one identity, and **MUST** refuse a seventeenth until the leaf of one has expired.

**The succession value** is the identity's, not a platform's. A verifier keeps one with each pin and replaces it only as §16.7 says.

The rule is absolute. A newer leaf from the root takes priority the instant it is seen, whatever the validity of the older one: at that contact the older leaf is finished, however it is used afterwards, and nothing it does is the identity's. There is no grace period, because any delay would be time a compromised leaf keeps speaking. The one exception is a leaf from a new address that waits for the owner under `ask` (§5.3): it takes its place when the owner approves it. Only the root can produce a leaf that comes later, so no host can outrank the person, and a host that has been replaced can outrank nobody who has seen its replacement. What the rule cannot do is reach a contact that has seen nothing new: that contact goes on accepting the old leaf until its `notAfter` — the reason a leaf's validity is short, and the reason §9 requires a host that has been left to delete the key.

**A newer leaf arrives on use, and needs no poll.** The residual above is bounded by the leaf's own life rather than by a freshness sweep, and deliberately so: nothing here asks a verifier to go looking, except a host about to seal a call to an identity for which it holds no leaf it can seal to, which fetches the current chain once for that call (§14.4). The protocol already delivers a renewal at the moment it matters, which is when two parties actually exchange — a host carries its chain in its first envelope to each contact after a renewal (§13.2), an envelope sealed to a key the host no longer holds is answered `certificate_renewed` with the current chain (§14.4), and `get_card` carries the chain at the contact tier (§6.2). A contact that talks to an identity learns its current leaf by talking to it. A contact that never talks to it has nothing to learn, because it is not calling anyone.

What remains: an attacker holding a leaf key stolen from a host can certify a signing key of its own and call a contact that has not heard of the renewal, and that contact's pinned leaf *is* the stolen one, so it is accepted — until that leaf's `notAfter`. This is the leaf-key row of §14.5. What bounds it is the leaf's lifetime, which is the person's own choice (§2, §14.1): someone who wants a tighter window over a host they trust less signs a shorter leaf, and the ceiling of §14.2 is the longest that window can ever be. A revocation list would close the case at the cost this protocol declines to pay — a third party that learns who talks to whom, and a responder every conversation depends on reaching.

**Refresh.** An owner can ask their host to refresh one contact. The host calls that contact's `get_card` (§6.2), validates the chain it answers to the pinned root at the pinned endpoint (§14.2), checks the signed card (§3), and then takes the leaf by the rule above. A host refreshes only the contact its owner names, when the owner asks. A host **MUST NOT** treat an unanswered or failed refresh, or a failed chain fetch (§14.4), as a reason to refuse a contact or to un-pin one: an endpoint that is down, slow, or behind a network the host cannot reach at that moment is not a compromised endpoint, and a rule that turned unreachability into revocation would let any carrier disconnect two people by dropping one request. The pin stands, and the leaf's `notAfter` remains the only deadline that refuses on its own. The root signs the epoch and the `notBefore` that order the leaves, and the wallet keeps them increasing across the leaves it issues for a platform (§14.1).

### 14.4 `certificate_renewed` and the current chain

An endpoint **MUST** keep the key identifiers of every leaf it has held for an identity it still serves — fingerprints, never keys past their `notAfter`. An envelope whose `kid` names one of them and no key it still holds is answered, in plaintext, with `certificate_renewed` and data `{"chain": [leaf, root]}`: the identity's current chain at this endpoint. The caller validates it (§14.2) against the root it holds and the address it dialed, updates its pin, and re-seals. A `kid` the endpoint never held is `envelope_invalid` with nothing attached — which is also what an identity that has left gets at its old address, because a host that has been left keeps nothing (§9). When that key was of a leaf under a former root of the identity, the data hold `switch` too (§16.5). The answer proves nothing by itself; only the chain's validation does, and a forged one fails rule 2. A caller **MUST** follow `certificate_renewed` at most once per call, and only when the chain it carries is newer than or equal to its pin (§14.3), or a `switch` accounts for another root: an older chain, a chain to another root, or a chain naming another address is discarded and the call fails as it would have. A `kid` this endpoint holds for a *different* identity is `envelope_invalid`, never opened and never answered with a chain, so that on a provider serving many identities from one origin no identity's key answers at another's path.

**The current chain, fetched.** The same chain is answered to whoever names the identity's root at its endpoint, by an HTTPS `GET` of the endpoint followed by `/chain/` and the root's fingerprint in the one spelling of §2: for the endpoint `https://agent.alina.example/mcp`, the URL `https://agent.alina.example/mcp/chain/sha256:…`. An endpoint **MUST** answer such a request, when the fingerprint is the root of an identity it serves at that endpoint, with status `200`, `Content-Type: application/hdtp-chain+json`, `Cache-Control: no-store`, and a body of exactly `{"chain": [leaf, root]}`, the one `certificate_renewed` carries. When the fingerprint is a former root of such an identity (§16), the chain is the identity's current one, and the body holds one member more, `switch`: the switch whose `from` is the root named (§16.5). Whoever knew the old root there can so learn the new one. An endpoint **MUST** answer every other request at a path under its `/chain/` with one refusal, status `404` and an empty body, the same in every case: a fingerprint it does not serve, one it serves at another endpoint, one not in the spelling of §2, an identity that has left, a method other than `GET`. An endpoint **MUST** count each request at that path against the budget of its source address (§12) before it reads the fingerprint, and **MUST** answer a source over budget with status `429` and `Retry-After` in whole seconds, at least 1. It **MUST NOT** answer the route with `Access-Control-Allow-Origin`. The route is not a tool: `tools/list` does not name it, and it changes no tier (§6.1).

**When a host fetches.** A host **MUST** fetch an identity's chain only when it is about to seal a call to that identity and holds no leaf for it that it can seal to — none, one past its `notAfter`, or one that this call was just answered `envelope_invalid` for in plaintext — or when it checks a move to a new root (§16.5), and **MUST NOT** fetch more than once for one call or one check. A responder never needs to: the request it answers carries the caller's chain, or names a leaf the responder holds, or is answered `chain_required` (§13.2).

**How a host fetches.** The fetch **MUST** be made by the host that is about to seal, and never by opening the address in a web browser: an application that reads a card on a person's device hands it to that host, so that nothing reaches the endpoint from the person's device. Before it dials, the host **MUST** apply the address guard of §3 to the endpoint's host, dial only an address that passed it, and follow no redirect. The fetch **MUST NOT** carry a credential: no client certificate, no cookie, no `Authorization`. The host **MUST** bound the whole fetch by a timeout of its own, **RECOMMENDED** at five seconds, and **MUST** stop reading at four times the certificate bound of §12, counted in bytes read; a longer answer is a failed fetch.

**What a host does with the answer.** The host **MUST** read the body as an object of exactly the members above, `chain` an array of exactly two strings in canonical base64url, and **MUST** validate the chain by §14.2 against the root it named and the endpoint it fetched from; it then takes the leaf by §14.3. An older chain, a chain to another root, a chain naming another address, and any other answer are a failed fetch, unless a `switch` accounts for the other root (§16.5). A fetched chain is never a new address (§5.3) or a new platform (§5.4) of a contact already pinned with a leaf. A failed fetch changes nothing: the pin stands, and the call fails as it would have.

### 14.5 Compromise cases

What an attacker can hold, what stops each, and what each still costs. Every row names rules that live elsewhere in this document; the table is the checklist, not a new mechanism.

| The attacker holds | What stops it | What remains |
|---|---|---|
| **The root**, from a stolen and opened wallet record or backup file, or a keepsake's card that was found, photographed or typed into a fake page | Nothing cryptographic: whoever holds the root is the person. What makes the theft hard is the passphrase and memory-hard derivation, the hardware wrap, the wallet's own window, and the deliberate act asked again for a new endpoint or platform (§9). What lets contacts notice is `ask` and the event shown under `auto` (§5.3). Where the person had named a trustee, the thief cannot change or drop it, and the trustee moves the identity to a root the thief does not hold (§16), at a contact the thief has made contested only once its owner agrees (§16.7) | with a trustee, what the thief did until the move reached each contact. Without one, a new identity, re-shared over human channels: two parties holding one root cannot be told apart, and the thief may name a trustee of their own (§16.8) |
| **A quantum computer**, against a root's public key | The root's signature needs both halves broken (§2) | nothing while ML-DSA-65 stands. A classical root of an earlier generation has no such defence, which is why its move has a closing date (§16.6) |
| **A quantum computer**, against a leaf key or a key it certifies | Those keys are classical, and die with their credential or their leaf; a platform moves to another algorithm at its next leaf (§14.1) | speaking as the host for that long. Nothing recorded opens: sealing is hybrid (§13.1) |
| **A leaf key**, from a host | It is named for one platform and one address, can claim no other, and can neither issue a leaf nor move; a renewal outranks it with every contact it reaches (§14.3), and a reset ends every credential it signed there (§9); a leaf expires within the span the person chose, at most 398 days | contacts that exchange nothing until then: the thief certifies a signing key and calls them as the person, from anywhere |
| **A sealing key**, from a host | It signs nothing. It is fresh with every leaf and destroyed at that leaf's `notAfter` (§9) | every envelope recorded to it opens (§13.5) |
| **A signing key**, from a host | Its credential's `exp`, 24 hours recommended and 30 days at most, and the next renewal or reset; it cannot certify, issue or open | envelopes, cards and receipts in the host's name until then |
| **A rogue platform**, one of several hosts | Its leaf names one platform ID, which only the wallet assigns; it cannot renew, move or supersede a sibling, nor raise its own epoch. After it calls `remove_contact`, the sibling is met under `ask` for 30 days (§5.3) | what it does within its own platform until the person leaves or resets it — reads, sends, removes contacts, refuses to renew |
| **A former host's leaf**, still valid after a move | Newest leaf wins with every contact reached; the new host calls `update_contact` at every contact before the old host is told; the 30 days a receiver keeps a removed root defeat a host that calls `remove_contact` at every contact as it leaves (§5.3); a later holder of the old address (which a host frees 24 hours after the identity leaves it) that is another root is never auto-accepted by a contact that pinned the address for this one (§5); the duty to delete, audited (§9) | contacts the new host never reached, until the leaf expires |
| **An agent key** | Its credential's `exp` and its grant's `exp` (a day at most, an hour recommended); it reaches only the grant's recipients, only within the intersection of §15.5, only where `accept_delegated` admits it | calls within that grant until it ends; every one leaves a receipt at both sides |
| **A delegation key** | It signs first grants only, each at most a day; the next renewal or a reset ends its credential | grants to agents of its platform, to contacts that accept them, until then |
| **A compromised subagent** | Its sub-grant is no wider than its parent, and `depth` stops further links (§15.2) | what its own grant allows, until it ends |
| **A forged receipt** | It must verify under the receiver's signing key and chain (§15.6) | nothing; a receiver that signs none leaves the call unconfirmed |
| **A deceived trustee**: a forger passes the document check | The person is told on every channel they enrolled when a case opens and when it is signed; the same trustee signs a corrective move (§16.8) | every contact the move reached followed the forger, with what was sent in between |
| **A trustee's current key** | The next key is committed in advance and kept offline, and outranks the stolen one once used (§16.3) | moves signed until then, undone only by a corrective move |
| **A trustee showing two faces**: different answers to different contacts | A contact that holds both, or a statement its fresh answer contradicts, follows neither and asks its owner (§16.5) | done consistently per contact, nothing detects it |
| **The sign-up page**, keeping the root it made | The ceremony runs where the page cannot read, open-source and integrity-pinned (§9); a page that derives its root (§2.1) never has one to keep; a person who will not trust it brings a wallet | the same trust as any web wallet, for the seconds it signs, or for as long as it runs when it is given a keepsake |
| **A CSR** for an address or a platform of the attacker's choosing | The wallet shows the endpoint, the asking origin, and whether the host is new; verifies proof of possession of the leaf key; assigns the platform ID itself and takes no succession value from a request; demands a deliberate act for a new endpoint or platform, or when another site than before asks (§9) | a person who signs what they did not read; a CSR whose sealing key its host does not hold, which harms that host alone |
| **The wire**, as a carrier or edge | Every call sealed; no sender named outside the ciphertext (§13.1) | messages tied to one recipient leaf for its life; a sender whose signing key the carrier already holds can be tested for (§13.5); no forward secrecy; an unsealed `tools/list`, which shows a guest's list |
| **A recording of the wire**, read later with a quantum computer | Hybrid sealing (§13.1), and a hybrid key exchange on every peer link (§2) | addresses, timing and sizes |
| **A certificate** that reads one way to one parser and another to the next | The exact profile and strict DER of §14.1: nothing unlisted, nothing duplicated, nothing trailing, the declared algorithm the issuer key's own | nothing |
| **A forged or replayed `certificate_renewed`**, or a forged answer to a chain fetch | Validation to the caller's own pin or to the root it named, the newest-leaf rule, the dialed address, one follow or one fetch per call (§14.4) | nothing |
| **A list of fingerprints**, asked one by one at an endpoint | The fetch answers only for an identity served there; every other request gets one refusal; the source budget (§12, §14.4) | that a root is served at the address its own cards already name |
| **A card** naming a hostile, internal, or borrowed address, or altered in transit | The address guard at intake, before every dial and before every fetch, with no redirect followed (§3, §14.4); a chain that does not match the card is refused; a guest at an address that belongs or lately belonged to a pinned contact is never auto-accepted and is shown beside that contact's name (§5) | a person who approves a stranger whose card wears a friend's name at a fresh address |
| **Free roots**, flooding `request_contact`, or guessed fingerprints in the small form | Two guest tools, rate-limited by root and by address (§12); human approval; invites with expiry and uses. A guessed fingerprint gets `chain_required` whatever it guessed, moves no state, and spends the source's guest budget | a flood still costs the receiver the work of refusing it, now with a hybrid signature to verify |
| **A planted row**, in an export from a former host | No key enters, and a file carrying anything unexpected is refused whole (§9.2); the person sees every contact before one is written; an imported leaf never replaces a pin the host validated itself; the import ends with a new leaf from the person's wallet (§9.2) | a row the person did not notice in the review, recognised as a contact until they remove it; a removed thread the person never had, shown with its root and labelled removed, which never becomes a contact |
| **An unlocked wallet**, driven by a page | Signing only from the wallet's own window after a click; a deliberate act again for a new endpoint or platform, or when another site than before asks (§9); a root proves possession over bytes that can never be a certificate (§2.2) | a renewal asked from the origin that holds the platform already |

### 14.6 Key credentials and signed objects

**One form.** Every signed object but a certificate, an envelope and a card is a compact JWS (RFC 7515) of one shape, so an implementation has one parser for all of them:

- The header is exactly `alg`, `kid` and `typ`. `typ` names the object, and a verifier checks it first. `alg` is `Ed25519` (RFC 9864) for an Ed25519 key, `ES256` for a P-256 key, whose signature is then R followed by S, 64 bytes (RFC 7518, Section 3.4), and not the DER of §13.1, and `id-MLDSA65-Ed25519-SHA512` for a trustee's key (§16.3); a verifier takes the algorithm from the key and refuses a header that says another.
- Header and claims are canonical JSON (RFC 8785, as §13.1 uses), and each part is base64url in its one canonical spelling (§13.1).
- A verifier **MUST** refuse a header or claim not listed for the object, a listed one that is absent unless it is marked optional, a repeated member, and a value of another type: nothing is ignored.
- Times are integer Unix seconds. Hashes, thumbprints and random ids are base64url without padding. A key is a JWK (RFC 7517, and RFC 8037 for Ed25519) of its required public members only, and its thumbprint is RFC 7638's with SHA-256.

| `typ` | Object | Signed by |
|---|---|---|
| `hdtp-key+jws` | a key credential | the leaf key |
| `hdtp-grant+jws` | a grant (§15.2) | the delegation key, or an agent key |
| `hdtp-receipt+jws` | a receipt (§15.6) | the signing key |
| `hdtp-switch+jws` and the others of §16.3 | a trustee's statements | the trustee's key |

**A key credential** certifies one key of a host for one purpose. Its `kid` is the base64url of the leaf's key identifier (§14.1), and its claims are:

| Claim | |
|---|---|
| `root` | the root's fingerprint |
| `platform`, `epoch` | the platform ID, base64url, and the epoch, as the leaf has them |
| `purpose` | `sign`, `delegate` or `agent` (§2) |
| `agent` | with purpose `agent` and with no other: 16 random bytes that name the agent (§15.1) |
| `key` | the certified public key, Ed25519 or P-256 |
| `nbf`, `exp` | `exp − nbf` at most 30 days, **RECOMMENDED** 24 hours; `exp` no later than the leaf's `notAfter` |
| `jti` | 16 random bytes |

A credential is judged under one leaf: the leaf of the chain it comes with, or the held leaf that `leaf` names (§13.2). A verifier **MUST** accept it only when that leaf is valid (§14.2), its `kid` names that leaf, `root`, `platform` and `epoch` are that leaf's, the signature verifies under that leaf's key, the purpose is the one the use requires, and its clock is within `nbf` and `exp` with no more than 60 seconds of skew. A credential issued under an earlier leaf so ends with it, whatever its own dates: it verifies only beside that leaf, which §14.3 then judges. A verifier **MAY** keep the result of that check until the credential's `exp` or the leaf's end, whichever comes first, and skip the signature when the same bytes return.

A host **MUST** make a fresh key for every credential and destroy it with that credential, so that a copied key ends there. When its leaf renews it **MUST** therefore make new keys and credentials for all it does, and use them from the moment it serves the new leaf. Issuing one is a signature by the host's own key and no ceremony for the person. A host that keeps the leaf key in a key store asks the store about once a day for each purpose and agent.

---

