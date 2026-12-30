## 15. Delegation

A person's agents act for them at other people's servers. So that a recipient can tell which agent is calling, who let it, and for how much, each agent holds a key of its own and calls under a **grant**: a signed, short-lived statement of the recipients, the permissions and the time. The recipient decides whether to accept such calls at all (§8), and answers each with a signed **receipt**. Everything is checked offline from what the call carries.

A host's own calls — a person typing, a delivery, a card update — are made with its signing key (§13.2) and need no grant. A message an agent writes (`send_message`, `send_media`) to a contact its owner has let it write to is such a call, labelled by `sender` (§7). A host **MUST NOT** carry any other call an agent decided on as its own, without a grant, unless its owner has said so for that contact.

**Open.** Whether an agent's messages need a grant too. Proposed as above: `accept_delegated` is off until an owner turns it on, and agents could otherwise not write to a new contact at all.

### 15.1 Agents

An **agent** is one of the person's agents at a platform, whose host holds a key for it, certified by a key credential of purpose `agent` (§14.6). The credential's `agent` claim is an identifier the host assigns when the agent is created and never reuses; it is never a name, and a display name, where a host shows one, is untrusted text (§3). An agent belongs to one platform. Moving one to another platform, or its platform to another host (§9), is the person's act and makes a new agent, with new keys and a new `agent` value: nothing issued before is accepted for it, and a contact that lists agents in `accept_delegated` adds it again.

### 15.2 Grants

A grant is a signed object of §14.6 whose `kid` is the `jti` of the signing key's credential. Its claims are:

| Claim | |
|---|---|
| `root`, `platform`, `epoch` | the person's root fingerprint, and the platform and epoch the agents belong to |
| `iss` | the RFC 7638 thumbprint of the key that signs the grant |
| `sub` | the RFC 7638 thumbprint of the agent key the grant is for |
| `agent` | the `agent` claim of that key's credential |
| `parent` | the SHA-256 of the parent grant's compact serialisation; absent in a first grant |
| `aud` | the recipients: an array of 1 to 16 root fingerprints, each of an active contact of the person; there is no wildcard |
| `perm` | the permissions: an array of 1 to 64 names of §8 |
| `depth` | how many further links may follow this one, 0 to 3 |
| `cnst` | the constraints: an object, possibly empty, of names from §15.3 |
| `nbf`, `exp` | `exp − nbf` at most 86,400, **RECOMMENDED** 3,600; `exp` no later than that of the credential `kid` names |
| `jti` | 16 random bytes |

A **first grant** is signed by the platform's delegation key and is issued only by the owner's act: the host shows the owner the agent, the recipients, the permissions, the lifetime, the constraints and how many further agents may follow (`depth`), and **MUST NOT** issue what the owner did not approve. A standing approval ("this agent may book with these three contacts every day") is a policy the host keeps and the owner can see and withdraw; each grant issued under it still lives at most a day. A **sub-grant** is signed by the agent key its parent names in `sub`, for another agent key of the same platform.

**Attenuation.** A verifier **MUST** refuse a chain of grants unless, for every link after the first: `aud` is a subset of the parent's; every name in `perm` is one the parent holds, where `integration.<slug>` holds every `integration.<slug>.<tool>` and nothing else holds more than itself; `depth` is less than the parent's; `nbf` is no earlier and `exp` no later than the parent's; every constraint of the parent is present and no weaker by its own rule; and `root`, `platform` and `epoch` equal the parent's.

### 15.3 Constraints

A constraint is added to this table by an enhancement proposal, with its value's type, its "no weaker" rule and how a recipient enforces it. A verifier **MUST** refuse a grant that carries a constraint it does not know.

| Constraint | Value | No weaker when | Enforced by |
|---|---|---|---|
| `calls` | integer, 1 to 10,000 | less or equal | each host of a recipient on its own, counting each tool call it executes against every grant of the chain that carries `calls`, by the caller's root and that grant's `jti`, for as long as it would accept the grant |

A limit on a tool's arguments is not a constraint: it is the policy of the owner whose tool it is (§8).

### 15.4 Agent calls

An agent call is a `sealed_call` (§13.2) with two changes. `sig` is made with the agent's key. And in place of `cred` the plaintext carries `agent`, an object of exactly two members: `cred`, the credential of the agent's key, and `grants`, an array of 1 to 4 objects `{"grant", "cred"}`, the first grant first, each beside the credential of the key that signed it. `chain` or `leaf` stays the platform's.

A receiver verifies the first two of these at step 7 of §13.3, and the third at step 11:

1. `agent.cred`, under the platform's leaf, for the purpose `agent` (§14.6);
2. `sig`, under the key of `agent.cred`, whose thumbprint is the last grant's `sub`;
3. each grant's credential, under the same leaf, for the purpose `delegate` in the first and `agent` in every other; each grant's signature under the key its `iss` and `kid` name, each `parent` hash, each `sub` against the next link's `iss`, each `agent` against the credential of the key `sub` names, the first grant's `root`, `platform` and `epoch` against the leaf, each grant's form and bounds (§12, §15.2), attenuation, and every `nbf` and `exp` with no more than 60 seconds of skew.

