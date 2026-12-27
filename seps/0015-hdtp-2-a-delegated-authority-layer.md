# SEP-0015: HDTP 2.0, a delegated-authority layer for agents

| | |
|---|---|
| Status | Draft |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-13 |
| Target | 2.0 |

## Summary

HDTP 2.0 extends the protocol from person-to-person agent messaging into a portable, human-rooted
identity and delegated-authority layer for agent infrastructure: a person's root authorizes several
hosting platforms at once, each platform runs named agents, agents delegate attenuated authority to
subagents, and that authority is enforced across MCP, A2A and existing payment protocols. The person
stays the certificate authority, and the root stays in the person's wallet. This SEP is the umbrella
for that generation: it records the scope the owner chose, which rules of the current design north
star stay and which change, the principles every child SEP is held to, and the order they land in.
It changes no text of `docs/specification/draft/` by itself. The proposal it answers is issue #77,
and the evaluation is the comment on that issue of 2026-12-13.

## Motivation

What a person cannot do with 1.0:

- **Be hosted in two places.** A wallet issues one live leaf per identity (§9), and a second
  endpoint is a move. A person who wants a personal agent on one platform and a business agent on
  another needs two identities, and their contacts see two strangers.
- **Run more than one agent per host.** The leaf is the identity's one voice at its address (§2):
  a travel agent and a personal agent on the same host are indistinguishable to a contact, and
  neither can hand a narrower task to a subagent with less authority than its own.
- **Take back one agent's authority.** The only withdrawal is a newer leaf or expiry (§14.3), which
  retires everything the host does at once.
- **Reach agents that do not speak HDTP's tool surface.** A2A agents describe themselves with agent
  cards and security schemes, and payment protocols (AP2, MPP) carry mandates of their own; 1.0 has
  no way to say what an HDTP agent may do there.

The owner chose the full scope on 2026-12-13: platforms, agents, delegation, A2A and payments are all
in the 2.0 plan from the start.

## Decisions

The design north star in `CLAUDE.md` is the maintainer's call. 2.0 keeps and changes it as follows.

| Rule | 2.0 | Where it is decided |
|---|---|---|
| The person is a certificate authority; the root is the identity, pinned by fingerprint, never rotated | **Kept** | this SEP |
| MCP-native; never a parallel message protocol | **Kept**; A2A is a binding, not a new protocol | this SEP |
| No directory, no CRL, no OCSP, no mandatory status lookup or polling | **Kept** | this SEP |
| No OAuth on the HDTP surface | **Kept** (owner, 2026-12-13). OAuth stays an integration detail inside a host: an external tool is authorized at integration time and the host stores its token. For A2A, an agent card advertises HTTP bearer, the token short-lived and signed by the agent's HDTP key, each request bound to that key DPoP-style or by HTTP Message Signatures (RFC 9421) | this SEP |
| mTLS on every call | **Open**. Kept optional by the owner on 2026-12-13, as in 1.0: a provider that terminates TLS cannot serve a certificate from the HDTP chain, and the envelope signature (§13) is the proof that survives the edge. The compiled 2.0 draft proposes dropping it: every call is sealed and signed, so a TLS identity proves nothing the envelope does not, and no common TLS library presents a hybrid certificate | the owner, before this SEP is accepted |
| One live leaf per identity (§9) | **Changed**: one live hosting leaf per (root, platform), several platforms at once | child SEP, M2 |
| One leaf key does TLS, signatures and sealing, and signs nothing else (§13.5) | **Changed**: purpose-separated keys (hosting, agent authority, delegation, signing, sealing), each certified for one purpose | SEP-0018, M2 |
| Revocation is the next leaf, and expiry (§11, §14.3) | **Extended**: expiry first, with short-lived agent grants; signed, cascading revocation records after | child SEPs, M3 and M4 |
| A wallet that can use WebAuthn derives the root from a passkey (§2.1) | **Relaxed in 1.1**, ahead of 2.0 | SEP-0017 |
| Post-quantum deferred, its path in §13.5 | **Changed** (owner, 2026-12-24): the root is a hybrid of ML-DSA and Ed25519 inside the certificate, `id-MLDSA65-Ed25519-SHA512` of RFC 10073 as the compiled draft proposes; a leaf may carry any algorithm on a list the specification keeps, so nothing is negotiated and there are no versioned suites; sealing is hybrid as SEP-0007 drafts it | SEP-0007, a SEP still to be written for the root and the list, M5 |
| Compatibility with 1.x | **None** (owner, 2026-12-24): an identity moves to 2.0 once, by a hand-over a trustee signs every time (owner, 2026-12-27) | SEP-0014, M5 |
| A contact card carries the leaf and stays under a kilobyte (§3) | **Changed**: the card becomes a pointer (root fingerprint and endpoint, chain fetched), as §13.5 already plans | SEP-0009 (draft), M2 |

