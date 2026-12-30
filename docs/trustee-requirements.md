# HDTP trustee requirements (draft)

| | |
|---|---|
| Status | Draft, beside SEP-0014 (accepted 2026-12-27) and section 16 of the 2.0 draft; binds no trustee until it is released with 2.0 |
| Version | 0.1-draft |
| Created | 2026-12-05 |

This document states what a party must do to act as an HDTP **trustee**: the party a person appoints
in advance, which may move their identity to a new root after a loss (`seps/0014-a-trustee-may-move-an-identity-to-a-new-root.md`).
It binds trustees, not the wire. Nothing in it travels in a certificate, a card, an envelope or an
export, and no contact checks any of it: a contact's host trusts a trustee's signature because the
person's own leaves named that trustee, never because of an audit. The person, through the wallet, is
the one who reads a trustee's audit before appointing it.

**What this draft does not yet do.** The standards a trustee would be audited against were recalled by
the designers and read by nobody in drafting it. Each candidate below is marked *to be read before this
document cites it*, and none is cited as an authority. Until each is read at its publisher, the points
here are requirements in plain words, not references to any scheme.

## Scope

A trustee signs these objects and no others, each under a type tag of its own (SEP-0014): switch
statements, bucket answers, rotations of its own key, delegations (to its standby, or of one lineage to
another trustee), releases (one lineage to `none`) and its acceptance of an enrolment. Its first
record is not signed, since contacts authenticate it by the hash in their pin. It never signs, publishes or sends a
document, a document number, a biometric template, a capture, or a digest of any of them.

A trustee holds, for each person enrolled, the lineage (the identity's roots in order, every switch of
it, the trustee's own key history) and a pointer to the identity's current endpoint, which the person deposits
and replaces. Outside the protocol it holds the record of each document check and the ways the person
enrolled to reach it or sign in to it. It holds no root key, no leaf key, no contact and no message.

## The requirements

1. **Level of the check.** In person, or remote with a trained operator watching. No unattended
   self-service for a switch, a delegation or a release. The same level at recovery as at enrolment.
   A phone number, an email address or a passkey enrolled with the trustee gets the person a session
   with the trustee, and never a switch, a delegation or a release.
2. **Documents.** One government photo document with a chip, read and authenticated electronically,
   and one more legal document. A document without a chip is accepted in person only.
3. **Forged and injected media.** Tested detection of presentation attacks, and of injected video for
   anything remote. The live face is compared with the portrait in the document shown at that session.
4. **What is kept.** The document's type, issuer, number, expiry and the check's result; the legal
   attributes read from it; the method, the staff and the time. No biometric template and no stored
   capture. Kept for the life of the lineage and the statutory period after it that the trustee's
   jurisdiction sets.
5. **Changed circumstances.** A renewed document is accepted where its attributes match. A changed
   legal name needs the legal instrument for the change, itself verified. A person without documents
   cannot enrol, and keeps the protocol with no trustee; a trustee may not invent a lesser route and
   keep its audit.
6. **Pressure.** A private step with the operator, without a companion. No switch for a minor on a
   guardian's word alone. Liveness shows presence, not free will.
7. **Two people** approve every switch, delegation and release, each written to an internal log the
   auditor reads.
8. **Keys.** The trustee's signing key (the root's algorithm, `id-MLDSA65-Ed25519-SHA512`, as the 2.0
   draft takes SEP-0014; SLH-DSA-SHA2-128s as SEP-0014 was drafted) in certified hardware where such
   hardware supports it; the committed next key offline; the delegation to the standby lodged with the
   auditor under shared control, lodged again at every rotation. Whether certified hardware offers
   this algorithm today has not been checked.
9. **Data protection.** The trustee is the controller of the data it holds. An impact assessment; no
   use of the data for anything else; erasure on the person's withdrawal, which ends the lineage, of all but its signed statements;
   notice of a breach; rules for moving data abroad.
10. **Duties to the person.** Notice on every enrolled channel when a case is opened and again when a
    switch is signed; a reminder at least once a year that the trustee exists and what it can do; a
    change of trustee or a release within a stated number of days, at a capped fee; a route for a
    dispute.
11. **Enrolment.** Enrolment is refused where the legal name does not match the name in the card the
    person uses, unless the person signs a declaration. When a new enrolment names a root that already
    has enrolled channels at this trustee, every one of them is told.
12. **Availability.** A stated uptime for the answers contacts ask it for (section 16.5 of the 2.0 draft), a named standby, every lineage and
    statement replicated to it, and the trustee's address held so that the standby can answer there from
    the day the trustee stops.
13. **Separation from hosting.** A trustee that also hosts identities is a separately audited legal
    entity with a key of its own, never answers as a trustee at a hosting address, and never makes
    enrolment a condition of hosting. A host that the person leaves keeps the trustee's record only
    under that separate enrolment.
14. **The audit.** A body accredited under a named scheme signs a statement naming the trustee's first
    record (by its hash), the version of these requirements, the scope and its dates. It is published at
    the trustee's address, and the wallet shows it before a person appoints. An audit attests procedures,
    key custody and a sample of cases. It cannot attest that a given switch was right, that nobody was
    coerced, or that every contact was shown the same answer. Contacts never judge audits: if they did,
    the protocol would need a list of approved auditors, which is a certificate authority by another
    name.

## Candidate standards, to be read before this document cites any of them

Recalled by the designers, not read at their publishers by anyone for this draft; named here only so
that the reading can be done. None of them is cited as an authority.

| Point | What it would need to name | Candidates recalled (to be read before this document cites them) |
|---|---|---|
| 1, 2 | a level of identity proofing, in person and supervised remote | NIST SP 800-63A; ETSI TS 119 461 |
| 2 | reading and authenticating a document's chip | ICAO Doc 9303 |
| 3 | testing presentation-attack detection | ISO/IEC 30107-3 |
| 3 | testing injection-attack detection | CEN/TS 18099 |
| 8 | certified hardware for the signing key | FIPS 140-3; Common Criteria protection profiles for signature devices |
| 9 | data protection | the law of the trustee's jurisdiction |
| 14 | accreditation of the auditor and the audit's scheme | ISO/IEC 17065 and a scheme built on it |

## Not designed here

Death and inheritance; a person without documents; a person under duress beyond the private step of
point 6; the fees; the statutory retention periods; what an audit of this kind costs and who accredits
it.
