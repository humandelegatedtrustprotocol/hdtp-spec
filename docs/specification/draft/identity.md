## 2. Identity, certificates and keys

An identity is a **root certificate**: self-signed X.509, its private key held by the person in a wallet and used for one thing, issuing certificates. The root's fingerprint is the identity's name everywhere — in pins, on cards, on screen — and is computed from the root's key:

```
fingerprint = "sha256:" + base64url( SHA-256( SubjectPublicKeyInfo ) )
```

The root's key is a hybrid, id-MLDSA65-Ed25519-SHA512 of RFC 10073: an ML-DSA-65 key and an Ed25519 key in one SubjectPublicKeyInfo, so the fingerprint binds both, and a signature that carries both and verifies only when both do. A forger must break ML-DSA-65 and Ed25519 together.

A fingerprint has one spelling. Its 43 characters carry 258 bits for the digest's 256, and the last character's two spare bits are zero (RFC 4648, Section 3.5), so that character is one of `AEIMQUYcgkosw048`. A reader **MUST** refuse a fingerprint whose last character is any other: it spells the same 32 bytes again, a second name for one root.

A **host** — the person's own machine, or a provider — serves the identity under a **leaf certificate** the root issued. One hosting relationship is a **platform**, and a person may have several at once (§9). The leaf names the platform, the one address it answers at, and the dates between which the host's authority runs; it carries the host's leaf key and its sealing key. Contacts pin the root above it and learn the leaf beneath. §14 gives both certificates' profile and the validation rules; this section is what they mean.

| Certificate | Key held by | Algorithm | Names | Lives |
|---|---|---|---|---|
| root | the person, in a wallet | ML-DSA-65 with Ed25519 (RFC 10073) | the identity, by fingerprint | as long as the identity: until the end date the person sets, or until a trustee moves the identity to another root (§16) |
| leaf | the host, one per platform | Ed25519 or ECDSA P-256 | the platform, and its endpoint as the subject alternative name | as long as the person chooses, up to 398 days, one year by default; renewed by the wallet with fresh keys |

**Each key does one job.** A key is used for the purpose it was certified for and for nothing else:

| Key | Certified by | What it does |
|---|---|---|
| root | itself | signs certificates, and proves itself to its own wallet (§2.2) |
| leaf key | the root, in the leaf | signs a certificate signing request, and key credentials (§14.6) |
| sealing key | the root, in the leaf | opens envelopes sealed to it (§13) |
| signing key | the leaf key, by a key credential of purpose `sign` | signs envelopes, cards and receipts |
| delegation key | the leaf key, by a key credential of purpose `delegate` | signs first grants (§15) |
| agent key, one per agent | the leaf key, by a key credential of purpose `agent` | signs that agent's calls and sub-grants (§15) |

An implementation **MUST NOT** sign anything with a key but what this table gives it, and a verifier **MUST** refuse a signature made under a key of another purpose. The process that runs an agent **MUST NOT** hold any of these keys but that agent's own, and a host **SHOULD** keep its leaf key apart from the process that serves requests, in a hardware or cloud key store where it has one. A party that only terminates TLS in front of a host **MUST NOT** hold any of these keys.

A **chain** is exactly two certificates, leaf then root. It travels everywhere identity must: inside a sealed envelope until the receiver holds the leaf and by fingerprint after that (§13.2), in the `redeem_invite` and `get_card` results, on the invite landing (§4), and in answer to a fetch at the identity's endpoint by its root's fingerprint (§14.4). A card carries no certificate (§3): it names the root and the leaf, and the first chain is accepted only if it matches what the card names.

**Verification**, in full in §14.2: the root is self-signed, hashes to the fingerprint the verifier holds or is about to pin, and has not passed its end date, if it has one; the leaf is signed by that root, within its validity now, no longer than 398 days, ending no later than the root, and names exactly one endpoint; that endpoint equals the address in question, byte for byte. Then the leaf speaks for the identity on its platform — until a newer leaf says otherwise, which it does the instant it is seen (§14.3).

**Who is calling.** A caller proves who it is by the signature on its sealed envelope and by nothing else: the envelope carries or names the caller's leaf and the credential of the key that signed it (§13.2). The receiver validates the chain, takes the root's fingerprint as the caller's identity, and resolves it through its pins (§6.1). A pin records the root, its succession value (§14.1), and for each platform the endpoint and the leaf last accepted. A chain whose root resolves to no pin gets the *guest* tier only.

**Who am I calling.** The endpoint is the pinned leaf's subject alternative name, and a wallet signs no leaf without one. The endpoint's TLS certificate is validated as an ordinary web certificate for the URL's hostname. It proves the name and nothing more: the *authorization* anchor is the root pinned at add-contact time, and only the holder of the leaf's sealing key can open the call.

