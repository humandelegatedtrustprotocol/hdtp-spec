# SEP-0019: Delegation grants, and a signed receipt for every agent call

| | |
|---|---|
| Status | Accepted (by the owner, 2026-12-27) |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-18 |
| Target | 2.0 |

## Summary

An **agent** is a key of one platform (SEP-0018), certified for the purpose `agent`. It acts for the
person only under a **grant**: a short-lived signed object that names the agent's key, the contacts it
may call and the permissions it may use there. An agent may hand a narrower task to a subagent by
signing it a **sub-grant**, and every link of that chain can only narrow its parent: fewer recipients,
fewer permissions, a shorter life, less depth, tighter constraints. A chain has at most four links and
is checked offline, from the pinned root down, with nothing fetched. Every call an agent makes is
sealed and signed by the agent's own key over the exact request, and the recipient decides it against
the intersection of the chain, its own permissions for that contact, the tools it exposes and its own
policy, and only when its owner has turned delegated callers on for that contact. Each decision,
permit or deny, comes back as a **receipt** the recipient signs over a hash of the agent's signed
request, so the two halves together are a record of what the agent asked, under which grant, and what
was decided, signed by both sides and kept by both people. It is milestone M3 of SEP-0015 and is part
of the 2.0 generation.

## Motivation

Issue #77, parts 3 and 4, and the venues HDTP is meant for. Under 1.0 the leaf is the identity's one
voice at its address (§2): every call a host makes is the person's, so a contact cannot tell the
person's own agent from a narrow helper it started for one errand, and nobody can give the helper
less authority than the host holds. The only withdrawal is a newer leaf or its expiry (§14.3), which
ends everything at once. And nothing records, in a form the other side can check, what an agent asked
for and what it was allowed to do; the owner's audit log (§9) is the host's own word.

The groups HDTP is being taken to ask exactly this. OpenID's AAuth working group (formed November
2026) covers agent identity, delegation and revocation; AuthZEN's MCP binding decides each `tools/call`
but has no actor or delegation chain; the IETF audit work asks for traceable delegation. SEP-0015
records the shape HDTP owes them, as principles 2 to 4 (attenuation only, the recipient decides, proof
of possession always) and milestone M3 (grants, attenuation, short-lived grants, recipient opt-in,
delegated context for policy, signed execution receipts, new limits). SEP-0018 reserved the key
purposes `agent` and `delegate` for it. This SEP is that text.

## Specification changes

Sections touched: §2 (`identity.md`), §6 (`mcp-server.md`), §8 (`permissions.md`), §9
(`hosting.md`), §11 (`security.md`), §12 (`errors-limits-conformance.md`), §13 (`sealed-envelopes.md`),
§14.5 (`certificates.md`), and a new section, *Delegation* (`delegation.md`), with its entry in the
table of contents. All three new objects are compact JWS (RFC 7515), the encoding chosen once for
SEP-0012, SEP-0018 and this SEP so that HDTP has one parser: canonical JSON (RFC 8785) for header and
claims, the algorithm taken from the verifying key and never from a header, Ed25519 or P-256, unknown
members refused rather than ignored.

### Agents (§2, and the key credential of SEP-0018)

> An **agent** is a key a platform's host holds for one of the person's agents. The host certifies it
> with a key credential (SEP-0018) of purpose `agent`, which carries one claim more than the other
> purposes, `agent`: 16 random bytes, base64url, that the host assigns when the agent is created and
> never reuses. The `agent` claim is an identifier, never a name; a display name, where a host shows
> one, is untrusted text (§3). An agent belongs to one platform: an agent moved to another platform
> is a new agent, with a new `agent` value, and a contact that lists agents in `accept_delegated`
> adds it again. An agent key **MUST NOT** sign
> envelopes for the host, cards, statements, key credentials or descriptors: it signs agent calls and
> sub-grants, and nothing else.
>
> A host's **delegation key** is a key it certifies with a key credential of purpose `delegate`. It
> signs first grants (below) and nothing else. A host **MUST** keep it apart from the process that
> runs agents, as SEP-0018 asks for the hosting key.

### Grants (new section, *Delegation*)

