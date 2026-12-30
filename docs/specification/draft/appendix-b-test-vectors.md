## Appendix B: test vectors

This draft has no vectors yet, and no implementation has been checked against it. It cannot be released without them. They replace, whole, the vectors of the last released version, which hold to that version's text and not to this one.

The set to be made, each entry reproducible from a label and each refusal naming the rule it fails:

- **Certificates** (§14.1): hybrid roots, with and without an end date; leaves under each, valid, expired, over 398 days, outliving the root; and one refused for each line of the exact profile, for a missing, repeated, critical or malformed HDTP extension, for an ML-KEM key that fails the modulus check, and for a signature with either half wrong.
- **Chains and pins** (§14.2, §14.3): the chain cases, the order of leaves by epoch and `notBefore`, a leaf with a used key, a second platform and a seventeenth.
- **Cards** (§3): a signed card of each succession form, a card and a chain that disagree in each way, and damaged cards that still read.
- **Key credentials** (§14.6): one of each purpose; and one refused for each rule, an earlier leaf's and a lower epoch's among them.
- **Envelopes** (§13): both forms, each way, and one signed with P-256 whose `s` is over `n/2`, with the plaintext and the sealing seeds; an envelope with a member missing, added, repeated or misspelled; a call and a result sealed for another root under the same keys; X-Wing's published vectors, and draft-ietf-hpke-pq's for this suite.
- **Delegation** (§15): chains of one to four grants, every attenuation broken once, an agent call and its receipt, a denial and its receipt.
- **A new root** (§16): a trustee's record, history, bucket and switch; a recovery; a hand-over from an Ed25519 and from a P-256 root; two faces; a replayed answer; an appointment after the closing date.
- **Derivation** (§2.1, §2.3): the five seeds for one PRF output, and the hybrid and the classical root they make; a keepsake, with and without a lock, its certificate and its two codes.
- **The export** (§9.2): one file with a member of each kind, and one refused for each check.

---

*End of HDTP.*