The first two are the sender's proof and fail as step 7 says. A failure of the third is `grant_expired` when the only fault is a time that has passed, and `grant_invalid` otherwise. A call whose last `aud` does not hold the receiver's own root is `delegation_refused`. These three are sealed back, as every error after proof is. At another tier than contact an agent call runs nothing and gets no receipt: at the guest tier it is `envelope_invalid` (§13.2), at the pending tier `pending_approval`.

The signature binds the exact request, its `msg_id`, `ts` and `exp`, so §13.3's replay rule is its freshness. A call answered from the record of its own `msg_id` or its envelope's (§6.2, §13.3) is not executed again: it is not counted, and a spent `calls` does not refuse it.

### 15.5 The recipient decides

A receiver **MUST** refuse (`delegation_refused`) every agent call from a contact for which `accept_delegated` (§8) is `off`, or whose agent, by the `agent` claim of its credential, is not on its list.

The call's **effective permissions** are an intersection of tools: those the last grant's `perm` allows by the rule of §8, those the permissions the owner granted that contact allow (§8), and those the receiver exposes. A receiver **MUST** dispatch an agent call only for a tool in that intersection, and only when every constraint holds; otherwise it answers `permission_denied`. An agent caller's `tools/list` shows exactly the intersection and `sealed_call`. A tool that no permission gates, `get_card`, `update_contact` and `remove_contact` among them, is never available to an agent call: a contact relationship is the person's, not an agent's.

A receiver that evaluates a policy of its own gives it the caller's root, platform and `agent`, each link's `jti`, the effective permissions and the constraints. A policy may narrow further and **MUST NOT** widen.

### 15.6 Receipts

For every agent call at the contact tier (§6.1) that its budget admits (§12), a receiver signs a receipt with its signing key and returns it in the result plaintext as `receipt`, beside `result`. It is a signed object of §14.6 whose `kid` is the `jti` of the result's `cred`. Its claims are:

| Claim | |
|---|---|
| `root`, `platform`, `epoch` | the receiver's |
| `req` | the SHA-256 of the bytes the agent signed, `protected ‖ enc ‖ ct` of the request envelope |
| `caller` | an object of the caller's `root`, `platform` and `agent` |
| `grant` | the last grant's `jti`; absent when it cannot be read |
| `tool` | the tool called, whether or not it exists, or `tools/list`; absent when the call names none, or one longer than §12 allows |
| `decision` | `permit` when the call was dispatched, whatever the tool then answered, or answered from the record of its own `msg_id` (§15.4); otherwise `deny` |
| `error` | the §12 code the caller was answered; absent on `permit` |
| `out` | the SHA-256 of the canonical JSON of the result; absent on `deny` |
| `authz` | optional: the SHA-256 of a policy request and its decision, when an external decision point decided |
| `iat`, `jti` | the time, and 16 random bytes |

The request signed by the agent and the receipt signed by the receiver over its hash are the two halves of one record: neither side can later deny its half or alter the other's. A receipt is valid when it verifies (§14.6) under the result's `cred` and leaf, its `root`, `platform` and `epoch` are that leaf's, `req` is the hash of the request sent, `caller`, `grant` and `tool` are that request's, and `decision`, `error` and `out` agree with the answer it came with. A receipt for a denial tells the caller no more than the error did, and a refusal by permissions, constraints or policy is always `permission_denied`; the full reason stays in the receiver's own audit log.

A receipt records that a call was decided, not that its effect happened as the result says. The hash covers the sealed bytes: whoever holds the envelope and the receipt can show that this exact envelope was answered so, and shows what it said only by also giving the plaintext and the means to check it against the ciphertext, which a sender has only if it kept what it sealed.

**Keeping them.** A sending host **MUST** keep each agent call's request envelope and its receipt, with the certificates and credentials that verify them, in the owner's audit log for 90 days unless the owner deletes them sooner, show them to the owner, and carry them in the export (§9.2). A receiving host **MUST** keep its own copy of each call it permitted the same way for its owner. A result that should carry a receipt and has no valid one is an unconfirmed call: the sending host **MUST** show it to the owner as such and **MUST NOT** treat it as permitted for any later step.

### 15.7 Withdrawal

A grant ends at its `exp`. The owner ends an agent's authority sooner by stopping its host from issuing it grants, which ends it at the last grant's `exp`, or at once by a reset of the platform (§9), which ends every credential, and with them every grant, at each contact that sees the new epoch. A renewal of the leaf ends every grant too, with the credential it was signed under (§14.6), and the host issues again those the owner's approval still covers. An offline verifier cannot learn of a withdrawal it has not seen, which is why grants are short. A chain of grants shows each recipient the agents, recipients and permissions of the links above it: a person who does not want one contact to see another named in `aud` gives each its own grant.

---