> **Grant.** A grant is a compact JWS with `typ` `hdtp-grant+jws`, and a `kid` naming the signing
> key's credential by its `jti`. Its claims are exactly:
>
> | Claim | |
> |---|---|
> | `root`, `platform`, `epoch` | the person's root fingerprint, and the platform and epoch of SEP-0018 |
> | `iss` | the RFC 7638 thumbprint of the key that signs the grant |
> | `sub` | the RFC 7638 thumbprint of the agent key the grant is for |
> | `agent` | the `agent` claim of that key's credential |
> | `parent` | the base64url SHA-256 of the parent grant's compact serialisation; absent in a first grant |
> | `aud` | the recipients: an array of 1 to 16 root fingerprints, each of an active contact of the person; there is no wildcard, and an owner who wants more recipients issues more grants |
> | `perm` | the permissions: an array of 1 to 64 names of §8, per-tool names of SEP-0016 among them |
> | `depth` | how many further links may follow this one, 0 to 3 |
> | `cnst` | the constraints: an object, possibly empty, of names from the registry below |
> | `nbf`, `exp` | integer seconds; `exp − nbf` at most 86 400, **RECOMMENDED** 3 600 |
> | `jti` | 16 random bytes, base64url |
>
> A **first grant** is signed by the platform's delegation key and is issued only by the owner's act:
> the host shows the owner the agent, the recipients, the permissions and the lifetime, and issues
> nothing the owner did not approve. A standing approval ("this agent may book with these three
> contacts every day") is a policy the host keeps and the owner can see and withdraw; each grant it
> issues still lives at most a day. A **sub-grant** is signed by the agent key its parent names in
> `sub`, for another agent key of the same platform.
>
> **Attenuation.** A verifier **MUST** refuse a chain unless, for every link after the first:
> `aud` is a subset of the parent's; every name in `perm` is one the parent holds, where
> `integration.<slug>` holds every `integration.<slug>.<tool>` and nothing else holds more than
> itself; `depth` is less than the parent's; `nbf` is no earlier and `exp` no later than the
> parent's; every constraint of the parent is present, no weaker by that constraint's own rule; and
> `root`, `platform` and `epoch` equal the parent's. A dynamic value in a call never raises a signed
> ceiling.
>
> **Constraints.** A constraint is added to the registry by an enhancement proposal, and only so,
> with its value's type, its "no weaker" rule and how a recipient enforces it. A verifier **MUST**
> refuse a grant that carries a constraint it does not know: a constraint is always mandatory. The
> first registry has one constraint; a limit on a tool's arguments waits for an enhancement proposal
> with a real case, since a schema language would be a second parser:
>
> | Constraint | Value | No weaker when | Enforced by |
> |---|---|---|---|
> | `calls` | integer, 1 to 10 000 | less or equal | the recipient counts each call it permits against every grant of the chain, by that grant's `jti`, and refuses a call once any grant's count is spent |
>
> **The chain.** A chain is a first grant and zero to three sub-grants, first grant first. Every
> grant in it travels with the key credential of the key that signed it. A verifier checks a chain
> offline: the platform's hosting leaf by §14.2 and SEP-0018, each credential under that leaf at the
> platform's current epoch and for its purpose, each grant's signature under the key `iss` names,
> each `parent` hash, each `sub` against the next link's `iss`, attenuation, and every `nbf` and
> `exp` against its clock with no more than 60 seconds of skew. Nothing is fetched.

### Agent calls (§13)

> **An agent call MUST be sealed.** A host carrying a call for an agent sends it as `sealed_call`
> (§13.2) with two changes: `sig` is made with the agent's key, not the host's `sign` key, and the
> plaintext carries a member `agent`, an object of `cred`, the agent key's credential, and `grants`,
> the chain. The `chain` or `leaf` member stays the platform's, by §13.2's rule. A receiver verifies
> `sig` under the key the last grant's `sub` names, so the signature binds the exact request, its
> `msg_id`, its `ts` and its `exp`, and §13.3's replay rule is its freshness. An agent call never
> travels as plain MCP over mTLS: a TLS session proves the host, not the agent.
>
> A receiver **MUST** refuse (`delegation_refused`) an agent call whose last grant's `aud` does not
> hold the receiver's own root, and (`grant_invalid`) one whose chain fails any check above. The
> error is sealed back, as every error after opening is (§13.2).

### The recipient decides (§8)

> A delegated call is allowed only when the owner has turned it on: a per-contact setting
> **`accept_delegated`**, `off` by default, `on`, or a list of `agent` values the owner has seen. A
> receiver **MUST** refuse (`delegation_refused`) every agent call from a contact for which it is
> `off`, or whose agent is not on the list.
>
> The call's **effective permissions** are the intersection of the last grant's `perm`, the
> permissions the owner granted that contact (§8), and the tools the receiver exposes. A receiver
> **MUST** dispatch a delegated call only for a tool in that intersection, and only when every
> constraint of the chain holds; otherwise it answers `permission_denied`. A delegated caller's
> `tools/list` shows exactly the intersection. `update_contact`, `remove_contact`, `redeem_invite` and
> `request_contact` are never available to an agent call: a contact relationship is the person's,
> not an agent's.
>
> **Policy context.** A receiver that evaluates its own policy (Cedar, an AuthZEN decision point, or
> its own rules) gives it, besides the 1.0 facts: the caller's root, platform and `agent`; the
> chain's length and each link's `jti`; the effective permissions; and the constraints. A policy may
> narrow further and **MUST NOT** widen. The shape of that context for Cedar is in the Evidence.

### Receipts (§13, §9)

> **Receipt.** For every agent call it opened, a receiver signs a receipt and seals it back in the
> result plaintext as a member `receipt`, beside `result` or `error`. A receipt is a compact JWS with
> `typ` `hdtp-receipt+jws`, signed with the receiver's `sign` key (SEP-0018) and carrying that key's
> credential and the receiver's chain as any result does. Its claims are exactly:
>
> | Claim | |
> |---|---|
> | `root`, `platform`, `epoch` | the receiver's |
> | `req` | the base64url SHA-256 of the agent's signed bytes, `protected ‖ enc ‖ ct` of the request envelope |
> | `caller` | an object of the caller's `root`, `platform` and `agent` |
> | `grant` | the last grant's `jti` |
> | `tool` | the tool called, or `tools/list` |
> | `decision` | `permit` or `deny` |
> | `error` | the §12 code the caller was answered; absent on `permit` |
> | `out` | the base64url SHA-256 of the canonical JSON of the result; absent on `deny` |
> | `authz` | optional: the base64url SHA-256 of a policy request and its decision, when an external decision point decided (the AuthZEN profile fixes their form) |
> | `iat`, `jti` | integer seconds, and 16 random bytes, base64url |
>
> The request, signed by the agent, and the receipt, signed by the receiver over its hash, are the
> two halves of one record. Neither side can later deny its half, and neither can alter the other's.
>
> A receiver signs a receipt for a denial too, and it tells the caller no more than the error did:
> `grant_invalid`, `grant_expired` or `delegation_refused` where those apply, and
> `permission_denied` for every refusal by permissions, constraints or policy, whatever the reason.
> The policy's full reason stays in the receiver's own audit log.
>
> **Keeping them.** A sending host **MUST** keep each agent call's request envelope and its receipt,
> with the chain, in the owner's audit log (§9) for 90 days unless the owner deletes them sooner,
> show them to the owner, and carry them in the export (§9.2). A receiving host **MUST** keep its own
> copy the same way for its owner. The owner may export or delete them at any time; a host deletes
> none sooner on its own. A result without a valid receipt is an unconfirmed call: the sending host **MUST** show it to
> the owner as such and **MUST NOT** treat it as permitted for any later step. A receiver **MUST NOT**
> sign a receipt for a call it did not open; a call it could not open has no agent to answer to.

### Withdrawal

> A grant ends at its `exp`. The owner ends an agent's authority sooner by stopping its host from
> issuing it grants, which ends it at the last grant's `exp`, or at once by a platform reset
> (SEP-0018), which ends every credential, and with them every grant, at each contact that sees the
> new epoch. Signed, cascading revocation of one grant is SEP-0015's M4.

### Limits (§12)

New rows: a chain of at most 4 grants; a grant's compact serialisation at most 2 048 bytes; `aud` at
most 16 roots and `perm` at most 64 names; a grant's life at most 86 400 seconds; a receipt at most
1 024 bytes. New error codes: `grant_invalid` (a chain fails a check of *Delegation*),
`delegation_refused` (the receiver does not accept this delegated caller, or is not in `aud`), and
`grant_expired` (the chain was valid and its time has passed), each answered sealed.

## Wire

Part of the 2.0 generation, carried by whichever 2.0 SEP is accepted first (SEP-0015). New: the
`agent` claim and the `delegate` purpose of a key credential, three JWS types, the `agent` member of a
request plaintext, the `receipt` member of a result plaintext, a per-contact setting, three error
codes. A 1.0 verifier cannot check any of it, so a host **MUST NOT** send an agent call to a contact it
knows only as 1.0. A person's agents reach a 1.0 contact only as the host itself, without a grant, and
only where the owner has said so.

## Security

New rows for §14.5:

| The attacker holds | What stops it | What remains |
|---|---|---|
| **An agent key** | Its credential's `exp` and its last grant's `exp` (a day at most, an hour recommended); it reaches only `aud`, only within the intersection, only where `accept_delegated` is on | calls within that grant until it ends; every one leaves a receipt at both sides |
| **A delegation key** | It issues first grants only, each at most a day; the next renewal or a reset ends its credential | grants to agents of its platform, to contacts that accept delegated callers, until a reset reaches them |
| **A compromised subagent** | Its sub-grant is no wider than its parent and `depth` stops further links | what its own grant allows, until it ends |
| **A replayed call** | §13.3's `msg_id` record and `exp`; `calls` counts only permitted calls | nothing |
| **A receipt forged by the caller's host** | It must verify under the receiver's `sign` key and chain | nothing |
| **A receiver that refuses to sign receipts** | The sending host shows the call as unconfirmed | the call's effect, which the receiver alone can see |

Domain separation: each JWS has its own `typ`, checked first, so a grant is never read as a key
credential, a descriptor (SEP-0018), a statement (SEP-0012) or a receipt.

Honest limits, for §11: an offline verifier cannot learn of a withdrawal it has not seen, so a grant is
good until its `exp`; that is why grants are short. A stolen issuing key can mint descendants until its
own credential ends. A chain discloses to each recipient the agents, recipients and permissions of the
links above it; a person who does not want one contact to see another named in `aud` gives each its
own grant. A receipt records that a call was decided, not that its effect happened as the result says.

## Alternatives

- **OAuth token exchange (RFC 8693) or OAuth on the HDTP surface.** Declined in SEP-0015: the parties
  have already pinned each other, and a second authentication path doubles what must be secured.
- **Biscuit, UCAN or macaroons as the grant format.** Each carries attenuation natively. Biscuit's
  Datalog and UCAN's DID-based issuers are each a second parser and a second identity model beside
  §14's; macaroons' shared-secret caveats cannot be checked by a recipient that did not mint them.
  Declined for that reason.
- **AAuth's person server.** A server that issues agent tokens for the person is the one place HDTP
  has no: the root is in the wallet and the chain is checked offline.
- **Receipts as the host's audit log only.** That is 1.0: the host's own word, which the other side
  cannot check and the host can rewrite.

## Open questions

None. Settled on 2026-12-19:

1. Names: `hdtp-grant+jws`, `hdtp-receipt+jws`, the plaintext members `agent` and `receipt`, the
   setting `accept_delegated`, and the codes `grant_invalid`, `grant_expired` and
   `delegation_refused`, in the naming of SEP-0018 and §5.3.
2. Encoding: JWS for SEP-0012, SEP-0018 and this SEP, one parser; no capability format beside it.
3. Recipients: explicit only, no wildcard.
4. Denials: a receipt is signed for every denial, and a refusal by permissions, constraints or policy
   is always `permission_denied`; the reason stays in the receiver's own log.
5. Keeping receipts: 90 days by default; the owner may export or delete them at any time.
6. An agent moved to another platform is a new agent, with a new `agent` value.
7. Argument limits: not in the first registry; they wait for an enhancement proposal with a real case.

## As the 2.0 draft takes it

The compiled 2.0 draft (branch `hdtp-2.0`, `docs/2.0-compile-notes.md`) takes this SEP as section 15,
with these changes:

- `calls` counts against every grant in the chain, not the last alone; counted by the last, an agent
  could multiply its budget with sub-grants (choice 24). The constraint's row above says so. It counts
  the tool calls a host executes, each host of a recipient on its own.
- No tool without a permission is open to an agent call, `get_card` among them.
- A grant's `exp` is no later than that of the credential its `kid` names, and the grants' credentials are
  checked with the grants, not with the sender's proof.
- An envelope whose sender cannot be proven, an agent call whose certificate chain, agent credential or
  `sig` fails included, is refused in plaintext, also after it opened: there is no proven key to seal to or to answer with a receipt
  (choice 34).
- A result is bound to the party called, so another contact on the path cannot answer (choice 22).
- A list in `accept_delegated` holds each agent as its platform ID and its `agent` value joined by `.`, since each platform assigns its own (section 8).
- A result plaintext has no member `error`: a refusal is the tool result every refusal is, and `permit`
  means that the call was dispatched.
- A receipt is owed only at the contact tier and within the caller's budget, and a receiving host keeps
  the calls it permitted: otherwise a stranger could make it sign and store without end.
- A message to a contact the owner lets an agent write to stays the host's own call, labelled
  `agent`, and needs no grant; otherwise, with `accept_delegated` off by default, agents could write to
  nobody at first. Open there (choice 21).
- A grant's compact serialisation is at most 9 KiB: 2 048 bytes do not hold the 16 roots and 64 names
  the Limits above allow.
- There is no 1.0 contact in 2.0 (the owner's decision of 2026-12-24), so the Wire section's rule for
  1.0 contacts falls away, and with mTLS no longer the way calls travel, an agent call is always the
  sealed call this SEP describes.
- The claim `epoch` of a grant and of a receipt is gone, with the epoch itself (SEP-0018).
- A tool's name is at most 64 bytes, and a receipt leaves out a `tool` or a `grant` it cannot name.

## Evidence

To come before release: grant, chain and receipt vectors (valid, and refused for each attenuation
rule and each check); intrusion scenarios in `vectors/intrude.mjs` for each new §14.5 row; a Cedar
schema for the policy context; the AuthZEN profile's mapping of a receipt's `authz`; and a gateway
branch where one person's agent hands a narrowed task to a subagent that calls a second person's host,
with both owners' audit logs holding the same two-half record.
