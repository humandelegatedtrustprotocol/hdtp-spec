## 13. Sealed envelopes

*Every call is sealed (§13.4).*

TLS ends where TLS ends: a terminating edge reads whatever crosses it, and proves nothing about who is calling. So both confidentiality and caller identity ride in a carrier of HDTP's own that survives any pipe. The sealed envelope is that carrier: HPKE encryption to the recipient's sealing key plus a detached signature by the sender's signing key (§2). The sender's chain rides inside the envelope until the receiver holds the leaf, and is named by fingerprint after that — which is how a new or renewed leaf travels without every "hi" carrying the certificates (§13.2).

### 13.1 Format

An envelope is a JSON object of exactly four members, each present and each a JSON string:

| Member | Content |
|---|---|
| `protected` | base64url of the canonical-JSON header bytes (the HPKE AAD): `v` (=2), `suite`, `kid` (the fingerprint of the recipient's leaf key, whose leaf carries the sealing key this is sealed to — it names the recipient), `msg_id`, `ts`, `exp` (integer Unix seconds; `exp − ts` ≤ 30 days), `cty` (`application/hdtp-call+json` for requests, `application/hdtp-result+json` for results). There is no `from` and no `to`: the sender is the chain inside the ciphertext, the recipient is the key, and the root in HPKE's `info` (below). |
| `enc` | base64url HPKE encapsulated key, of exactly 1,120 bytes: the 1,088-byte ML-KEM-768 ciphertext, then the 32-byte X25519 ephemeral public key. A receiver **MUST** refuse any other length (`envelope_invalid`) — `sig` covers the three members concatenated with nothing between them, so the suite's own length is what fixes the boundary; without it a byte moved from the end of `enc` to the front of `ct` leaves the signed bytes identical |
| `ct` | base64url ciphertext of the plaintext payload |
| `sig` | base64url detached signature by the sender's signing key, or by the agent's key for an agent call (§15.4), over `protected ‖ enc ‖ ct` (the raw byte concatenation of the three decoded members) |

Each of the four members is base64url (RFC 4648, Section 5) without padding, in its one canonical spelling, and a receiver **MUST** refuse (`envelope_invalid`) a member written any other way: with a character outside that alphabet — padding, whitespace and the standard alphabet's `+` and `/` among them — or with a last character whose unused bits are not zero. `sig` covers the *decoded* bytes, so every spelling a reader forgives is a second envelope that verifies, and two readers that forgive different things disagree about which envelopes exist.

A receiver **MUST** refuse (`envelope_invalid`) an envelope that is not a JSON object, that lacks one of these four members or has any other, or one of whose members is not a JSON string. Member names are compared byte for byte: `SIG` is not `sig`. A member that occurs more than once is read at its last occurrence, and a receiver **MUST NOT** read or judge an earlier one. Both rules hold for a result envelope as for a request.

`kid` is what lets a superseded key be refused before anything is opened, and refused usefully — with `certificate_renewed` and the current chain (§14.4). The header names one key and nothing else; the sender's certificates travel inside the ciphertext (§13.2), so a carrier sees which key a message is for, when, and how large, and no sender, name or address in it (§13.5 says what it can still test). The recipient's key id is stable for a leaf's life, and that linkage is the metadata that remains (§13.5).

Canonical JSON is the JSON Canonicalization Scheme of RFC 8785: UTF-8, keys sorted by their UTF-16 code units, no insignificant whitespace, no HTML escaping, numbers in their shortest form. There is one suite (HPKE is RFC 9180, Base mode):

| Suite id | KEM | KDF | AEAD |
|---|---|---|---|
| `HDTP-SEAL-XWING` | MLKEM768-X25519 (`0x647a`), X-Wing | HKDF-SHA256 (`0x0001`) | ChaCha20-Poly1305 (`0x0003`) |

A receiver **MUST** refuse an envelope whose `suite` is any other (`envelope_invalid`), so no choice is left on the wire for a sender to make badly. A later suite comes with a sealing key of its own kind in the leaf (§14.1), and the suite then follows the recipient's key. HPKE Base mode is used: the sender is authenticated by `sig`. Pinned encodings: ECDSA P-256/SHA-256 signatures are ASN.1 DER; Ed25519 signatures are pure Ed25519 per RFC 8032. An ECDSA signature verifies with `s` or with `n − s`, and a verifier **MUST** accept both, here, in §14.6 and in a CSR. The HPKE `info` parameter is the ASCII string `HDTP-SEAL-v2` followed by the fingerprint of the recipient's root, and an envelope sealed under any other **MUST NOT** open: a leaf's keys are public, and a contact who copies another person's into a leaf of their own could otherwise have a call or a result meant for one accepted by the other. The HPKE encapsulation randomness **MUST** be fresh for every envelope: reused, it repeats the key and the nonce, and two ciphertexts under them leak the XOR of their plaintexts. Both sides **MUST** refuse an all-zero X25519 output, which a low-order X25519 point produces with every scalar. X-Wing's own text does not ask for this: where a library does not say that it refuses such a point, an implementation tries the point with one X25519 of its own.

**Open.** The AEAD could be AES-256-GCM. Proposed: ChaCha20-Poly1305, because draft-ietf-hpke-pq has published test vectors for exactly this suite. X-Wing itself is an individual Internet-Draft; IANA's HPKE registry lists its number `0x647a` with that draft as the reference, and draft-ietf-hpke-pq, a working group's, is to take the entry over. X-Wing's bytes have not changed since its draft fixed them, but this text can only be released once a stable reference exists.

`msg_id` is **REQUIRED** and **MUST** be non-empty — replay protection keyed on an empty string protects nothing. A protected header carrying a member not listed for its `v`, or one whose type is not the one listed — `v`, `ts` and `exp` are JSON integers, `suite`, `kid`, `msg_id` and `cty` JSON strings — **MUST** be rejected (`envelope_invalid`): the header is the AAD, and two implementations that disagree about what was signed cannot interoperate.

### 13.2 The `sealed_call` tool

Sealing is carried MCP-natively by one wrapper tool, `sealed_call`, present at **every** tier. Its tool arguments are the four envelope members of §13.1 at top level — `{"protected": …, "enc": …, "ct": …, "sig": …}` — and its result is an envelope of the same shape.

The plaintext of a request envelope is one bare JSON object (no JSON-RPC framing) of exactly these members:

| Member | |
|---|---|
| `method`, `params` | the call; the method **MUST** be `tools/call` or `tools/list`, and a receiver reads only `name` and `arguments` from `params` |
| `chain` or `leaf`, exactly one | the sender's certificates, by value or by name |
| `cred` or `agent`, exactly one | whose key made `sig`: `cred` is the credential of the host's signing key (§14.6); `agent` marks an agent call and is §15.4's |

MCP request metadata (`_meta`) has no place in it, and a plaintext with any other member is refused (§13.3).

`chain` is the sender's leaf and root, base64url DER, leaf first: a proof from the root, and the one way a leaf the receiver holds is updated — when it is present the receiver validates it in full (§14.2) and the pin follows §14.3, a newer leaf replacing the pinned one, an older one proving nothing, a different endpoint being §5.3 and a new platform §5.4. A sender **MUST** carry `chain` on first contact and in its first envelope to each contact after a renewal, and **MAY** carry it at any time. It adds about 19 KB to that one envelope; the small form costs about 2.8 KB for a short message, of which the hybrid sealing is 1.5 KB and the credential 0.8 KB.

`leaf`, the **small form**, is the fingerprint of the sender's leaf key (`sha256:` and 43 base64url characters), and says: verify me under the leaf you already hold. A receiver that holds that leaf for an active or `pending_out` contact, still within its validity, checks the credential under it and `sig` under the credential's key, and proceeds at the pinned tier and endpoint, with nothing to update; a receiver that cannot — the fingerprint is unknown, it names a blocked contact or a requester whose request still waits, the held leaf has expired, the credential is refused, or the signature fails — answers `chain_required`, in plaintext and with no data, and the sender resends with `chain`, once for that call. The answer is the same in every case so that it tells a stranger nothing about who the receiver knows, and a blocked contact meets it exactly as a stranger does. An envelope that carried `chain` is never answered `chain_required`: a chain that fails is `envelope_invalid`. A receiver **MUST NOT** fetch anything to judge an envelope it was sent.

The inner call is dispatched to the proven identity's tier, under its permission switchboard (§6.1, §8).

**Results.** The result of a sealed request **MUST** be sealed back to the caller, in the same format: `kid` names the caller's leaf key and the envelope is sealed to that leaf's sealing key, `msg_id` is the request's, for correlation, and `cty` is `application/hdtp-result+json`. The result plaintext is one bare JSON object of `result`, the inner result or the refusal (§6.2); exactly one of `chain` and `leaf`, by the rule a request follows; `cred`, the credential of the responder's signing key; and, for an agent call, `receipt` (§15.6). Result envelopes are never dispatched: the receiving caller reads the envelope as steps 1 and 2 of §13.3 do, opens it with the sealing key of the leaf of its own that `kid` names, takes the responder's leaf from `chain` or by `leaf`, checks the credential, verifies the signature and correlates, and the request-side steps of §13.3 (tiering, time, idempotency) do not apply to them. The caller **MUST** refuse a result whose leaf is not the one it sealed the request to, or a later one of the same root, platform and endpoint: a carrier that is itself a contact could otherwise answer in the recipient's place. A caller that cannot verify a result asks with `get_card`, and the envelope of a `get_card` result **MUST** carry `chain`. A plain `tools/list` gets a plain result.

**The guest binding.** The `card` argument of a guest's sealed `redeem_invite` or `request_contact` **MUST** name the chain that proved the call (§3), and `sig` **MUST** be made with the host's signing key, not an agent's. A sealed `tools/list` from an unknown sender has no card to bind and is rejected `envelope_invalid` (guests use plain `tools/list`, which always answers).

Error results follow the sealing rule too: once a request envelope has been successfully opened and its sender proven, an error result **MUST** be sealed back like any other result — a plaintext error is only for an envelope that could not be opened, or whose sender could not be verified, where there is no proven key to seal toward. `certificate_renewed` (§14.4) is always of that kind: it answers an envelope sealed to a key the recipient no longer holds, so it travels in plaintext and carries nothing a caller trusts before validating the chain.

`cty` is what binds direction: `application/hdtp-call+json` envelopes are dispatched, `application/hdtp-result+json` envelopes are only ever correlated, and an envelope whose `cty` does not match its position is rejected `envelope_invalid`.

### 13.3 Opening

Receivers **MUST** validate in this order, rejecting at the first failure:

1. Read the envelope (§13.1): exactly the four members, each a JSON string in its canonical base64url. Decode `protected`.
2. Check that `v` is 2 and `suite` is the one of §13.1.
3. Resolve `kid` to a leaf this endpoint holds, with its sealing key, for the identity served at the path the envelope arrived at — the current one, or a superseded one not yet past its `notAfter`. Otherwise answer `certificate_renewed` with the current chain when `kid` names a key this endpoint once held for that identity, and `envelope_invalid` when it never did or holds it for another identity (§14.4).
4. HPKE-open.
5. Require the plaintext to carry exactly the members of §13.2.
6. Find the sender's leaf. With `leaf`, it is the one named among the pins of active and `pending_out` contacts, and of two that hold the same key the one whose root the credential names; with `chain`, validate it (§14.2).
7. Check the credential under that leaf (§14.6) and verify `sig` under its key; for an agent call, do both as items 1 and 2 of §15.4 say. With `leaf`, answer `chain_required` to any failure of this step or the last. No pin has changed yet.
8. Enforce time: `now < exp`, and `|now − ts| ≤ 300 s`, since every envelope is delivered directly.
9. Resolve the tier (§6.1). With `leaf`, it is that pin's tier and endpoint. With `chain`, when its root is pinned, apply §14.3, §5.3 and §5.4, which may now change the pin; when it is not, apply the guest binding of §13.2.
10. Enforce `msg_id` idempotency, keyed by the caller, as §6.2 names it, and the `msg_id`: a replayed envelope is acknowledged with its original result, never re-executed.
11. For an agent call at the contact tier (§15.4 says what another gets), apply `accept_delegated` (§15.5), then check the grants (§15.4), then the effective permissions and the constraints (§15.5).
12. Dispatch.

A failure at a step that names no other answer is `envelope_invalid`, and so is any header whose `v` is not `2`.

Idempotency records for seen `msg_id`s **MUST** be retained until `min(exp, ts + 300 s)` — the end of the window in which the envelope could be presented again and accepted. Nothing later than `ts + 300 s` passes the skew check, so a record held past that point protects nothing, and `exp − ts` can be thirty days: bounding retention by `exp` alone would let a sender choose how long every receiver must remember it. Envelope `msg_id`s and the inner call's `msg_id`s are separate namespaces: a replayed envelope and a re-sent inner `msg_id` are recognised independently. One store can hold both by prefixing envelope keys, for example with `env:`.

The envelopes of a **blocked** sender, and of one whose request still waits (`pending_in`), **MUST** be answered exactly as an unknown sender's — the guest card-binding rules of §13.2 apply and a sealed `tools/list` is rejected `envelope_invalid` — so sealing never becomes an oracle distinguishing blocked from unknown (§12); a guest envelope whose inner call carries no `card` argument, an agent call among them, is likewise rejected `envelope_invalid`, before the tool is looked up.

### 13.4 Every call is sealed

Every `tools/call` other than `sealed_call` itself **MUST** be sealed. A receiver **MUST** refuse an unsealed one with `seal_required`, before it looks up the tool or the caller, and record nothing of it. The refusal is the same for a contact, a guest and a stranger, so it tells none of them who the receiver knows. A plain `tools/list` answers with the guest tier's list (§6).

### 13.5 Stated trade-offs

**No forward secrecy** — HPKE Base mode to a long-lived key means a later compromise of a sealing key decrypts ciphertext recorded while it was current; mitigations are the leaf's lifetime — a sealing key lives at most 398 days, and is destroyed with its leaf — which bound the exposure, not fix it. A person who wants a tighter bound signs a shorter leaf.

**Post-quantum: sealing, the transport and the root.** Recorded ciphertext stays closed if either ML-KEM-768 or X25519 holds. A peer link's key exchange is hybrid (§2). The root's signature is hybrid, because the root is pinned for years and cannot be replaced by a renewal. The keys below it are classical: a forger who breaks them needs the computer at that moment, and gains no more than the life of the credential or leaf. Moving them to another algorithm is an entry in §14.1's table and a renewal.

**Metadata is not nothing:** a carrier sees `kid`, timing and sizes, and can tie every message to one recipient key for that leaf's life; an envelope about 19 KB larger than its neighbours shows a first contact or a renewal. The envelope names no sender, but `sig` stands outside the ciphertext: a carrier that already holds a host's signing key, which `card_cred` gives to anyone who can read that host's card, can test whether that key made a given `sig`.

**Open.** Carrying `sig` inside the ciphertext would close that test. It is not proposed here, because the receipt (§15.6) and the check of an envelope rest on a signature over the sealed bytes.

**Platforms can be counted:** platform IDs are in every chain, so a contact can tell a person's platforms apart, and count them. A person who does not want two platforms linked needs two identities.

---