**Transport.** A *peer link* is a TLS connection that carries a call from one host to another, fetches an invite landing (§4), a chain (§14.4) or a trustee's answer (§16.5), or carries such bytes between an edge and the host behind it when the implementation runs both (§10). A peer link is TLS 1.3 (RFC 9846). A caller **MUST NOT** complete a handshake on a peer link at any earlier version, and an endpoint that terminates TLS itself **MUST NOT** either. A caller that controls its TLS stack **MUST** offer the hybrid group `X25519MLKEM768` of RFC 10024 and send a key share for it in its first ClientHello. An endpoint that terminates TLS itself **MUST** support `X25519MLKEM768`, and **MUST NOT** agree on a group other than RFC 10024's three hybrids (`X25519MLKEM768`, `SecP256r1MLKEM768`, `SecP384r1MLKEM1024`) when the caller offers one of them that it supports. An implementation on a runtime that hides the choice of group, and an operator who puts someone else's edge in front of a host, **SHOULD** choose one that keeps these rules. The hybrid group protects what crosses the connection against a recorder who later breaks one of its two halves; the envelope protects the call past the edge.

**Renewal.** A leaf is renewed by the wallet issuing a new one for the same platform and endpoint — with fresh keys — before the old expires; a host **SHOULD** tell the person that a renewal is due from thirty days before the leaf's `notAfter`. Nothing is announced, but for a new trustee (§16.2): a host carries its chain in its first envelope to each contact after a renewal, and a contact that has not seen it asks for it (§13.2), so a contact learns the new leaf on the next exchange in either direction, and because the endpoint is unchanged it needs no one's approval to accept it. A host **MUST** keep a superseded leaf's sealing key until that leaf's `notAfter`, or until a reset (§9), so an envelope sealed to it by a contact that has not yet heard still opens; an envelope sealed to a key the host once held and holds no longer is answered `certificate_renewed` with the current chain (§14.4). An expired leaf is refused everywhere, not demoted to guest, until the wallet renews it; a host's reminders are part of serving the identity.

**Changing an algorithm.** Below the root, the algorithm belongs to the leaf and not to the identity: a leaf may carry keys of any algorithm §14.1 lists, whatever the leaf before it carried, and each key credential likewise. A renewal is how a platform moves to another. The root's own algorithm changes only with the root, by §16.

**Moving** is a new leaf for a new endpoint, a call from there, and the old host forgetting: §5.3 and §9. **Another platform** beside the first is a leaf with a platform ID of its own: §5.4.

**Losing keys.** A lost or compromised key below the root is a renewal with new keys, or a reset of the platform (§9). A lost **root** ends the identity unless the person named a trustee before the loss (§16). Without one the person's own copies of the root are the only way back, and the wallet says so when the root is made. A root past the end date its person set is the same end. A compromised root with no trustee is the same, because whoever holds it can issue leaves, and nothing in it tells the two holders apart. Where the root is derived from a passkey (§2.1) or a keepsake (§2.3), what counts as a copy is wider: a passkey its provider synchronises is a copy of the identity, an export of the root (§9) is another, and every copy of a keepsake's card is another.

### 2.1 Deriving the root from a passkey

A wallet that can use a WebAuthn credential whose authenticator answers the `prf` extension **MUST** derive the root's private key from it, or from a keepsake (§2.3), rather than generate and store it. A wallet that cannot — a command-line tool, or a browser whose authenticator returns no PRF output for the credential — derives it from a keepsake, or generates the key and keeps it as §9 says. A wallet **MUST** decide which path to take from the authenticator's actual answers for that credential, not from the platform's advertised support, and **MUST** tell the person which path it took and what it means for their copies. A wallet that derives holds no root at rest: the key is reconstructed on each use, and exists only as long as one signing takes.

An authenticator may support PRF and still return no output while the credential is created: the registration then reports `prf.enabled` true with no `prf.results`, which WebAuthn permits. A wallet **MUST** read `prf.enabled` and, when it is true without results, **MUST** make one assertion with that credential, asking for the PRF output for the salt below, before it makes a root. Only a credential whose registration reports `prf.enabled` false or absent, and with it no results, or whose assertion returns no PRF output, takes the generated path. A wallet **MUST NOT** fall back silently: the wrong credential or a cancelled prompt is not an authenticator without PRF.

The derivation is specified so that any conforming wallet reproduces the same identity from the same credential. A wallet **MUST** use exactly these values.

```
salt = SHA-256("hdtp/vault/1")                                  # 32 bytes, the PRF input
prf  = the WebAuthn prf extension's first output for that salt  # 32 bytes, from the authenticator
seed = HKDF-SHA256(ikm = prf, salt = "", info, L = 32)
```