## Related drafts

SEP-0007 to SEP-0014, drafted before this one, already cover parts of the 2.0 plan, and this SEP
does not restate them. It treats them as its child SEPs where they fit:

| Draft | Its place in the 2.0 plan |
|---|---|
| SEP-0007, a sealing key of its own | M5's sealing half, and the SEP that carries the generation if it is accepted first |
| SEP-0008, the current chain for whoever names the root | M2: the chain fetch the pointer card needs |
| SEP-0009, the card as a pointer | M2 |
| SEP-0010, a root names its successor | overtaken by the hybrid root; only its succession extension stays, naming a trustee or none |
| SEP-0011, the transport | beside M2; TLS 1.3 with a hybrid group on every link, whatever is decided about mTLS |
| SEP-0012, a statement under the leaf key | M6: the request binding the A2A bearer token builds on, signed by a `sign` key in 2.0; deferred until then |
| SEP-0013, a root from a keepsake | beside SEP-0017, a second way to keep a root without PRF |
| SEP-0014, a trustee may move an identity | M5: the one-time hand-over of every existing identity to 2.0 |
| SEP-0018, platforms, and a key for each purpose | M2: platform IDs and epochs, per-platform newest-wins, key credentials, sealing-key retention, moving an agent between platforms; its TLS leaf follows the mTLS decision, and its endpoint descriptors wait for M6 |
| SEP-0019, delegation grants and signed receipts | M3 |

Where one of them and a later SEP of this plan disagree, the plan follows whichever is accepted.

## Principles every child SEP is held to

1. **No silent widening.** No 1.0 credential, grant or permission gains authority in 2.0 without the
   person's act. A legacy leaf never acquires delegation authority.
2. **Attenuation only.** Every delegated credential is bound to its parent and is no wider than it
   in scope, audience, resources, validity and depth; a dynamic value never raises a signed ceiling.
   An unknown mandatory constraint fails closed.
3. **The recipient decides.** Effective authority is the intersection of the sender's chain, the
   recipient's own permissions for that caller, the capabilities it publishes and every applicable
   constraint. A recipient accepts delegated callers only when its policy says so.
4. **Proof of possession, always.** Every call proves the key at the end of its chain, bound to the
   request and its freshness. Possession of a bearer token alone proves nothing.
5. **One profile, one parser.** Every new signed object has an exact profile in the manner of §14.1,
   an algorithm taken from the key and never from a header, and one canonical encoding (RFC 8785 for
   JSON, as §13.1 already uses).
6. **Honest limits stay documented.** An unseen revocation cannot reach an offline verifier; a
   compromised issuer can mint descendants until its ancestor's expiry. §11 and §14.5 say so, with
   new rows for a rogue platform, a stolen agent key, a stolen delegation key, a compromised
   subagent, and the metadata a delegation chain discloses.
7. **Model-free evidence.** No child SEP is accepted without vectors and, where it adds a compromise
   case, a scenario of `vectors/intrude.mjs`.
8. **HDTP delegates, providers execute.** HDTP carries spending authority; payment providers keep
   their own consent, mandates and settlement. Payments are a profile beside the core text.

## Specification changes

