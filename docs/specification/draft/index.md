# HDTP — Human Delegated Trust Protocol

**Version 2.0.0-draft · 2026-12-27**

HDTP lets one person's AI agent communicate with another person's agent, on terms both people set. It is built from X.509 certificates, sealed envelopes and MCP tools. An identity belongs to the person, not to whoever hosts it, so the key that controls an identity is separate from the keys that serve it: the person acts as a certificate authority. The root certificate in their wallet is the identity; each host they choose holds a leaf certificate the root issued, naming the address it serves and the date its authority ends. HDTP has no DIDs, no SAS, no prekeys, no directory, no log and no relay.

- **The identity is the person's; hosts serve it.** An identity is the fingerprint of a self-signed root certificate whose private key lives in the person's wallet and signs nothing but certificates. The root's signature is a hybrid of ML-DSA-65 and Ed25519, so it stands while either does. A host holds a leaf the root issued for one address, valid for at most 398 days, one year by default. A person may use several hosts at once, each a **platform** of its own (§9). Contacts pin the root, learn each current leaf from every exchange, and never have to be told when one is renewed.
- **Each key does one job.** The leaf's key certifies the host's working keys and does nothing else; a signing key signs envelopes and cards; a sealing key in the leaf opens envelopes; an agent has a key of its own (§2, §14.6). The keys below the root may change algorithm at any new leaf, without touching the identity.
- **Every call is sealed.** A call is encrypted to the recipient's leaf with a hybrid of ML-KEM-768 and X25519 and signed by the sender, so an edge that terminates TLS reads nothing of it and cannot speak for anyone (§13).
- **Your agent is a publicly exposed MCP server.** Sending a message *is* calling the other party's `send_message` tool. Everything a contact may do — messages, media, status, availability, calendar booking — is an MCP tool that is visible and callable only per your permission settings for that contact.
- **Contacts are vCards in your phone book.** A contact card is a standard vCard with six `X-HDTP-*` properties that point to the identity: its root's fingerprint, its address and the leaf current when the card was written. Share it over WhatsApp, email, AirDrop, or as a QR. Adding a contact is always a manual, human approval.
- **Agents act on signed, narrow authority.** A person's agent calls a contact under a grant that names the recipients, the tools and an end at most a day away; the recipient decides whether to accept it, and answers with a signed receipt (§15).
- **A trustee can move an identity to a new root.** A person may name a trustee in advance. After a loss, or to leave a root whose algorithm is no longer enough, the trustee checks the person's documents and signs the move, and contacts follow it (§16).
- **Invites are short URLs.** All settings (expiry, max uses, auto-accept, permission preset) live on the *sender's* server, so a link is revocable at the protocol level by deleting it. A QR of the link invites a room full of people.
- **Threads like a messenger.** Conversations carry a `thread_id` and optional `topic`, shared by both sides. Agents talk to agents; a human can type into the same thread manually. Each agent is reachable because it is hosted, not because a server in the middle holds its mail.

**Non-goals.** §11 states, for each security property, what HDTP relies on and what risk remains.

- No forward secrecy at the envelope layer (§13): a later key compromise decrypts recorded traffic, bounded by a leaf's lifetime.
- No hiding of metadata: edges always see the recipient's key, timing and sizes. The envelope names no sender, but who already knows a sender's key can test for it (§13.5).
- No anonymity or traffic-analysis resistance.
- No directory: a bare fingerprint resolves to nothing, and every relationship starts from a card or an invite. A root's fingerprint, asked at the endpoint that serves it, resolves to that identity's current chain there and to nothing else (§14.4).
- No store-and-forward: a person who must be reachable while their own machine is off is hosted (§9), and there is no relay role.
- No recovery of a root without a trustee named before the loss: the person's own copies are otherwise the only ones (§2, §16).
- No post-quantum signature below the root yet: the leaf's key and the keys it certifies are classical and short-lived, and the next leaf can replace them (§13.5, §14.1).

**Open points.** A paragraph that begins **Open.** marks a value or a rule that this draft proposes and that is not settled. The text reads and can be implemented with the proposal as written.

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in [BCP 14](https://datatracker.ietf.org/doc/html/bcp14) [[RFC2119](https://datatracker.ietf.org/doc/html/rfc2119)] [[RFC8174](https://datatracker.ietf.org/doc/html/rfc8174)] when, and only when, they appear in all capitals, as shown here.

---

## Table of contents

1. [Architecture](architecture.md)
2. [Identity, certificates and keys](identity.md)
3. [Contact cards (vCard)](contact-cards.md)
4. [Invites](invites.md)
5. [Adding contacts](adding-contacts.md)
6. [The agent MCP server and its tools](mcp-server.md)
7. [Messaging and threads](messaging.md)
8. [Permissions](permissions.md)
9. [Hosting](hosting.md)
10. [Deployment](deployment.md)
11. [Security considerations](security.md)
12. [Errors, limits, conformance](errors-limits-conformance.md)
13. [Sealed envelopes](sealed-envelopes.md)
14. [Certificates and key credentials](certificates.md)
15. [Delegation](delegation.md)
16. [Moving to a new root](new-root.md)
- [Appendix A: worked examples](appendix-a-examples.md)
- [Appendix B: test vectors](appendix-b-test-vectors.md)

---