| `info` | What the 32-byte seed is |
|---|---|
| `"hdtp/root/2"` | the Ed25519 private key of the root (RFC 8032) |
| `"hdtp/root-pq/2"` | the ML-DSA-65 seed of the root, the input ξ of FIPS 204's key generation |
| `"hdtp/root/1"` | the Ed25519 key of a classical root made from this credential, or from this keepsake (§2.3), derived for one act, its appointment (§16.6) |
| `"hdtp/store-key/1"` | the key sealing the wallet's own record — its ledger, its contact book and, once the root has been re-bound (§9), the root itself |
| `"hdtp/store-id/1"` | the address that record is kept at, wherever it is kept |

`info` strings are US-ASCII without a terminator. HKDF is RFC 5869 with an **empty** salt, so the extract step is `HMAC-SHA256(key = 0x00 × 32, prf)`. The root's private key is the two seeds, ML-DSA-65's first, in the 64-byte form of RFC 10073. A wallet **MUST NOT** use either seed for any other key: RFC 10073 forbids a component key outside its composite. A generated root takes both seeds from the wallet's random bit generator.

The PRF salt is a fixed constant rather than a per-credential one, because a wallet arriving cold on a new device must derive before it can fetch anything. A fixed salt still yields a per-credential secret, since the PRF is keyed by the credential.

**Open.** A root made by the hand-over of §16.6 may come from the passkey the person already has, since its labels are its own, or from a new credential. Proposed: the same passkey, so that the person keeps one.

Four properties follow:

- **How a root was made is not on the wire.** It is a self-signed X.509 root like any other, validated by §14.2 like any other, and no verifier behaves differently because of it.
- **The identity travels with the credential.** Where the authenticator's provider synchronises the credential across a person's devices, the identity follows, with nothing to copy and nothing to lose. A wallet **MUST NOT** present this as a guarantee: whether a given provider carries the PRF secret across its own sync is that provider's property and not the protocol's, and a wallet that has not verified it **SHOULD** say so rather than imply otherwise.
- **Which credential answered matters.** Deriving from the wrong credential does not fail — it produces a valid root belonging to a different identity. A wallet that knows which credential it needs names that credential in its request to the authenticator; whether or not it does, it **MUST** prove the derived root before signing (§2.2).
- **A root made one way stays that way.** A wallet **MUST NOT** switch an existing identity between a derived and a generated root: a later PRF answer from the same credential yields a different key, which is a different identity.

A wallet that derives its root **MUST** still be able to export it (§9). The export is what lets a person use a tool that cannot speak WebAuthn, or leave the provider whose credential it is.

### 2.2 Proving a root before using it

Before issuing any certificate, a wallet **MUST** establish that the root it is about to sign with is the root the identity already has. For a derived root this is not a formality: the wrong credential yields a well-formed root, ready to sign, belonging to somebody else.

A wallet **MUST** refuse to sign unless all four hold:

1. the root key's fingerprint equals the fingerprint the identity is known by;
2. the root **certificate** it will return parses, and its `SubjectPublicKeyInfo` equals the root key's;
3. the root key signs a challenge that verifies under that certificate's public key. The challenge **MUST** be domain-separated from certificate bytes — the ASCII `HDTP root proof v1` followed by a newline and at least 32 random bytes — so that proving possession can never be made to sign a certificate.
4. the root certificate has not passed its `notAfter` (§14.2 rule 4): a root past the end date its person set signs nothing more, and the wallet refuses before any signature is made — before a passkey, a card or a keepsake is asked.

A leaf a wallet issues under a root with an end date ends no later than the root (§14.2 rule 4): where the validity the person chose would run past it, the wallet ends the leaf with the root and tells the person.

A wallet **MUST** validate a chain it has assembled (§14.2, or §16.6 for an appointment) against the expected root and endpoint before returning it. A chain that fails validation is a wallet defect, and returning it makes the defect the host's to discover.

**A root certificate is issued once.** A wallet **MUST NOT** rebuild a root certificate for an identity that already has one. A rebuilt root has the same fingerprint, a fresh serial and a later `notBefore`; leaves issued earlier still validate under it unless it ends before they do or has another `subject`, because chain validation reads the root's `notAfter` and never its `notBefore` (§14.2). Where the wallet keeps no copy of its own, the root certificate is supplied with the signing request and returned unchanged beside the new leaf. A keepsake root's certificate is a function of its card (§2.3): making the same bytes again is not a rebuild, and a wallet **MUST NOT** make any other.

### 2.3 Deriving the root from a keepsake

