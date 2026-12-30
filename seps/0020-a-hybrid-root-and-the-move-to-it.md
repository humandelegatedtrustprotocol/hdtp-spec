# SEP-0020: A hybrid root, and the one-time move to it

| | |
|---|---|
| Status | Accepted (by the owner, 2026-12-30) |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-30 |
| Target | 2.0 |

A `§` here names the released text. A section of the 2.0 draft is written out: "section 14.1".

## Summary

The root's key and signature become a hybrid, ML-DSA-65 with Ed25519 in one certificate
(RFC 10073), so forging a root takes breaking both. Every algorithm a certificate may hold stands in
one list, which only a SEP changes, and below the root a renewal may move to another entry of it.
An identity of 1.x moves to a hybrid root once: its old root signs one certificate that names a
trustee, and the trustee signs the move, as in every other move of SEP-0014. Contacts follow, and
keep the conversation. After a closing date no old root can move.

This SEP argues for text the 2.0 draft already carries, in sections 2, 14.1 and 16.6. Three choices in it are
the owner's: the hybrid inside the certificate and the one-time hand-over (2026-12-24), and a
trustee's signature on every hand-over (2026-12-27).

## Motivation

**A root cannot be renewed.** A leaf is replaced within 398 days, and with it every key below the
root. The root is pinned for years by its fingerprint, and §2 gives it no replacement. Its key in 1.x is
Ed25519 or P-256, and a quantum computer that recovers either from the public key, which every chain
carries, can issue leaves for that identity at every contact. So the root is the one key whose algorithm has to
be right before such a computer exists. The signing keys below it can wait for the next leaf. Sealing
cannot, since what is recorded today can be opened later; SEP-0007 closes that.

**Nobody can say which of the two will fail first.** ML-DSA is young, and Ed25519 falls to a quantum
computer. A hybrid stands while either does.

**Another key is another identity.** A fingerprint is the hash of the root's key, so a hybrid root is a
new name at every contact. Without a way to carry a pin across, everyone on 1.x would start again: new
cards, new approvals, and every conversation cut in two.

## Specification changes

**Section 2, the root.** Its key is `id-MLDSA65-Ed25519-SHA512`: an ML-DSA-65 key and an Ed25519 key in
one SubjectPublicKeyInfo, so that the fingerprint binds both. "Changing an algorithm" is new: a leaf
may carry keys of any algorithm section 14.1 lists, whatever the leaf before it carried, and the root's own
algorithm changes only with the root.

**Section 2.1, deriving it.** Two labels, `hdtp/root/2` and `hdtp/root-pq/2`, give the two seeds from one passkey or
keepsake. `hdtp/root/1` stays for one act, the old root's appointment. New:

> A wallet **MUST NOT** use either seed for any other key: RFC 10073 forbids a component key outside
> its composite.

**Section 14.1, the list.** One table names the algorithms of a root, of a leaf and the keys it certifies, and of a sealing
key (SEP-0007). New:

> An algorithm is added to this table by an enhancement proposal, and only so. From then on any leaf
> may carry it, whatever the leaf before it carried: nothing about the root or a pin changes, and no
> key's algorithm is ever negotiated in a call. A verifier **MUST** refuse a certificate with an
> algorithm it does not implement

> A signature verifies as RFC 10073 says, with an empty application context, and **MUST** be refused
> when either half fails.

> A verifier **MUST** refuse an Ed25519 key of small order: one signature can verify under it for every
> message.

Removed: a P-256 root, and with it §14.1's rule that an ECDSA signature on a certificate is the form with
`s ≤ n/2`, which stays for an appointment only.

A proposal that adds an algorithm also says how a host learns that a contact reads it. One can also end
an algorithm, by a date. §12's limit of 4 KiB for a certificate becomes 8 KiB, and an answer to a chain
fetch may be 32 KiB.

**Section 16.6, the hand-over.** All of it is new. A **classical root** is a root of 1.x. No chain validates under
it any more, and it has one use left: to sign an **appointment**, a certificate whose succession value names
the trustee. The trustee then signs the switch from the old root to the new one, and
contacts check both. New:

> A host **MUST** accept an appointment only when all hold:
>
> 1. `root` is self-signed, hashes to the classical root it has pinned, and had not passed its
>    `notAfter` at the switch's `iat`;
> 2. the appointment verifies under that root's key, names a trustee, and was within its dates at the
>    switch's `iat`;
> 3. the host's own clock has not passed the **closing date**.

A contact still pinned by a classical root is kept and shown as waiting, and is sent nothing until it has moved.
The rest is SEP-0014's: the switch, the trustee's answers and the five checks of section 16.5.

**Sections that follow from these:**

| Section | What changes |
|---|---|
| 2.2 | a wallet validates an appointment by section 16.6 before it returns it |
| 2.3 | the ML-DSA half of a keepsake root's signature is made with FIPS 204's deterministic variant |
| 9.1 | `appoint` and `new_root` in a signing request; `root_cert` up to 8,192 bytes, from 4,096; a host accepts an appointment as the answer for a classical root |
| 9.2 | a contact still waiting travels in an export, the only one whose classical root an importer parses |
| 14.3 | two leaves are one when their `tbsCertificate` is equal, whatever their signature bytes, since whoever breaks one half of a hybrid can make another signature |
| 14.4 | a fetch that names the old root is answered with the new chain and the switch |
| 16.3 | a trustee signs with the root's algorithm |
| 11, 13.5, 14.5 | what remains, as under Security below |
| 12, Appendix B | the sizes, the checklist, and the vectors to be made |

