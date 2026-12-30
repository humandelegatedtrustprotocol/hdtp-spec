# SEP-0018: Platforms, and a key for each purpose

| | |
|---|---|
| Status | Accepted (by the owner, 2026-12-27) |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-16 |
| Target | 2.0 |

## Summary

A person's root may authorise several hosting **platforms** at once. Each platform has a stable,
random **platform ID** that the wallet assigns and the root signs into the platform's hosting leaf,
with a **platform epoch** that only the person can advance. The rule that the newest leaf wins (§14.3)
applies per (root, platform), so a renewal or a move on one platform never supersedes another, and the
person can leave or reset one platform without touching the rest. A 2.0 hosting leaf then stops doing
everything: its key **issues** short-lived, purpose-restricted **key credentials** for the keys that do
the work (signing first; agent and delegation keys in the next SEP), and mTLS, where a deployment
wants it, uses a separate TLS leaf whose key signs nothing an HDTP verifier reads. The sealing key is
the one SEP-0007 already proposes. The SEP also defines signed **endpoint descriptors** for addresses
other than the MCP endpoint, sets how long a retired sealing key is kept apart from how long a signing
key lives, and states the one way an agent moves between platforms: by the person's act, with new
credentials, inheriting nothing. It is milestone M2 of SEP-0015 and changes the wire.

## Motivation

Issue #77, parts 1 and 2. Under 1.0 a wallet issues one live leaf per identity (§9) and a contact
reads a second leaf as a move (§5.3, §14.3), so a person cannot keep a personal agent on one provider
and a business agent on another without becoming two strangers to their contacts. And one leaf key
signs envelopes, seals, and authenticates TLS (§13.5), so whatever holds that key, a TLS terminator
included, holds all of the host's authority, and the only way to rotate any of it is a wallet ceremony.

The changes here are the foundation the rest of 2.0 stands on: agent authority and delegation
(SEP-0015, M3) hang off a platform's hosting key, and revocation (M4) names platforms and epochs.

## Specification changes

### Platforms (§2, §9)

> A **platform** is one hosting relationship between a person and a host. The wallet gives each
> platform a **platform ID** of 16 random bytes when it first issues a leaf for it, and records it in
> its ledger with the endpoint. A platform ID is an identifier, never a name: the leaf's
> `commonName` stays an untrusted display name (§3). A wallet **MUST NOT** issue a platform ID that a
> CSR asks for; it chooses the ID, and it issues an existing platform's ID only for a renewal at the
> same endpoint or, by the person's deliberate act, a move of that platform to a new endpoint (§9).
>
> Each platform has an **epoch**, an integer from 0, that the wallet raises by one when the person
> **resets** the platform: after a suspected compromise of its host, or to end at once every credential
> the platform's key has issued. A renewal keeps the epoch. A verifier that has accepted a leaf for a
> platform at epoch *e* **MUST** refuse every leaf, credential and descriptor of that platform at an
> epoch below *e*.

### The leaf (§14.1)

A 2.0 leaf carries one new extension, non-critical, exactly once:

```
HDTPPlatform ::= SEQUENCE {
    platformId  OCTET STRING (SIZE (16)),
    epoch       INTEGER (0..4294967295),
    purpose     ENUMERATED { host (0), tls (1) } }
```

| | Hosting leaf (purpose `host`) | TLS leaf (purpose `tls`) |
|---|---|---|
| `keyUsage` | critical; `digitalSignature` | critical; `digitalSignature` |
| `extendedKeyUsage` | absent | `serverAuth`, `clientAuth` |
| HDTP platform extension | `purpose` host | `purpose` tls, same `platformId` and `epoch` as the platform's hosting leaf |
| SEP-0007 sealing-key extension | present | absent |
| `subjectAltName` | as 1.0 | as 1.0, the same endpoint |

Everything else in §14.1 stands, including the exact profile: the 2.0 profile lists these extensions,
and refuses a leaf that carries one in the wrong place. The OID is to be assigned under the same arc
as SEP-0007's.