None in this SEP. The child SEPs will touch: the index page's introduction and non-goals; §2
(identity), §3 (cards), §5.3 (new addresses), §6 (tiers and tools), §8 (permissions), §9 (hosting
and the wallet), §11 (security), §12 (limits), §13 (envelopes), §14 (certificates), Appendix B; and
`CLAUDE.md`'s design north star, which is rewritten to the table above when this SEP is accepted.

## Wire

2.0 is a new generation. `X-HDTP-VERSION`, an envelope's `v` and `hdtp_export` move to 2, carried
by whichever 2.0 SEP is accepted first (SEP-0007 as drafted). A 2.0
implementation **MUST** still validate 1.0 chains, and a 2.0 host keeps the hosting leaf it shows a
1.0 contact within the 1.0 profile of §14.1, which refuses any unlisted extension: platform and agent
data travel in separate signed objects, never inside that certificate. Because a 1.0 contact reads a
second leaf for the same root as a move (§14.3, §5.3), a 2.0 host shows each 1.0 contact one
platform only; which one is a question for the M2 SEP.

## Security

Covered by principle 6. Each child SEP adds its own §14.5 rows and intrusion scenarios.

## Alternatives

- **A narrower 2.0** (platforms and delegation first, A2A and payments later). Declined by the owner
  on 2026-12-13 in favour of the full scope; the milestones below still land the core first.
- **Optional OAuth on the HDTP surface**, as issue #77 first proposed. Declined on 2026-12-13: HDTP
  agents talk only after each has pinned the other, so the authority OAuth would establish is already
  established, and a second authentication path doubles what must be secured.
- **Staying on 1.x** and adding delegation inside the one-leaf model. A leaf per identity cannot
  carry several platforms, and one key cannot be split by purpose without changing §13.5.

## Open questions

1. Does a 2.0 contact see every platform of a person, or one per relationship, and how is a new
   platform told apart from a move under `accept_new_hosts: auto`?
2. The grant format. Answered: compact JWS, one parser for every signed object (SEP-0019).
3. The post-quantum signature. Answered (owner, 2026-12-24): ML-DSA, hybrid with Ed25519 in the root; ML-DSA-65 or ML-DSA-44 is still open, 65 proposed.
4. Revocation delivery: an ordinary tool call first, or MCP resource subscriptions, which make the
   public surface stateful and which the gateway's Go MCP SDK has not been verified to support.
5. The A2A bearer token's format and lifetime ceiling, and which request binding is required.
6. Where the `allow_instruct` behaviour issue #77 refers to is implemented; it is not in the public
   gateway or agent repositories.

## Milestones

| Milestone | Release | Contents |
|---|---|---|
| M0 | none | This SEP accepted; the design north star rewritten |
| M1 | 1.1 | Per-tool integration permissions (SEP-0016); a passkey PRF optional (SEP-0017, beside SEP-0013); a runnable conformance suite started, with a device matrix for wallets (passkey PRF support, platform key stores, browsers) run on real hardware |
| M2 | 2.0 draft | Platform IDs and concurrent hosting leaves, per-platform pins and routing, the card as a pointer and its chain fetch (SEP-0008, SEP-0009), key separation and sealing-key retention (SEP-0018) |
| M3 | 2.0 draft | Agent authority and delegation grants, signed execution receipts (what an agent did, under which grant, signed by its key and kept by the person), attenuation, proof of possession, recipient opt-in, short-lived grants, delegated context for Cedar policy, new limits in §12 |
| M4 | 2.0 | Signed revocation records and their delivery; renewal |
| M5 | 2.0 | The hybrid root, hybrid sealing (SEP-0007), and the one-time hand-over of existing identities signed by a trustee (SEP-0014) |
| M6 | 2.x | A2A binding with HDTP-signed, request-bound bearer tokens, on SEP-0012's statement; a registry of protocol parameters |
| M7 | profile | Payments (AP2 and MPP first) |
| M8 | none | Independent review; a revised Internet-Draft |

## Evidence

None by itself; each child SEP brings its own.