## Wire

A clean break, with no version that speaks both. `X-HDTP-VERSION`, an envelope's `v` and `hdtp_export` are
2, moved once for the whole of 2.0. A 1.x verifier refuses the new certificate by its algorithm, and a
2.0 verifier refuses a 1.x chain the same way.

The break is worth it because a verifier that still took a classical root would be no safer than
that root. The same two hosts can meet again after both have moved, by section 16.6.

What it costs, in bytes of DER. Those of 1.x are Appendix B's `root_a` and `leaf_a`:

| | 1.x | 2.0 |
|---|---|---|
| root | 309 | about 5,600 |
| leaf | 445 | 5,100 to 5,200 |
| chain, sent once and then named by its fingerprint | 754 | 10,700 to 10,800 |

A switch is about 5 KB of text, the whole hand-over about 6 KB, and a chain fetch that carries it about 20 KB.

## Security

- **What it closes.** Forging a leaf by breaking a root's classical key: no chain under a classical root is
  accepted. At a contact that has not followed yet, a broken old root can still make the hand-over,
  until the closing date.
- **What it leaves.** The signing keys below the root are classical, each for the life of its leaf or
  credential (section 13.5), until a proposal adds a post-quantum algorithm to the list for them.
- **The danger in the hand-over.** A trustee's signature on every hand-over does not stop a thief who holds the old
  root. The thief can appoint a trustee with a key and an address of their own, which no contact can
  tell from a real one, and the first move to reach a contact stands: the true person's hand-over is
  then refused there, for good. What the rule does give is one way to move instead of two, and an
  honest person's move that somebody checked against documents. The remedy is to move early.
- **The closing date** is what ends that danger. It is held to each host's own clock, never to a date
  in what it was handed: once a classical signature can be forged, the forger names their own
  trustee, and that trustee writes any date it likes.
- **A lost old root cannot appoint**, so its person starts a new identity.
- **Privacy.** Whoever knew the old root at an address can learn the new one there (section 14.4), and
  a trustee ties the root to a legal name (section 16.8).

Scenarios for `vectors/intrude.mjs`, to be written with the first 2.0 seed: a signature with either half
broken; an appointment by another key, one that names nobody, one out of its dates, and one presented
as a leaf; a hand-over after the closing date; and the thief above, as residual by decision.

## Alternatives

- **ML-DSA-44 with Ed25519.** 2.4 KB less in a chain. Not taken: the size is paid once per contact and
  renewal, and the root is the key that cannot be corrected later.
- **SLH-DSA**, which rests on hash functions alone. A signature of the smallest set is 7,856 bytes, two of them in
  every chain, and signing is slow. SEP-0010 kept it for a successor that is rarely shown.
- **ML-DSA alone.** 64 bytes less in a signature, and nothing left if ML-DSA fails.
- **A second, post-quantum signature in an extension beside the classical one.** A verifier that skips an
  extension it does not know accepts half the proof, and the fingerprint would name the classical key
  only.
- **A successor named in advance** (SEP-0010, withdrawn). It gives a classical root a way out. A root that
  is already hybrid needs none.
- **The old root signs the new one, with no trustee.** Simpler, and nobody has to wait for a trustee. The
  owner chose the trustee every time. A thief is stopped by neither.
- **Both generations side by side.** Every verifier would carry two root algorithms and two rule sets,
  and an identity would be as weak as the older.
- **No closing date.** The hand-over would stay open to a forger for ever.

## Settled with the acceptance

The owner accepted, on 2026-12-30, three values that were open here:

1. ML-DSA-65 in the root, not ML-DSA-44.
2. The closing date is 24 months after 2.0 is released.
3. The trustee signs without the old root beside it: the appointment already proves the old root.

## Open questions

1. What a person does before a trustee exists: proposed as staying on 1.x, or starting a new identity.
   **Nobody can make this move as the text requires until one trustee that meets
   `docs/trustee-requirements.md` is running**, though the wire cannot enforce that (section 16.6).

## Evidence

Measured on 2026-12-30 in scratch programs with a public JavaScript library (`@noble/post-quantum`), nothing of it in this
repository:

- **The hybrid signature.** The key made from the 64-byte private key, and the signature, agree with the
  test vector that the RFC's authors publish for `id-MLDSA65-Ed25519-SHA512`. A signature with one flipped
  bit in either half is refused.
- **The hand-over**, from an Ed25519 and from a P-256 root: certificates in DER, the switch, section
  16.6's conditions, and from section 16.5 the trustee's record, the switch's signature and lineage, its
  listing in the bucket and the new chain. The serial, the age of an answer, rotations and delegations
  were not run. The true move is followed. Refused: a
  switch with no appointment; an appointment by another key, naming nobody, or out of its dates; a
  classical root past its end, or another person's; a move after the closing date; an appointment in the
  place of a leaf; and the second form of its P-256 signature.
- **The danger above**, in the same program: a thief of the old root with a trustee of their own is followed,
  and the true hand-over is refused at that contact afterwards.
- **The sizes** are those programs' certificates, with made-up object identifiers for the three
  extensions.

**Not measured:** any 2.0 implementation, a phone, a browser wallet that signs with ML-DSA, a real
trustee. RFC 10073 itself was read in extracts only. No cryptographer has reviewed this. Appendix B
lists the vectors to be made, from stated seeds and by two implementations.