### The newest leaf wins, per platform (§14.3)

> A verifier keeps, for each pinned identity, one entry per platform ID: the endpoint, the epoch, and
> the latest hosting leaf it accepted. Leaves are ordered by (epoch, `notBefore`). The rules of §14.3
> apply within one entry exactly as they apply to the identity today; a leaf of one platform never
> supersedes, renews or moves another. A verifier **MUST** keep at most 16 platforms per identity and
> **MUST** refuse a seventeenth until one has expired; a person needs more only by mistake or under
> attack.
>
> A leaf whose platform ID a verifier has not seen is a **new platform** of a pinned identity. It is
> handled as a new address is (§5.3) under the owner's `accept_new_hosts` setting, and shown to the
> owner as its own event ("Alina is now also hosted at …"), never merged with a move.

A TLS leaf is tracked beside its platform's hosting leaf by the same rules, and grants nothing beyond
the TLS session it authenticates: a verifier **MUST NOT** accept a signature, a seal or a credential
under a TLS leaf's key.

### Leaving or resetting one platform (§9)

Leaving a platform is §9's leaving, for that platform only: its host destroys its keys and records, the
leaf runs out, and no sibling platform changes. A **reset** is the wallet issuing the platform's host a
new leaf at epoch + 1; the host then re-issues every credential it holds. Every contact that sees the
new leaf refuses everything bound to the old epoch at once. A renewal also ends the old leaf's
credentials, since they no longer chain to the leaf a verifier holds (below); what a reset adds is
that a verifier refuses every leaf, credential and descriptor of a lower epoch whatever its dates,
so nothing the old hosting key signed, before or after the reset, can come back, and a descriptor's
sequence (below) starts again. A reset reaches only contacts that
talk to the platform after it, as a renewal does (§14.3); signed revocation (SEP-0015, M4) is what will
reach the rest.

### Key credentials (§13, and a new section of §14)

A hosting leaf's key signs one kind of object: a **key credential**, which certifies another key of the
same host for one purpose. It is a compact JWS (RFC 7515) of one shape, the same shape family as
SEP-0012's statement:

| Header | |
|---|---|
| `alg` | `EdDSA` or `ES256`, the hosting leaf key's own; a verifier takes the algorithm from the key |
| `typ` | `hdtp-key+jws` |
| `kid` | the hosting leaf's key identifier (§14.1) |

| Claim | |
|---|---|
| `root` | the root's fingerprint |
| `platform` | the platform ID, base64url |
| `epoch` | the platform's epoch |
| `purpose` | `sign` in this SEP; `agent` and `delegate` are reserved for SEP-0015's M3 |
| `key` | the certified public key as a JWK (RFC 7517), Ed25519 or P-256 |
| `nbf`, `exp` | integer seconds; `exp − nbf` at most 30 days, **RECOMMENDED** 24 hours; `exp` no later than the hosting leaf's `notAfter` |
| `jti` | 16 random bytes, base64url |

The claims are canonical JSON (RFC 8785), as §13.1 already uses. A key credential always travels with
the chain of the leaf that issued it. A verifier first applies §14.3 to that leaf, so a credential that
arrives with a renewal updates the pin; it then accepts the credential only when its `kid` names the
leaf it now holds for that platform, the epoch is that platform's current one, the signature verifies
under that leaf's key, the purpose is the one the use requires, and the time is within `nbf` and
`exp`. A credential issued by an earlier leaf of the platform is refused, even within its own `nbf`
and `exp`. A host therefore **MUST** issue new credentials for every key it holds when its hosting
leaf renews, and use them from the moment it serves the new leaf; issuing one is a signature, not a
wallet ceremony. Unknown claims are refused, not ignored.