A **keepsake** is a secret of 16 bytes, `ks`, written for the person as twelve words, from which any conforming wallet makes the same root and the same root certificate. A wallet **MAY** offer it, beside a passkey or where there is none. A wallet that makes one **MUST** draw `ks` from its random bit generator. It **MAY** mix a picture, a recording or a sentence the person gives into the draw, by hashing the two together, and **MUST NOT** use anything in place of the draw. A keepsake root is as strong as those 128 bits, the lowest post-quantum category, and not as ML-DSA-65.

**The words.** `ks` is written as BIP-39's encoding of 128 bits of entropy over its English list of 2,048 words: the 16 bytes followed by the first 4 bits of `SHA-256(ks)`, read as twelve 11-bit indexes. The secret is the 16 bytes they spell, never BIP-39's own derived seed. A wallet **MUST** refuse, before it derives anything, a phrase whose checksum fails or that is not twelve tokens each of which is a word of that list or, in a wallet that takes short forms, exactly the first four letters of one. A wallet **MAY** take the tokens in any letter case and separated by any run of spaces.

**The lock** is optional and is set when the keepsake is made. It is a sentence, a file, or both; its bytes are the sentence's bytes, `SHA-256` of the file's bytes, or that hash followed by the sentence's bytes. A sentence is printable ASCII, `0x20` to `0x7E`, of 1 to 1,024 bytes, with no space at either end. A wallet **MUST** refuse a sentence outside that rule, and a file over 64 MiB counted as it is read. A wallet asks for a lock twice when it is set, and says that a forgotten lock ends recovery as surely as a lost card.

**The derivation.** A wallet **MUST** use exactly these values:

```
lk     = Argon2id(password = the lock's bytes, salt = ks, m = 65536 KiB, t = 3, p = 1,
                  version 0x13, no secret, no associated data, 32 bytes)        only with a lock
S      = HKDF-SHA256(ikm = ks, or ks followed by lk; salt = ""; info = "hdtp/keepsake/1"; L = 32)
seeds  = the seeds of §2.1's table, with S in the place of prf
T      = HKDF-SHA256(ikm = S, salt = "", info = "hdtp/keepsake-serial/1", L = 32)
serial = the first of T[0..8], T[8..16], T[16..24], T[24..32] whose first byte is not 0x00
```

A wallet that makes a keepsake whose four windows of `T` all begin `0x00` **MUST** draw `ks` again; a wallet given one refuses it, since no conforming wallet made it.

**The certificate.** The root certificate is the one of §14.1 with that serial, the person's name as `commonName`, the moment the root was made, to the second, as `notBefore`, and as `notAfter` the end day at 00:00:00Z, or `99991231235959Z`. Its bytes are fixed: the serial is those 8 bytes as an unsigned big-endian INTEGER; `issuer` and `subject` are the same bytes; the name is a UTF8String, in NFC where the wallet can normalise and as typed where it cannot; a time is a UTCTime through 2049 and a GeneralizedTime from 2050; the extensions stand in the order `basicConstraints`, `keyUsage`, `subjectKeyIdentifier`; and the ML-DSA half of its signature is made with FIPS 204's deterministic variant, as the Ed25519 half always is. When a root is made, a wallet **MUST** refuse a name over 64 characters (§14.1), or with a control character or a space at either end, and an end day that does not begin after the moment.

**The card** is the wallet's own page and no part of the wire: the twelve words, the name, the moment made, the end day if any, and two check codes, each the first 4 bytes of a SHA-256 as 8 lower-case hex digits: the **key code** over the root's SubjectPublicKeyInfo, and the **certificate code** over the certificate's DER. A wrong key code means wrong words or a wrong lock; a right key code with a wrong certificate code means a wrong name or time. At recovery a wallet that can normalise **MUST** try the name as typed, its NFC and its NFD, and keep the one the certificate code matches. Whoever holds a copy of the card holds the identity, unless a lock was set. A wallet **MUST NOT** save the words, `ks` or `S` to a file, an image or any store, the file of §9 included, and says once that nobody will ever ask for the words.

**Its use.** The wallet shows the card and asks for the words back once before the first leaf is issued. It **MAY** bind a passkey to the root when it is made, by §9's re-binding, so that a renewal asks for the passkey and the words are typed only to make the root and to recover it; without one, the keepsake is asked for at each certificate. Before it returns a root certificate or signs anything, a wallet **MUST** hold the key and the certificate it made to the card's two codes, and **MUST** refuse a signing request whose `root_cert` is not byte-equal to that certificate. A wallet offers to check a keepsake on its own page, never from a link. A wrong keepsake is refused; making a new identity is a separate act and never the answer to one.

---

