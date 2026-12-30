## 12. Errors, limits, conformance

**Errors.** Each code below is the `code` of a refusal: a tool result with `isError: true` whose text is a JSON object (§6.2). A refusal carries `code` and, for the two codes that say so, one more member. A host that cannot take a session or a request at all, before any tool is named, answers the JSON-RPC request with an error whose `data` is the same JSON object, holding `rate_limited` with its `retry_after`, or `unavailable`: a caller reads `data.code` as it reads a tool result's, and no other code of this table is ever given there.

| Code | Meaning |
|---|---|
| `pending_approval` | The caller is at the pending tier and the call is not one that §6.1 lets it make; a contact at a new address or platform under `ask` (§5.3, §5.4) |
| `permission_denied` | At the contact tier, a tool the caller may not use, or one that does not exist (§6.2, §8) |
| `invite_invalid` | An invite token that is unknown, expired, revoked or used up (§4) |
| `blocked_or_unknown` | At the guest tier, a tool the caller may not use, or one that does not exist: one answer for every case, so that a guest cannot tell them apart |
| `too_large` | A string or a decoded `data` past its bound (§6.2) |
| `rate_limited` | A call budget is spent (below). It carries `retry_after`: whole seconds, at least 1, until the budget holds a call again |
| `unavailable` | The host cannot serve the call now: a tool it is temporarily withholding, a capability it does not have, or a bound on the contacts or requests an identity holds (below) |
| `bad_request` | An argument that is absent, of the wrong type or not among the values allowed (§6.2), or a card refused at intake (§3) |
| `seal_required` | An unsealed `tools/call` other than `sealed_call` (§13.4) |
| `envelope_invalid` | An envelope that is malformed, misdirected, mis-signed or expired, or whose chain or credential fails (§14.2, §14.6) |
| `grant_invalid` | An agent call whose grants fail a check of §15.4 |
| `grant_expired` | An agent call whose grants were valid and whose time has passed (§15.4) |
| `delegation_refused` | An agent call from a contact or an agent the receiver does not accept such calls from, or whose grant does not name the receiver (§15.4, §15.5) |
| `certificate_renewed` | An envelope sealed to a leaf key this endpoint once held and holds no longer. It carries `data`, `{"chain": [leaf, root]}`, and `switch` where §14.4 says so: the current chain, which the caller validates against its pin before it seals again (§14.4) |
| `chain_required` | An envelope that named its sender's leaf by fingerprint and could not be verified under a leaf the receiver holds; it carries nothing more, and the sender sends again with its chain (§13.2) |

**Limits are defaults — operator-tunable, and discoverable:** the numbers below are what an untuned host enforces; an operator **MAY** raise or lower them, but `text_bytes` and `media_inline_bytes` only lower, since an export carries no more (§9.2); the values in force of `text_bytes`, `media_inline_bytes`, `contact_calls_per_second` and `contact_burst` are advertised as the `limits` object of the `get_card` result, since a contact can act on no other. Every byte count is of UTF-8, or of decoded bytes for media.