In 2.0 a `sign` key makes every signature a host's peers verify: an envelope's `sig` (§13.1), a card's
`card_sig` (§3), and a statement under SEP-0012. Each travels with that key's credential beside the
chain: in an envelope's sender certificates (§13.2), and wherever a card is served (`get_card`,
`redeem_invite`, the invite landing of §4) as a new member `card_cred` beside `card_sig` and `chain`.
A verifier of a card validates the chain (§14.2), then the credential, then `card_sig` under the
credential's key; a refresh (§14.3) does the same. The hosting leaf's key **MUST NOT** sign envelopes,
cards, requests or statements, and **MUST NOT** be held by a TLS terminator. A host **SHOULD** keep it apart
from the keys it certifies: in a hardware or cloud key store where it has one, and at least never in
the process that serves requests.

### Endpoint descriptors (§3, §9)

The hosting leaf's `subjectAltName` stays the platform's one MCP endpoint. A platform that also serves
another protocol publishes a **descriptor**, a compact JWS signed by the hosting leaf's key, with
`typ` `hdtp-endpoint+jws` and the claims `root`, `platform`, `epoch`, `protocol` (`a2a` is the first
value; the registry is SEP-0015's M6), `endpoint` (an `https` URL in §14.1's normal form, under the
same address guard as §3), `seq` (an integer that only increases), `nbf` and `exp` (at most the hosting
leaf's `notAfter`). Descriptors are ordered by (`epoch`, `seq`): a verifier keeps, per (root, platform,
protocol), the highest pair it has seen and refuses a lower one, so a descriptor at a new epoch
replaces any of an older epoch whatever its `seq`, and a sequence the old key pushed high before a
reset holds nothing back after it. A descriptor grants nothing: it says where a platform answers, and every call there
still proves its keys.

### Sealing keys and their retirement (§9, §13.5)

The sealing key is SEP-0007's, in the hosting leaf. This SEP adds how long it is kept, apart from how
long anything signs: a host **MUST** keep a superseded sealing key to open envelopes sealed to it until
its leaf's `notAfter`, as §9 says today, and **MUST NOT** keep it a moment longer, whatever a signing
key's or a credential's lifetime. A host **MUST NOT** back a sealing key up outside the key store that
holds it, and **MUST** destroy it on a reset or a departure as it destroys the leaf's key. §13.5's
statement that sealing has no forward secrecy stands: a shorter leaf is still the only bound.

### Moving an agent between platforms

Agents are SEP-0015's M3; this SEP fixes the one rule that platforms impose on them. An agent belongs to
one platform. Moving it to another platform is the person's act, in the wallet: the new platform issues
the agent new keys and new credentials under its own hosting key, and nothing the old platform issued
carries across or is accepted for it. Its conversations travel by the export of §9.2, which already
carries no key material. Whether contacts see the moved agent as the same agent is a question for M3.

## Wire

A generation, carried by whichever 2.0 SEP is accepted first (SEP-0007 as drafted): `X-HDTP-VERSION`,
`v` and `hdtp_export` move to 2. New: the leaf extension, the TLS leaf, key credentials, descriptors,
`card_cred` beside `card_sig` wherever a card is served,
an envelope's sender certificates carrying a key credential.

