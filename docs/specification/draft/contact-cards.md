## 3. Contact cards (vCard)

An HDTP contact card is a standard **vCard 4.0** (RFC 6350) with six extension properties, so it can be sent as a file, in a message or as a QR code, like any other contact:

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
X-HDTP-LEAF-NOT-BEFORE:2027-01-04T00:00:00Z
X-HDTP-SUCCESSION:none
END:VCARD
```

Every property is required, once:

| Property | Meaning |
|---|---|
| `X-HDTP-VERSION` | Protocol major version: `2`, and nothing else. A card naming another major is refused `bad_request` |
| `X-HDTP-ROOT` | The identity: the root's fingerprint (§2), in its one spelling |
| `X-HDTP-ENDPOINT` | The endpoint of the leaf named below, in the normal form of §14.1. It says where to reach the identity and where to fetch its chain, and carries no authority of its own |
| `X-HDTP-LEAF` | `sha256:` and the base64url of the SHA-256 of the DER of the leaf current when the card was written: the whole certificate and not its key, in the spelling of a fingerprint (§2) |
| `X-HDTP-LEAF-NOT-BEFORE` | That leaf's `notBefore`, as an RFC 3339 date-time in UTC with seconds and `Z`, and no fraction |
| `X-HDTP-SUCCESSION` | That leaf's succession value (§14.1) as text: `none`, or `trustee;` followed by the base64url of the trustee's 32-byte record hash, `;`, the trustee's address, `;`, and the base64url of the 16-byte lineage id. After `trustee;` a reader splits it at the first `;` and the last, so an address that holds a `;` still reads |

A card carries no certificate and no key, so it stays under a kilobyte: about 300 to 450 bytes before a telephone number or an address is added, a QR a phone reads from a screen or a print. The chain, about 11 KB, arrives with the first exchange or is fetched (§14.4). An implementation **MUST NOT** write any other `X-HDTP-*` property, and **MUST** preserve and ignore any it reads — a certificate, a key, a gateway: a key comes only from a chain judged against the card, and there is no gateway.

**What a card anchors** is the **root fingerprint** and the **endpoint**, and, as a floor, the leaf that was current when it was written. *Pinning* a card means recording the root, the endpoint, the leaf's hash and its `notBefore`, and the succession value (§14.3). Trust in them equals trust in the channel that carried the card. Nothing is sealed to an identity until a chain has been judged against the card. A receiver **MUST** judge the first chain it takes for a card's identity as follows, and **MUST** take no leaf from it and seal nothing when it fails:

1. the chain validates (§14.2), with the card's `X-HDTP-ROOT` as the fingerprint held and `X-HDTP-ENDPOINT` as the address in question;
2. a leaf whose `notBefore` is earlier than the card's `X-HDTP-LEAF-NOT-BEFORE` is refused;
3. a leaf whose `notBefore` equals it is accepted only if its certificate hashes to `X-HDTP-LEAF` and its succession value is the one `X-HDTP-SUCCESSION` gives;
4. a leaf whose `notBefore` is later is accepted, as a renewal is (§14.3), and its succession value is pinned in the place of one that only a card gave.

The chain comes with the invite landing (§4), with a call the identity makes, or from the endpoint by the fetch of §14.4. A card whose leaf has expired is still a valid bootstrap for that root at that address: the chain it brings is newer. Where a fetched chain fails, nothing goes on the wire, and the receiver tells its owner that the card and the endpoint disagree. A chain that comes with a `switch` from the card's root is judged by §16.5 instead of these rules, the card standing for a pin, and is taken only when the owner agrees, shown the new root's fingerprint and the trustee's address: no leaf has proved the trustee that a card names.

**A card that comes with a chain** **MUST** name that chain: its `X-HDTP-ROOT` is the chain's root fingerprint, its `X-HDTP-LEAF` the hash of the chain's leaf, and its `X-HDTP-ENDPOINT`, `X-HDTP-LEAF-NOT-BEFORE` and `X-HDTP-SUCCESSION` that leaf's. The rule holds for a card a server serves and for a card a caller passes as an argument, which is checked against the chain that proved the call.

**A signed card.** A card served outside an envelope, which is on the invite landing (§4) and nowhere else, comes with three members: `card_sig`, `card_cred` and `chain`. `card_sig` is the signature of the host's signing key over the UTF-8 bytes of the card text exactly as sent, line breaks included, in the encodings of §13.1, as base64url without padding. `card_cred` is that key's credential of purpose `sign` (§14.6). A receiver validates the chain (§14.2), checks that the card names it, verifies the credential under the chain's leaf, and verifies `card_sig` under the credential's key over the card text it received. Inside an envelope a card stands alone: the envelope's signature covers it, and it is checked against the chain that proved the envelope.

**`FN` is the sender's own claim, and carries no authority.** The identity is the
root's fingerprint; the name beside it is whatever the card's author typed, and so
is the `commonName` inside a certificate. Two contacts may therefore carry the
same `FN` — usually because two people really are called the same thing,
occasionally because one of them chose it. A receiving implementation **MUST NOT**
treat `FN` as identifying, and **SHOULD NOT** present it as a contact's whole
identity: where two pinned contacts render alike, show the fingerprint alongside.
Implementations **SHOULD** also let the owner assign their own local name for a
contact, which is the only name no peer can influence.

`FN`, and a `display_name` or `contact_display_name` an export carries (§9.2), is untrusted display input: a receiver **MUST** strip control and bidirectional-format characters from it before rendering it, **SHOULD** cap its length, and **SHOULD** fold confusable scripts when deciding whether two names collide. None of this is wire-visible — a card is accepted or rejected on its six properties and the chain judged against them, never on its name.

Intake is strict exactly where identity or reachability is at stake. A receiver **MUST** reject, with `bad_request`, a card that lacks one of the six properties or carries one twice; whose `X-HDTP-ROOT` or `X-HDTP-LEAF` is not a fingerprint in its one spelling (§2); whose `X-HDTP-ENDPOINT` is not one `https` URL in the normal form of §14.1; whose `X-HDTP-LEAF-NOT-BEFORE` is not a date-time of the form above that exists; whose `X-HDTP-SUCCESSION` is of neither form; or whose `X-HDTP-VERSION` names a major version it does not implement. Accepting such a card only defers the failure to a worse moment. A card whose leaf has expired is not a reason to reject: the root and the endpoint are what the card is for.

**Reading a card.** A reader unfolds a card as RFC 6350, Section 3.2 says — a line break (CRLF or LF) followed by one space or tab is removed — and splits it into lines at CRLF or LF. A line *starts a property* when it begins `[group.]name[;params]:`, where the group and the name are letters, digits and `-`. A card copied through a chat or a mail client can arrive with its continuations' leading spaces removed and blank lines added, so a reader **MUST** read every `X-HDTP-*` property as follows: its value also takes every following line that does not start a property, blank lines included, and every space, tab, CR, LF and backslash is removed from it: a vCard writer puts a backslash before a comma, and may put one before a semicolon (RFC 6350, Section 3.4). Any other line that starts no property is ignored. None of the values contains any of the five removed characters, so this gives back what the writer wrote unless another character was changed or lost, or a continuation that lost its leading space itself reads as the start of a property. A value cut short or changed then fails its form, or names a root or a leaf that no chain matches, as a card altered in transit does.

A receiver **MUST** also refuse, at intake and again before every dial, the chain fetch of §14.4 included, an endpoint whose host resolves to a loopback, link-local or private address — the resolve-and-vet guard §6.2 applies to media URLs — unless the owner has configured that network on purpose, and a guest's endpoint that names the receiver's own address, which no honest card carries. An IPv6 literal that embeds an IPv4 address — IPv4-mapped, IPv4-compatible, NAT64 (`64:ff9b::/96`) or 6to4 (`2002::/16`) — is judged by the address inside it, which is the one a translator dials: `[64:ff9b::7f00:1]` is loopback on any NAT64 network, and for a literal there is no name to resolve, so this is the whole guard. NAT64's local-use prefix (`64:ff9b:1::/48`) and site-local addresses are never public.

A writer **MUST NOT** put a control character into a card, in `FN` or in a property it adds: a card is lines, a line break writes a property of the writer's choosing, and a card with a property twice is refused.

An application that is handed a card, or finds a contact carrying `X-HDTP-*` properties, offers "connect our agents?" — which triggers the manual flow of §5.2. Contacts apps can drop properties they do not know, so an application **SHOULD** read a card from the file, message or QR code as it arrives, and share the identity's own card, not a phone book's copy of it.

**A card is not a web link.** A card is vCard text, in a file, a message or a QR code, and is read by the person's own application, which passes it to their host. A writer **MUST NOT** write a card as a URL, or put one in a QR code in its place. A phone's camera offers to open a web address, and that request would carry the scanner's network address to the identity's host before the person has decided anything. An invite (§4) is a URL: a person who shares one chooses a landing page.

---