| Limit | What it bounds | Default |
|---|---|---|
| `text_bytes` | a `send_message` `text` | 16384 |
| `note_bytes` | a `request_contact` `note`, and a `contact_rejected` `reason` | 1024 |
| `media_inline_bytes` | a `send_media` `data`, decoded; larger media go by `url` | 5242880 |
| `availability_slots` | the slots one `check_availability` answer holds (§6.2) | 5 |
| `invite_ttl_days` | the longest lifetime, in days, an invite may be given (§4) | 90 |
| `contact_calls_per_second` | the per-contact budget's rate (below) | 1 |
| `contact_burst` | the per-contact budget's burst | 10 |
| `identity_calls_per_second` | the per-identity budget's rate | the number of contacts the identity may hold, times `contact_calls_per_second`, or less where the host cannot sustain that |
| `guest_calls_per_hour` | the guest budget of one root | 10 |
| `guest_source_calls_per_hour` | the budget of a source address, which guest calls (but for a good invite's, below), envelopes answered `chain_required` and chain fetches (§14.4) spend | 60 |

These bounds are fixed, and not advertised:

| What | Bound |
|---|---|
| a certificate; a chain | 8 KiB; exactly two certificates (§14.2) |
| an answer to a chain fetch | 32 KiB (§14.4) |
| the platforms one verifier keeps for one identity | 16 (§14.3) |
| a key credential's life | 30 days (§14.6) |
| a chain of grants; one grant | 4 grants; 9 KiB in its compact serialisation, and a day (§15.2) |
| a grant's `aud`; its `perm` | 16 roots; 64 names |
| a receipt | 1,024 bytes |
| the name of a tool a host exposes | 64 bytes (§8) |
| a `switch` argument | 16 KiB (§16.5) |
| delegations between a trustee's record and its signing key | 4 (§16.3) |
 A host **MAY** bound the contacts an identity holds — its active contacts and the requests it has sent — and the requests waiting for its owner; a `redeem_invite` or `request_contact` past either bound is answered `unavailable`, a blocked caller's and a waiting requester's as a stranger's, and neither bound is advertised.

**Call budgets are sized by the contacts an identity may hold,** so that the people it knows are not throttled for talking to it at once. Every budget is a token bucket — a sustained rate and a burst: a bucket holds at most its burst in calls, refills at its rate, and a call it has no whole call for is answered `rate_limited` with `retry_after` the seconds, rounded up and at least 1, until it holds one again. The default budgets:

- **Per contact:** 1 call/second with a burst of 10, keyed by the identity called and the contact's pinned root.
- **Per identity**, every contact together: the number of contacts the identity may hold times the per-contact rate, with one second of that as its burst, so that each of its contacts can call at its own rate at the same moment and none is refused — unless the host cannot sustain that rate, in which case it enforces the rate it can.
- **Guest tier:** 10/hour for each root, by the fingerprint of the chain presented, with a burst of 10; a guest's call spends its source address's budget (below) as well, and is answered `rate_limited` when either is spent. A `redeem_invite` whose token is good, which is looked up first, spends its root's budget alone: the invite bounds its own uses, and a room of guests may share one provider's address.
- **Source address:** a small-form envelope answered `chain_required`, and every request at the chain path (§14.4), counts against the budget of its source address, 60/hour with a burst of 60, since an unverified sender is a guest until proven; a source over budget is answered `rate_limited` in place of `chain_required`, in plaintext, which its sender takes as that answer too and sends again with its chain (§13.2), and `429` with `Retry-After` before a fetch's fingerprint is read. Many callers share an address behind a NAT or a hosting provider's egress, so an envelope that verifies as an active or `pending_out` contact's neither spends this budget nor is refused for it.

A caller at pending tier spends the guest budget of its root alone, and when one guest dimension is missing (no client address behind an edge, no key on a bare probe), the remaining dimension still budgets alone; neither absence buys an unmetered path. Every call that passes step 10 of §13.3 spends, before anything else is judged — an agent call then refused at step 11, `tools/list`, and a tool the caller may not see or that does not exist, as much as any other — and a replayed envelope answered from its record (§13.3) spends nothing. The per-identity budget is spent only by contacts; a guest's call spends its guest budget and nothing a contact needs.

**Conformance checklist.** An implementation is an HDTP agent server if it:

- exposes an MCP server over HTTPS that takes every call sealed: `sealed_call` at every tier, the open order of §13.3, and sealed results;
- speaks TLS 1.3 and no earlier version on every peer link, and keeps §2's rules on hybrid groups wherever it controls the choice;
- identifies callers by the root of a validated chain against a contact list, with guest, pending and contact tiers;
- implements the guest and pending tools and `send_message`, `update_contact`, `remove_contact` and `get_card`;
- filters `tools/list` per caller;
- enforces manual approval for unsolicited requests;
- supports invite issuance with expiry, uses and revocation;
- emits and imports vCards with the `X-HDTP-*` properties, and judges the first chain it takes for a card against it (§3);
- treats inbound strings as untrusted;
- honors idempotent `msg_id`;
- validates every chain by §14.2, every key credential by §14.6, and passes the shared vectors;
- uses each key for its one purpose (§2), with fresh keys for every leaf and a fresh key for every credential;
- carries its chain in its first envelope to each contact and in the first after each renewal, names its leaf by fingerprint otherwise, and answers `chain_required` uniformly to any small-form envelope it cannot verify (§13.2);
- keeps one entry per platform under one pin per root, treats an older leaf as no proof (§14.3), and learns a newer leaf at the pinned endpoint from any exchange;
- runs the flows of §5.3 and §5.4 under `accept_new_hosts`;
- holds a superseded leaf's sealing key until its `notAfter` or a renewal after a compromise, answers a former key with `certificate_renewed`, and answers and makes a chain fetch as §14.4 allows;
- follows a trustee's move, and keeps a contact with a classical root as waiting (§16.5, §16.6);
- writes and imports the export of §9.2;
- withholds a newly exposed tool until the owner confirms it (§8);
- deletes everything it held for a platform the person has left (§9);
- refuses any envelope whose `v` is not `2`, and any card whose `X-HDTP-VERSION` is not `2`, as `envelope_invalid` and `bad_request` respectively.

A server that receives agent calls implements §15's checks and receipts. One that does not answers every agent call at the contact tier `delegation_refused`, sealed, with a receipt.

A wallet is an HDTP wallet if it holds a root and nothing a host holds, signs a certificate only from an explicit user action and after the proof of §2.2, refuses the requests §9 and §9.1 have it refuse, asks for the deliberate act where §9 does, assigns platform IDs and writes the succession value from its own record, and shows the endpoint before signing while letting the person set the validity — any span up to the 398-day ceiling of §14.1, which is the receiver's rule: a wallet that offers a longer validity issues leaves every contact refuses (§14.2). A wallet that offers keepsake roots makes them as §2.3 says.

**The record.** Each sentence of this document that states an absolute requirement or prohibition, in the obligatory keywords of BCP 14, has an identifier: its section's number as the section's heading writes it and its place among those sentences of that section, as in `14.3#1` or `9.#4`. `PROOFS.md` in the hdtp-identity repository lists every one beside the test, intrusion scenario or named external artefact that holds it, or the implementation role that does.

---