**1.0 contacts.** A 1.0 verifier refuses a 2.0 leaf (§14.1's exact profile). A person who keeps 1.0
contacts therefore names, in the wallet, one platform as the **1.0 platform**, and that platform's host
also holds a 1.0 leaf at its endpoint, which it shows only to 1.0 contacts. A 2.0 verifier that holds a
2.0 hosting leaf for an identity **MUST** refuse that identity's 1.0 leaves, so a stolen 1.0 leaf can
never add a platform at a 2.0 contact. The 1.0 leaf's key is the 1.0 single key, with 1.0's limits, and
§14.5 keeps its 1.0 rows for it until 1.0 support ends.

## Security

New rows for §14.5:

| The attacker holds | What stops it | What remains |
|---|---|---|
| **A rogue platform** | Its leaf names one platform ID, which only the wallet assigns; it cannot renew, move or supersede a sibling, nor raise its own epoch | what it does within its own platform until the person leaves or resets it |
| **A hosting leaf key** | Renewal and reset as §14.3; a reset ends every credential it issued at each contact that sees the new epoch | contacts that hear nothing keep accepting it until its `notAfter`; signed revocation (M4) narrows this |
| **A signing key** | Its credential's `exp`, 24 hours recommended and 30 days at most, and the next renewal or reset; it cannot issue or seal | envelopes, cards and statements in its name until then, at contacts that see neither |
| **A TLS leaf key**, from a terminator | It authenticates a TLS session and nothing else; no HDTP verifier accepts its signature | a TLS session at that endpoint until its `notAfter` |
| **A CSR asking for another platform's ID** | The wallet assigns IDs and never takes one from a CSR | nothing |

Domain separation: every JWS here has its own `typ`, and a verifier checks it before anything else, so
a key credential can never be read as a descriptor, a statement (SEP-0012) or a grant (M3).

Metadata: platform IDs are stable and appear in every 2.0 chain, so a contact can tell a person's
platforms apart, which is the point, and can count them, which is a cost. A person who does not want two
contacts to link two platforms needs two identities, as today.

## Alternatives

- **Subordinate X.509 CAs per platform.** Rejected by issue #77 and here: a CA under the person's root
  that a host holds can issue anything, and path validation for it is the class of parser divergence
  §14.1 exists to close.
- **One root per platform.** The person is two strangers to every contact; it is what 1.0 forces today.
- **Platform ID chosen by the host.** A host could then claim a sibling's ID; only the wallet can make
  it unforgeable.
- **Keep one leaf key and add only platforms.** Simpler, but leaves TLS terminators holding signing
  authority, and gives M3 no issuing key to hang agent credentials from.

## Open questions

1. Is a separate TLS leaf worth a second wallet ceremony per renewal, or should 2.0 drop HDTP-chain
   mTLS and leave mTLS to ordinary certificates that grant nothing?
2. The 16-platform ceiling.
3. Which platform does a contact write to when a person has several: the card's, the one the
   conversation started on, or one the person marks as primary?
4. Should a reset also be deliverable without talking to the platform, for example by the wallet
   calling contacts itself? This overlaps M4 (revocation delivery).
5. JWS or COSE for key credentials, decided once for SEP-0012, this SEP and M3 together.

## As the 2.0 draft takes it

The compiled 2.0 draft (branch `hdtp-2.0`, `docs/2.0-compile-notes.md`) takes this SEP as sections 2,
5.4, 9, 14.3 and 14.6, with these changes:

- No 1.0 platform and no 1.0 leaf beside 2.0: the owner decided on 2026-12-24 that compatibility with
  1.x is no constraint, and an identity moves to 2.0 once, by a trustee's hand-over (choice 1).
- The TLS leaf is dropped, which answers open question 1: the owner dropped mTLS on 2026-12-27, so
  endpoints use an ordinary web certificate and the purpose `tls` is not defined (choice 3).
- Endpoint descriptors are left out until the A2A binding they serve is written (choice 12).
- `card_sig`, `card_cred` and the chain come with a card on the invite landing only: inside an envelope its own signature covers the card.
- Open question 3 is proposed there, still open: a conversation stays on the platform where it was
  last used, and a new one goes to the first platform pinned until the owner changes it (choice 15).
- Open question 5 is answered: JWS, one parser for every signed object (SEP-0019).
- A host makes a fresh key for every credential, where this SEP has it certify again the keys it holds
  (section 14.6).
- A key credential of purpose `agent` carries the claim `agent`, and only that purpose does (SEP-0019,
  choice 13). `EdDSA` is written `Ed25519` (RFC 9864, choice 20).
- A trustee's move pins the platform it arrives with; the others are met again as new platforms
  (choice 16). A wallet restored from its backup can rebuild its ledger from the platform's own chain
  (choice 33).
- The epoch and the reset are left out: `notBefore` already orders a platform's leaves, and a credential ends with the leaf that signed it, so a renewal done at once does what a reset did.

## Evidence

To come before release: DER and size vectors for both leaves with the extension, key credential and
descriptor vectors (valid, and refused for each rule), intrusion scenarios for each new §14.5 row, and
a wallet and gateway branch serving two platforms to one contact alongside a 1.0 contact.
