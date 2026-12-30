# SEP-0014: A trustee may move an identity to a new root

| | |
|---|---|
| Status | Accepted (by the owner, 2026-12-27) |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-05 |
| Target | 2.0.0, with SEP-0008 |

## Summary

A person who wants their identity to survive the loss or theft of its root may appoint one
**trustee** beforehand. The appointment is a third form of SEP-0010's succession value, so it rides
in every leaf the root signs and every contact holds it before any loss: the hash of the trustee's
first record, the trustee's HTTPS address, and a lineage id of 16 random bytes. The trustee checks the
person's legal documents at enrolment and again at recovery, keeps for each person a *lineage* (the
identity's roots, in order) and nothing else of the protocol, and signs one thing that moves an
identity, with a hash-based post-quantum key: a *switch statement*, "this lineage moved from this root
to that one". A contact's host that verifies such a statement against the trustee it pinned, and finds
it on the lineage's newest state at the trustee, moves the contact to the new root at once, keeps the
old root as a former root, and refuses it from then on. It learns of a switch when the new root calls
it with the statement (`request_contact` gains one optional argument), or by a *flag check*: a few
HTTPS fetches from the trustee, by bucket and never by root, made when its owner asks, once on each of
three events an identity's call causes, or on a period its owner sets, and never for a message. A
person with no trustee loses nothing and gains nothing: a lost root is still a new identity. What the
design cannot remove, it states: one trustee that switches at once is a single point of takeover. The
requirements a trustee must meet are a separate document, drafted with this SEP
([the trustee requirements](../docs/trustee-requirements.md)); they bind trustees, not the wire.

## Motivation

**Today a lost or stolen root ends the identity, by design.** "A lost **root** is the end of the
identity: re-share a new card from a new identity. … There is deliberately no recovery and no
rotation; the person's own backups of the wallet are the only copy, and the wallet says so once, when
the root is made." (`docs/specification/draft-1/identity.md:30`.) §11 gives the reason: "the root is
never rotated, because a compromised root's holder could rotate it too, and rotation would not tell the
person from the thief" (`security.md:14`), and the introduction lists among the non-goals "No recovery
and no rotation of a lost or compromised root" (`index.md:20`). Nothing on the wire links one root to
another: a pin, a removal record, an export row and the hosts' tables each hold one root, and
`update_contact` refuses "a card that names another root" (`mcp-server.md:68`; the reference node,
hdtp-gateway `3324f09`, `internal/contacts/manager.go:466-467`). Every contact of a person who loses
their root must be found again over human channels, and each one has to be persuaded that the
stranger who knocks is the person they knew.

**The reason holds, and this SEP keeps it.** No ceremony signed by a root can tell the person from a
thief who holds the same root. SEP-0010's successor answers one case: an attacker who computed the
root's key from its public key, where a commitment made earlier still separates the two. It does not
answer the commoner cases: a root lost with every copy of the wallet, or a wallet file taken together
with its recovery key. Both need something outside the root to tell the person from the holder. This
SEP adds that something, for those who opt in: a party appointed before the loss, which knows the
person by their legal documents and not by any key.

**What it buys, said plainly.** The person and the thief are told apart exactly as well as the
trustee's document check holds. That replaces something no one could do with something an institution
must do well. It is opt-in, and the choice is the person's: an identity whose leaves name no trustee
behaves as today.

**The choices this SEP takes as given.** The owner of the protocol set them for this design: a
trustee is optional; one trustee, named in the card, is the aim; a trustee that stops hands its duty
to another, as a chain; the switch takes effect at once, with no waiting period in which the old root
can cancel it; a trustee may be a host, another identity's operator, or anyone audited against
stated requirements, post-quantum security among them; a switch rests on legal documents the trustee
verifies against the person, while a phone number, an email address or a passkey may be enrolled only
as a way to reach or sign in to the trustee; a trustee may be appointed at any time; everything the
contact held moves with the switch; and the flag check runs on the owner's request, on three events,
or periodically, and never for each message. Where a choice leaves a risk, Security says so.

## Specification changes

Sections touched: §2 (`identity.md`) and a new section after SEP-0010's section 2.3, "A trustee";
§3 (`contact-cards.md`, through SEP-0009); §5.3 (`adding-contacts.md`); §6.2
(`mcp-server.md`); §9, §9.1 and §9.2 (`hosting.md`); §11 (`security.md`); §12
(`errors-limits-conformance.md`); §14.1 to §14.5 (`certificates.md`); the introduction (`index.md`);
Appendix B. Line numbers are of hdtp-spec `566c093`. SEP-0008 and SEP-0010 are dependencies; where
this SEP amends their proposed text, it says so.

### The actors

- **The person, their wallet and their host**, as today.
- **The trustee**: a new actor with one long-lived signing key of SLH-DSA-SHA2-128s (FIPS 205, the
  verifier SEP-0010 already requires), the next key committed in advance and kept offline, an HTTPS
  address, and one lineage for each person enrolled. It holds no root key, no leaf key, no contact and
  no message. The role is separate from hosting: a host that is also a trustee holds a trustee key,
  record and address of their own, under a consent of their own (below).
- **A standby trustee**, named by the trustee in advance, for the chain.
- **An auditor**, outside the wire. Contacts never judge audits; the wallet shows the person the
  trustee's audit statement before they appoint (the requirements, point 14).

### The appointment: a third form of the succession value (§14.1)

SEP-0010's `Succession` gains one alternative:

```
Succession ::= CHOICE {
  none       NULL,
  successor  [0] IMPLICIT OCTET STRING (SIZE (32)),     -- SEP-0010
  trustee    [1] IMPLICIT SEQUENCE {
    record   OCTET STRING (SIZE (32)),   -- SHA-256 of the trustee's first record
    address  IA5String,                  -- the trustee's https URL, in the normal form of §14.1
    lineage  OCTET STRING (SIZE (16))    -- random, drawn by the trustee at enrolment
  }
}
```

SEP-0010's text says that until a later proposal extends the `CHOICE`, any other alternative is
outside the profile, and its intrusion scenario 4 uses `[1]` as the alternative to refuse. With this
SEP, `[1]` is the trustee, and that scenario moves to `[2]`. A 2.0 verifier that implements SEP-0010
and not this SEP refuses every leaf that names a trustee, so the two ship together or the trustee
form waits for the next generation.

The address is held to the normal form of §14.1 and the address guard of §3, as an endpoint is, and
is at most 256 bytes (a bound proposed here, estimated). With a 40-character address, the value is
96 bytes of DER and the whole extension 122 bytes, against 28 for `none` and 60 for a successor, under
a placeholder object identifier whose encoding takes 22 bytes (measured; the encoding is this SEP's
proposal). A leaf grows by 122 bytes; an X-Wing leaf of SEP-0007 is 1,819 bytes with a trustee named
(measured).

Pinning the hash of the trustee's **first record**, and not a key, is what keeps the trustee's own
key changes safe: the record names the trustee's first key and the hash of its next key, so a thief of
the current key cannot write another history, and the value in a leaf never changes when the trustee
rotates. This SEP recommends that the first record not be signed (open question 8): the pin
authenticates it, and a signature would add 7,856 bytes to a record of 76 (measured) and prove nothing
the hash does not.

The root signs the leaf, so the root signs the appointment, and that the root "signs nothing but
certificates" (`index.md:7`) stays true. A host cannot swap the value: a card's certificate must equal
the chain's leaf (`mcp-server.md:68`). "The trustee goes in the card" is met with no new card line,
because the leaf is in the card; under SEP-0009 the pointer card carries the same value as
`X-HDTP-SUCCESSION`, and was 436 bytes with a trustee against 315 with `none`, a QR code of version 14
at level L (measured; the property names are hypothetical).

**Only the wallet writes it**, from its own record, and shows it in its own window. A signing request
or a CSR that carries a succession value is refused, as today's exact profile already refuses an
unlisted field (`hosting.md` §9.1: "a field the table above does not list"). Otherwise a custodial host
could have the person's own root sign an appointment the host chose.

### Enrolment

1. The person goes to the trustee, which verifies their legal documents against them (the
   requirements, points 1 to 4) and creates a lineage with a random 16-byte id.
2. The person's host sends the wallet a signing request with the new purpose `appoint`: a renewal for
   the same endpoint whose leaf names the trustee. The wallet writes the trustee value from its own
   record and shows the leaf to the trustee before any host has it. Only the holder of the root can
   put the trustee's random id under the root's signature, so this proves the person holds the root,
   and the root still signs nothing but a certificate.
3. The trustee accepts in writing: an acceptance signed with its key, naming the lineage and the root's
   fingerprint, and records the root's fingerprint and certificate as the lineage's first entry. The
   wallet returns the leaf to the host only once it holds that acceptance. So contacts do not pin an
   appointment the trustee did not make, as long as the wallet is honest; no contact can check this.

**What the trustee holds.** The lineage: the id, the ordered roots (fingerprint and root certificate),
every switch it signed, and its own key history. For the newest root, a pointer to where the identity
answers (its endpoint), which the person deposits and replaces; no leaf. Outside the protocol and never
on the wire: the record of the document check, and the phone number, email address or passkey the
person enrolled to reach the trustee or sign in to it.

### Recovery

1. The person proves themselves to the trustee again with legal documents, at the level of
   enrolment. A phone number, an email address or a passkey gets them a session and never a switch.
2. Their wallet makes a new root R1. Its first leaf names the same trustee and lineage, and goes to
   the trustee as at enrolment.
3. The trustee signs a **switch statement**: a type tag, the old root's fingerprint, the new root's, the
   lineage id, a serial (one more than the lineage's last), the hash of the lineage's previous
   statement (zeros for the first), and the time. Measured in this layout, fixed-width and big-endian:
   a 137-byte body and 7,993 bytes signed. It appends R1 to the lineage and tells the person on every
   enrolled channel, when the case is opened and again when the statement is signed. That notice
   delays nothing; it is how a person learns of a switch they did not ask for.
4. From then on the trustee's flag check shows R0 as switched, and serves the statement and the
   pointer to R1.

**The person's own host.** Where the host account survived, the host holds the account under R0 (a host
never held the root). It accepts a leaf under R1 for that account only with a switch statement from the
trustee R0's leaves named, verified as a contact's host verifies one (below). It then serves R1's chain
and calls each contact, as after a move. This changes the account's root, which hosts today treat as
fixed: the reference node's query that records it reads "The first leaf installed names the account's
root; the root never changes after (HDTP sec. 2)" (hdtp-gateway `3324f09`,
`queries/sqlite/identity_state.sql:6`). That path is not traced or run here (Evidence).

### The trustee's keys, and the chain

- **Keys.** SLH-DSA-SHA2-128s, pure, with an empty context, one algorithm for every trustee. The first
  record commits to the hash of the next key, kept offline, and each **rotation**, signed by the newly
  revealed key, commits to the one after. A rotation to the committed key outranks anything the
  current key signs, and the next key stays hidden from any attacker, quantum or not, until it is used.
- **The chain.** A trustee that stops hands its lineages to its standby by a **delegation** signed with
  its current key, naming that key, and naming the standby by the hash of the standby's first record.
  For a stop nobody planned, each trustee lodges a signed delegation to its standby with its auditor in
  advance, under shared control, released when the auditor declares the trustee stopped. Each rotation
  voids the lodged delegation, and the trustee lodges a new one in the same act; a delegation from a
  voided key is refused. A key that has handed everything over signs nothing more: a later statement
  from it is treated as two faces (below). A contact adopts the standby only if the delegation verifies
  from the record it pinned. Nothing is chosen after the loss.
- **What a trustee signs**: switch statements, bucket answers, rotations, delegations (to its standby,
  or for one lineage to a new trustee), releases (one lineage to `none`) and its acceptance of an
  enrolment, each under a type tag of its own, and nothing else (its first record too, if open question
  8 is answered the other way). A host refuses a signed trustee object whose tag is not the one the step
  expects.
- **Bounds.** At most 4 delegations between the pinned record and the signing key (an estimate). In
  the measured case of a switch signed by a standby, the history and statement a contact fetches came to
  24,094 bytes, and their verification to 0.474 ms in Rust (measured).

### How the switch reaches a contact's host

**Pushed.** The call that carries a switch arrives under R1, which no contact has pinned, so it arrives
at the guest tier. `update_contact` cannot carry it; `request_contact`, which a guest may call, gains
one optional argument, `switch`: the base64url switch statement, at most 16 KiB. The receiver checks
the argument against its bound, keeps the statement, and answers the call as it answers any guest's
`request_contact`: `{"status": "pending"}`, at the guest tier. Steps 1 to 6 below run after that answer,
as for the events of (b) below; nothing a call carries moves a pin before the call is answered. No new
tool.

**Pulled: the flag check.** Three HTTPS `GET`s at the trustee's address from the pin, each capped by the
bytes read, all under one timeout, from the host's own machine and under the address guard of §3, with
no credential; proposed paths:

| Path | Answer | Cap (proposed; estimated) |
|---|---|---|
| `<address>/history` | the trustee's rotations and delegations in order, and its current bucket width `b` and published minimum `k`, signed | 256 KiB |
| `<address>/bucket/<b>/<hex>` | for the bucket of the first `b` bits of SHA-256 of a root: for each switched root in it, SHA-256 of the root, the serial and the hash of the statement; the time and a validity period; signed | 32 KiB |
| `<address>/statement/<hex>` | the statement with that hash, and the pointer to the new root's endpoint | 16 KiB |

The question names a bucket, never a root. A trustee sizes `b` so that every bucket holds at least
`k` roots, current and former, and publishes both. For 1,000,000 enrolled roots and `k` = 256 that is 11
bits, 2,048 buckets of 422 to 571 roots; for 10,000 roots, 5 bits; for 1,000 roots, 1 bit (measured by
simulation). With 1% of roots switched, the largest bucket answer simulated for 1,000,000 roots was
8,864 bytes, of which the signature is at least 89% (measured by simulation; computed). The pointer is a
hint: what proves R1 is the chain fetched there and the statement. A bucket answer may be cached for its
validity period for a periodic check; the check of the newest state (below) fetches afresh, and holds
the answer to the freshness rules of step 4.

**When a host asks.** Never for a message, and never on the path of a call: a check runs after the call
that caused it has been answered.
- (a) When its owner asks about one contact.
- (b) Once, on each of three events that an identity's own call causes: a pinned contact shows up at a
  new address; a leaf names another succession value than the pinned one; a stranger's leaf names the
  same trustee and lineage as a pinned contact, which is how R1 looks when the person lost the host
  account too. Anyone can cause the third event, because a leaf's lineage id is public, so the checks
  events cause are bounded per pinned contact: at most one a day, each after a random delay (a bound
  proposed here, estimated; open question 7).
- (c) Periodically, on a setting its owner chooses: off, or a period of a day or longer, with a random
  offset. One bucket answer covers every contact in that bucket, so the cost is a request per trustee
  and bucket, not per contact.

A trustee and its users may later add notification of their own (an email or a push to the person's
contacts). Whatever the channel, it only tells a contact's host to run the flag check: the signed
statement alone moves a pin, so no such channel has to be trusted.

An unanswered or failed check changes nothing and never un-pins, as `certificates.md:69` says of a
refresh. An unsigned, expired or unverifiable answer is shown as "not confirmed", never as "clear".

### What a contact's host checks, and what it does (§14.3)

One procedure for the push and the pull.

1. **Before any signature.** The statement's old root is a root this host has pinned, and the pinned
   succession value names a trustee; or, while the host follows a lineage through more than one switch,
   the new root of the statement it verified just before in this same procedure, which carries that
   pinned trustee value forward. A contact that missed R0→R1 and R1→R2 thus verifies R0→R1 against its
   pin, then R1→R2 against R1 as step 3 already allows, and applies nothing until step 4 reaches the
   newest root. Then the bounds: the byte caps, at most 4 delegations, and, for a
   pushed statement, the guest budget of §12. An SLH-DSA signature is 7,856 bytes and the caller is not
   yet known.
2. **The trustee's key.** Walk from the pinned first record to the signing key through the trustee's
   rotations and delegations. The history comes from the trustee's address, or from the standby's for a
   trustee that has handed over, and never from the caller alone, who could leave a rotation out. A first
   record that does not hash to the pinned value is refused. The algorithm is the record's, never one the
   statement names.
3. **The statement.** Its signature under that key, or under an earlier key of the history walked in
   step 2 when step 4's fresh answer, signed by the current key, lists this statement's hash on the
   lineage's current path, so a rotation does not strand a switch the trustee still stands by while a
   switch it no longer lists counts for nothing; its old root equal to the pinned root, or to the new
   root of the previous statement in this lineage; the pinned lineage id; a serial above the highest the
   host holds for this contact.
4. **The newest state, not the statement handed over.** The host fetches afresh the bucket answer for
   the statement's old root, then for each new root in turn, following the statements root by root until
   one the answer shows as not switched. A statement the answers do not show on that path is refused and
   kept. An answer counts here only if it is signed, within its validity period, at most one hour old by
   its own time (a bound proposed here, estimated), and not older than the newest statement the host
   holds for this lineage nor than the last answer it accepted from this trustee; the host keeps, for
   each trustee, the time of the latest answer it accepted. An answer that fails this is treated as no
   answer. If the trustee cannot be reached, nothing is applied: the statement is kept, the owner is shown
   "not confirmed" once, and the next check finishes it. Two statements with one serial and different
   contents, or a statement whose hash differs from the one the answer lists for the same root and
   serial, are a trustee showing two faces: the host follows neither, keeps both, and puts the contact to
   its owner.
5. **The new root's chain**, taken from the call or fetched by SEP-0008 at the pointer, valid by §14.2
   with R1 where the pinned fingerprint stood, and naming the same trustee and lineage. That last point
   keeps a corrective switch possible.
6. **Then, at once**, in one transaction of the host's own store:
   - R1 is pinned, with the endpoint and leaf of step 5, and R0 joins the contact's **former roots**.
     A chain under a former root does not resolve to the contact for as long as the contact is kept.
   - The contact's working state moves to R1: its threads and messages, its permissions and the name its
     owner gave, its open requests and questions, and its former addresses (the address-claim rule of
     §5.3 names this contact under R1).
   - The host's audit is history and is not rewritten: a record written about R0 stays about R0, and the
     contact's former roots are what make it readable as one contact's history. The switch adds one audit
     record, under R1, naming R0 and the statement.
   - A removal record of R0 (the 30 days of §5.3) stays under R0. A new address of R0 still waiting for
     the owner is discarded: its chain is under a root that is now former.
   - **If R1 already resolves to a contact**: a request from R1 still waiting for the owner is withdrawn,
     and its note shown in the owner event; the switched contact carries on under R1. An active,
     `pending_out` or blocked R1 is not merged: the statement is kept, and the owner chooses between the
     two contacts. A host never holds two contacts for one root.
   - The serial and the statement's hash are stored with the pin and travel wherever a pin travels; an
     import never lowers them.
   - One owner event: "moved by their trustee <address> on <date>", never "verified".

**What moves, and what the contact's own settings still decide.** The switch takes effect at once; no
wait lets the old root cancel it. It does not take a contact's own choices away:
- A new address that comes with the switch still obeys the contact's `accept_new_hosts` and the rule for
  an address that belongs to someone (`adding-contacts.md:83`, `:87`). Otherwise one deceived trustee
  would re-home exactly the contacts that chose `ask`.
- A statement for a root removed by `remove_contact` within the last 30 days goes to the owner under
  `ask`, as a return after removal does (`adding-contacts.md:92`); approving it spends the removal record
  and pins R1 as a new active contact. A removed contact has no row left to move (the reference node
  deletes it at removal, hdtp-gateway `3324f09`, `internal/contacts/manager.go:494`), so R1 starts with
  none of its former permissions, as a root approved back after a removal does today (`:528-536`).
- A blocked contact moves like any other and stays blocked under R1.
- A contact whose succession value is contested never follows automatically; its owner decides.
- Afterwards the owner can block or remove, as for any contact. The way back from a wrong switch is a
  corrective switch by the same trustee. There is no undo: after any switch the trustee's answer shows the
  old root as switched away, so an undo could never pass step 4. For the same reason a corrective switch
  cannot name a former root as its new root (step 4 would walk in a circle, and a chain under a former root
  resolves to no contact): a person who still holds R0 after a wrong switch moves to a fresh root.

### What a contact keeps, and when the pinned value changes (§14.3)

SEP-0010 has a verifier keep one succession value with each pin and never replace it. This SEP admits
two exceptions, and only two:
- **A pinned `none` becomes a trustee**, once, on a leaf's word, with an owner event: a trustee may be
  appointed at any time. SEP-0010's open question 5 recommends keeping `none` pinned for its successor
  form; this SEP takes the other path for the trustee form only, and Security states what it costs.
- **A trustee value changes** only with the pinned trustee's signature. When a leaf names another value,
  the host fetches from the pinned trustee's address the delegation or release for that lineage, after
  the call that carried the leaf has been answered (the second event of (b) above; until then the pinned
  value stands and the leaf is taken as a leaf); if it verifies from the pinned record and its target
  equals the new value, the pinned value is replaced and the delegation is kept as the reason. Otherwise
  the leaf is accepted as a leaf, as §14.3 requires, and the contact is shown as contested. It is never
  refused: a refusal would lock out the honest person wherever a forger arrived first.

Every 2.0 leaf carries the value, `none` written out, so leaving it off is no way to shed a trustee. A
root held on a card may name a trustee: SEP-0010's rule that a hardware-held root names `none` concerns
the successor form.

### Changing or dropping a trustee

The person proves themselves at the current trustee with legal documents, at the level of a switch: a
delegation hands over the power to switch and a release removes the protection, so a phone number, an
email address or a passkey gets neither. The trustee then signs a delegation of that one lineage to the
new trustee, or a release to `none`. The new trustee runs its own enrolment check before it accepts;
the documents themselves never move between trustees. The root alone can do none of this, or a thief
would shed the trustee first. A trustee that vanishes with no lodged delegation leaves the identities
named to it named for good: contacts cannot check an auditor's word that it ceased without a list of
auditors' keys, which this SEP declines to have. A leaf naming another trustee is then shown as
contested, for each contact's owner to decide.

### Appointing a trustee on an identity that already exists

Nothing ties the documents shown at enrolment to the person the contacts know: the name in a card is
the sender's own claim (`security.md:12`). Someone who has stolen a root that has no trustee can enrol
it with their own genuine documents and later "recover" it lawfully. Two safeguards, and nothing more,
because a trustee may be appointed at any time:
- A pin that moves from `none` to a trustee raises an owner event at each contact. The event reaches the
  contacts' owners, not the person: nothing in this SEP carries it to the person's own host (the receipt
  that would is not taken, Alternatives), so the person learns of it only if a contact tells them.
- The trustee requirements refuse enrolment where the legal name does not match the card's name unless
  the person signs a declaration, and make a trustee tell every channel already enrolled for a root at
  that trustee when a new enrolment names it. That fires only when the root is already enrolled at the
  same trustee; a root that had no trustee has no enrolled channel there, and nothing is sent.

### A host as the trustee

A former host keeps a trustee record only through a separate enrolment: a separate key, record and
address, and the person's consent. §9's duty to "delete every record of the identity" (`hosting.md:34`)
gains that one exception, and a trustee never answers at a hosting address it vacated. Where the trustee
is the host the identity is on now, one operator holds the leaf key and the power to move the identity.
The requirements ask for a separately audited legal entity with a key of its own; enrolment is never a
condition of hosting; and the wallet says in one line what the person is handing over. The wire cannot
enforce the separation; Security says so.

### Where the values travel

The pin's new state travels wherever a pin travels, or a contact loses it at the first move:
- **The card and the export share one text form** of the trustee value, which this SEP defines and
  SEP-0009's `X-HDTP-SUCCESSION` gains as its third form: `trustee;` followed by the base64url of the
  32-byte record hash, `;`, the address in the normal form of §14.1, `;`, and the base64url of the
  16-byte lineage id. A reader splits it at the first and the last `;`, so an address that holds a `;`
  still reads.
- **The export** (§9.2). SEP-0010's `successor` column is proposed renamed `succession`, holding `none`,
  a fingerprint, or the trustee form in that text form, and three columns join it:
  `former_roots` (fingerprints, separated by spaces), `switch_serial` and `switch_hash`. The header is
  exact (`hosting.md:98`) and `hdtp_export` already moves to `2` with SEP-0010. At import, an imported
  value does not replace a value the host holds, and an imported serial never lowers one it holds.
- **The book.** The wallet's contact book is an export holding contacts only, and carries the same
  columns.
- **A removed contact.** The 30 days a receiver keeps a removed root keep its succession value and
  former roots with it.
- **The wallet's record** holds, for each root, the trustee value it writes and the trustee's acceptance.
  The record's generation already moves with SEP-0010.

### What it costs, and the speed rule

**Before any switch**, a leaf grows by 122 bytes and no call does new work. Held to the speed rule
SEP-0007 states for this generation:

| Rule | With a trustee named | At a switch |
|---|---|---|
| 1. Round trips added to a message between contacts that know each other | none | none to any message; the checks run after the call that caused them |
| 2. At most 4 KB more for a message and its answer | +122 bytes in a leaf, carried where a leaf is carried; in an envelope that carries its chain, about 217 characters more (computed, base64url twice) | a pushed `request_contact` carries one statement, 7,993 bytes before encoding (measured), once per contact per switch |
| 3. Processor time per call | none | none per call; once per switch, one statement's verification took 0.158 ms in Rust and one SLH-DSA verification 0.263 ms in Go (measured); the standby's case, three verifications, 0.474 ms in Rust (measured) |
| 4. At most one fetch for a new contact | unchanged | a switch is not a new contact; its checks are a few fetches under one timeout, after the call, at most once a day per contact for the events |
| 5. Seconds in the browser at the ceremony | enrolment adds the trustee's acceptance, a step outside the browser's time | the wallet makes R1 as it makes any root |

Signing a switch took 151 ms at the trustee (Rust, measured), once per switch.

**Dependencies.** The SLH-DSA verifier of SEP-0010, nothing more on the wire. In Go it is a new
dependency: Go 1.26 has no SLH-DSA, public or internal (measured by search); the measured candidate is
`github.com/cloudflare/circl` v1.6.5, `sign/slhdsa`. A post-quantum R1 (open question 6) would meet the
certificate bound: an SLH-DSA-SHA2-128s root certificate is 8,121 bytes (computed, with a placeholder
signature of the standard's length) against "A certificate is at most 4 KiB"
(`errors-limits-conformance.md:38`; hdtp-identity `2d9f09a`, `crates/hdtp-identity/src/x509.rs:17`,
enforced at `:419`; `go/x509.go:29`, at `:603`), which SEP-0010 proposes to raise. The trustee's own key
sits in no certificate.

### The sentences this changes

| file:line | As it reads | As it will read | The MUST it holds |
|---|---|---|---|
| `identity.md:15` | "\| root \| the person, in a wallet \| Ed25519; P-256 permitted \| the identity, by fingerprint \| as long as the identity: until the end date the person sets, or for good; never rotated \|" | SEP-0010's text, with: "… replaced only by the successor its leaves named, or by a switch signed by the trustee its leaves named (section 'A trustee'), and never extended by either \|" | the new section |
| `identity.md:24` | "… the *authorization* anchor is the root pinned at add-contact time, which no leaf moves." | "… which no leaf moves; only an activation (SEP-0010) or a switch signed by the trustee the identity named moves it (§14.3)." | §14.3: a switch |
| `identity.md:30` | "There is deliberately no recovery and no rotation; the person's own backups of the wallet are the only copy, and the wallet says so once, when the root is made." | SEP-0010's text, followed by: "An identity whose leaves name a trustee may be moved by that trustee to a new root, at every contact that holds the appointment, once the trustee has verified the person's legal documents (section 'A trustee'). For an identity with no trustee, a lost root is the end of the identity." | the new section |
| `identity.md` (new section 'A trustee') | — | the text of "The actors" to "A host as the trustee" above | MUSTs 1, 2, 22, 23 below |
| `certificates.md:20` | "… — a root is never rotated, with an end date or without one" | SEP-0010's text, with: "… or by a switch signed by the trustee its leaves named; the new root's `notAfter` is the person's choice" | the new section |
| `certificates.md:30-32` | "The profile is exact. A certificate is not an HDTP certificate if it carries any of these: … - an extension not listed here, critical or not, or a duplicated extension;" | unchanged; the profile table carries SEP-0010's succession row, whose value gains the `trustee` alternative | §14.1: the exact profile |
| `certificates.md:47` | "When the verifier already holds a fingerprint for the identity in question — from a pin, or from the issuer key identifier of a card's certificate — the two **MUST** be equal." | the same (or SEP-0009's and SEP-0010's text), followed by: "The exceptions are an activation and a verified switch (§14.3)." | §14.2 rule 2, narrowed by one more case |
| `certificates.md:53` | "A verifier never trusts a host, a card, or a provider. It trusts the fingerprint it pinned and the rules above." | "… It trusts the fingerprint it pinned and the rules above, and, for an identity that named a trustee, that trustee's signature on one statement only: that the identity moved, checked against the newest state the trustee shows (§14.3)." | — |
| `certificates.md:61` | "For each pinned identity a verifier keeps the endpoint and the latest leaf it accepted." | SEP-0010's text, followed by: "For a succession value that names a trustee, it also keeps the contact's former roots, the highest switch serial it applied and the hash of that statement." | MUSTs 3, 4, 17 |
| `certificates.md:63` (after, beside SEP-0010's paragraph) | — | a paragraph "A switch", with steps 1 to 6 above, and "What a contact keeps, and when the pinned value changes" | MUSTs 3 to 16 |
| `certificates.md:69` | "A host refreshes only the contact its owner names, when the owner asks. A host **MUST NOT** treat an unanswered or failed refresh as a reason to refuse a contact or to un-pin one: …" | the same, followed by: "A host checks a trustee's flag only as §14.3 allows, and treats an unanswered or failed check the same way." | MUSTs 18 to 20 |
| `certificates.md:73` | "… an older chain, a chain to another root, or a chain naming another address is discarded and the call fails as it would have." | SEP-0010's text, with: "… a chain to another root that is not an activation of the caller's pin, nor the new root of a switch the caller has applied (§14.3), …" | §14.4 |
| `certificates.md:81` | the row "**The root**", whose last cell reads "a new identity, re-shared over human channels; the wallet's contact book is the list to call" | the last cell, after SEP-0010's text: "For an identity that named a trustee: the trustee switches the identity to a new root once it has verified the person's legal documents, at every contact the switch reaches." | — |
| `certificates.md:94` (after) | — | the rows of Security below | — |
| `adding-contacts.md:77` | "In both flows the thing pinned is the **root fingerprint** the card's leaf names as its issuer, together with the **endpoint** the leaf names, and the leaf itself as the latest one seen." | the same, followed by: "With it the receiver keeps the leaf's succession value (§14.3), and, after a switch, the contact's former roots." | MUST 3 |
| `adding-contacts.md:83` | "A stranger whose leaf names an endpoint the receiver has pinned for another root, or had pinned for another root within the last 30 days, is never auto-accepted …" | the same, followed by: "A contact's former roots are not another root: the endpoints the contact used under them are its own." | MUST 11 |
| `adding-contacts.md:87` | "When a person moves to another host, the new host … reaches each contact from the new address by calling `update_contact` with the new card …" | the same, followed by: "A person whose trustee switched them to a new root reaches each contact by `request_contact` with the switch statement (§6.2); a new address that comes with a switch is handled by `accept_new_hosts` below." | MUST 14 |
| `adding-contacts.md:92` | "A receiver therefore **MUST** keep, for 30 days after a `remove_contact`, the removed root and the leaf that removed it; …" | SEP-0010's text, with: "… the removed root, the leaf that removed it, the succession value it held and its former roots; a switch statement for that root inside the window is put to the owner under `ask`, whatever the setting says." | MUST 15 |
| `mcp-server.md:15-20` | the tier chart: "root pinned?" with "no → GUEST tier", "blocked or pending_in … → GUEST", "other endpoint … → NEW ADDRESS" | unchanged: a call from a root no contact has pinned stays at the guest tier, a `switch` argument included; the statement is kept for the switch check, which runs after the call is answered (§14.3) | MUST 21 |
| `mcp-server.md:49` | "\| `request_contact` \| `card` (string), `note` (string, optional, at most 1024 bytes) \| `{"status": "pending"}` \|" | "… `note` (string, optional, at most 1024 bytes), `switch` (string, optional: a trustee's switch statement, base64url, at most `switch_bytes`; §14.3) \| `{"status": "pending"}` \|" | MUST 21 |
| `hosting.md:34` | "Destroy the leaf's private key and delete every record of the identity — data, keys, the fingerprints of former leaves — at once, keep nothing beyond what law compels, …" | the same, followed by: "A host that the person also enrolled with as their trustee keeps the trustee's record only under that separate enrolment, with its own key and address, and **MUST NOT** answer as a trustee at a hosting address it vacated." | MUST 23 |
| `hosting.md:36` | "It verifies the CSR's own signature, so the key it certifies is one the host proved it holds, and refuses a CSR whose key is a root." | SEP-0010's text, followed by: "It writes the trustee value from its own record and from nothing a request carries, and returns a leaf that first names a trustee only with that trustee's signed acceptance." | MUSTs 1, 2 |
| `hosting.md:40-44` | "The ledger and the contact book live in the wallet's **record** …"; "Losing every copy — the credential, and the file or its recovery key — ends the identity; the wallet says so once, when the root is made." | the record also keeps the trustee value of each root and the trustee's acceptance; the last sentence: "… ends the identity, unless its leaves named a trustee (section 'A trustee'); the wallet says so once, when the root is made, and again when a trustee is appointed." | the new section |
| `hosting.md:53` | "\| `purpose` \| `renew` or `move` \|" | "\| `purpose` \| `renew`, `move` or `appoint` (a renewal whose leaf names a trustee for the first time or another trustee) \|" | §9.1: the exact fields |
| `hosting.md:98` | "root,endpoint,name,display_name,status,was_active,permissions,their_permissions,leaf,root_cert,added" | SEP-0010's header with `successor` renamed `succession`, and `former_roots,switch_serial,switch_hash` after it; rows in the column table | §9.2: the exact header |
| `hosting.md:172` | "An imported leaf **MUST NOT** replace a pin the host validated itself, …" | SEP-0010's text, followed by: "An imported `switch_serial` **MUST NOT** lower the serial the host holds for that contact." | MUST 17 |
| `security.md:8` | "\| Consent \| … a contact's new address is accepted on the strength of their own root's signature, or on the owner's say-so (§5.3) \| …" | the second cell gains: "…; a contact's new root, for an identity that named a trustee, on the strength of that trustee's signed switch (§14.3)"; the third: "A deceived, corrupted or compelled trustee moves the identity at every contact its switch reaches, at once" | — |
| `security.md:13` | "\| Revocation \| … \| A contact that has not seen a newer leaf accepts the older one until its `notAfter` (§14.3) \|" | the third cell gains: "A contact that has not heard of a switch goes on accepting the old root until its owner, an event or its period runs the check" | — |
| `security.md:14` | "\| Renewal \| A new leaf from the wallet, learned on the next exchange; the root is never rotated, … \| A lost or compromised root is a new identity (§2) \|" | SEP-0010's text, with the third cell: "A lost or compromised root is a new identity, except at contacts that held a successor value (SEP-0010) or a trustee's appointment before the loss" | — |
| `security.md:18` | "\| Custodial hosting \| … HDTP keeps no log, and the certificate is the record \| …" | the second cell gains: "A host that is also the identity's trustee can move the identity by itself; the trustee requirements separate the two roles, and the wire cannot" | — |
| `security.md` (new rows) | — | "Trustee": a deceived trustee; a silent or two-faced trustee; a standby that acts early; the first pin of an appointment (Security below) | — |
| `index.md:5` | "HDTP has no DIDs, no SAS, no prekeys, no directory, no log, no sequence numbers and no relay." | "… no directory (a trustee answers only for the roots that named it, and only with their lineage), no log, no sequence numbers but a switch's serial, and no relay." | — |
| `index.md:20` | "- No recovery and no rotation of a lost or compromised root: the person's backups are the only copy." | "- No recovery of a lost root and no rotation of a compromised one, except to the successor its leaves named in advance (SEP-0010) or by the trustee they named in advance (§14.3); otherwise the person's backups are the only copy." | — |
| `errors-limits-conformance.md:25-36` | the `limits` table, `text_bytes` to `guest_source_calls_per_hour` | gains `switch_bytes`, a `request_contact` `switch`, decoded: 16384 (proposed; estimated). The trustee address's 256 bytes is a profile bound of §14.1, not an operator's limit; the three answer caps and the timeout are proposed as bounds on a host's own fetches, not advertised (open question 2) | MUST 21 |
| SEP-0009's `X-HDTP-SUCCESSION` row (proposed text) | "`none`, or `successor;` followed by the fingerprint (§2) … A third form, if a later proposal adds one, is that proposal's to define" | gains: "or `trustee;` followed by the base64url of the 32-byte record hash, `;`, the address in the normal form of §14.1, `;`, and the base64url of the 16-byte lineage id (SEP-0014)" | — |
| `errors-limits-conformance.md:67` | "- keeps one pin per root — endpoint and latest leaf — treats an older leaf as no proof (§14.3), and learns a newer leaf at the pinned endpoint from any exchange;" | SEP-0010's text, followed by: "…, takes a verified switch (§14.3), and checks a trustee's flag only on its owner's request, the three events or its owner's period;" | §12: conformance |
| `messaging.md:28` | "A `thread_id` belongs to the contact that first used it: …" | unchanged; it keeps its meaning only because a switch moves the contact's threads with it (step 6) | — |
| Appendix B | no trustee | the vectors under Evidence | — |

The repository's recorded design north star, which only the maintainer changes, says "no recovery, no
root rotation; a lost or compromised root is a new identity" and "lost root = new identity" among the
honest trade-offs. With this SEP both are true only of an identity with no trustee; "no directory" is
narrowed; "no sequence number" gains one exception, the serial of a switch; "no log" stands; and "the
smallest key hierarchy there is" gains a trustee's key and its next key, for those who opt in.

### The MUSTs this adds, changes or removes

Each quotes the sentence it changes or the sentence after which it is written (hdtp-spec `566c093`).

1. A wallet **MUST** write a trustee value only from its own record, and **MUST** refuse a signing
   request or CSR that carries a succession value. At `hosting.md:36`: "It verifies the CSR's own
   signature, so the key it certifies is one the host proved it holds, and refuses a CSR whose key is a
   root."
2. A wallet **MUST NOT** return to a host a leaf that names a trustee for the first time, or another
   trustee, before it holds that trustee's signed acceptance for the lineage and the root. At
   `hosting.md:53`: "\| `purpose` \| `renew` or `move` \|".
3. A verifier **MUST** replace a pinned `none` by the first trustee value a later leaf under the same
   root names, once, and **MUST** show its owner the change. At `certificates.md:61`: "For each pinned
   identity a verifier keeps the endpoint and the latest leaf it accepted." (SEP-0010's MUST 5, that the
   value is never replaced, gains this exception.)
4. A verifier **MUST NOT** replace a pinned trustee value except with a delegation or release for that
   lineage that verifies from the pinned record and whose target equals the new value; otherwise it
   **MUST** accept the leaf as a leaf and show the contact as contested. At `certificates.md:61`, as
   above.
5. A host **MUST NOT** verify a switch statement's signature unless its old root is pinned and the
   pinned value names a trustee, or is the new root of a statement it has just verified in the same run
   from such a pin, and the bounds hold. At `certificates.md:47`:
   "When the verifier already holds a fingerprint for the identity in question — … — the two **MUST** be
   equal."
6. A host **MUST** take the trustee's key only by walking from the pinned first record through the
   rotations and delegations fetched from the trustee's or the standby's address, **MUST** refuse a first
   record that does not hash to the pinned value, and **MUST** use the record's algorithm. At
   `certificates.md:53`: "A verifier never trusts a host, a card, or a provider."
7. A host **MUST** refuse a statement whose signature, old root, lineage id or serial fails step 3. At
   `certificates.md:47`, as above.
8. A host **MUST NOT** apply a switch until the trustee's fresh answers show it on the lineage's current
   path; it **MUST** refuse and keep a statement off that path, and **MUST** keep, unapplied, a statement
   it could not confirm. It **MUST** treat as no answer one that is older than step 4's bound, older than
   the newest statement it holds for the lineage, or older than the last answer it accepted from that
   trustee, and **MUST** keep the time of that last answer for each trustee. At `certificates.md:69`: "A host **MUST NOT** treat an unanswered or failed
   refresh as a reason to refuse a contact or to un-pin one: …"
9. A host **MUST** follow neither of two statements with one serial and different contents, nor a
   statement whose hash differs from the one the answer lists, and **MUST** keep them and put the contact
   to its owner. At `certificates.md:61`: "… a verifier **MUST** refuse a leaf with an equal `notBefore`
   and different bytes."
10. A host **MUST** apply a verified switch at once: pin the new root, endpoint and leaf, and keep the old
    root as a former root. At `identity.md:24`: "… the *authorization* anchor is the root pinned at
    add-contact time, which no leaf moves."
11. A chain under a former root **MUST NOT** resolve to the contact; a contact's former roots **MUST NOT**
    count as another root for the address-claim rule. At `adding-contacts.md:83`: "A stranger whose leaf
    names an endpoint the receiver has pinned for another root, or had pinned for another root within the
    last 30 days, is never auto-accepted …"
12. A host **MUST NOT** rewrite its audit records at a switch, and **MUST** keep the contact's former roots
    for as long as it keeps the contact. At `adding-contacts.md:89`: "… the change is recorded in the
    owner's audit and shown to the owner as an event …"
13. A host **MUST NOT** hold two contacts for one root: at a switch it **MUST** withdraw a request from the
    new root still waiting for the owner, and **MUST NOT** apply a switch automatically when the new root
    is already an active, `pending_out` or blocked contact. At `mcp-server.md:52`: "A caller that sends
    `request_contact` while its earlier request still waits is answered `pending_approval`."
14. A new address that comes with a switch **MUST** be handled under `accept_new_hosts` and the
    address-claim rule. At `adding-contacts.md:87`: "When a person moves to another host, the new host
    holds a fresh leaf naming its own endpoint and a copy of the person's contact book (§9), and nothing
    of the old host's."
15. A switch for a root removed within the last 30 days **MUST** go to the owner under `ask`. At
    `adding-contacts.md:92`: "A receiver therefore **MUST** keep, for 30 days after a `remove_contact`,
    the removed root and the leaf that removed it; …"
16. A contact whose succession value is contested **MUST NOT** follow a switch automatically. At
    `certificates.md:63`: "The rule is absolute."
17. A host **MUST** keep the highest serial and the statement hash with the pin, and an import **MUST
    NOT** lower them. At `hosting.md:172`: "An imported leaf **MUST NOT** replace a pin the host validated
    itself, and a row's `leaf` is pinned only when `[leaf, root_cert]` validates at the row's `endpoint`
    (§14.2)."
18. A host **MUST NOT** check a trustee's flag for a message or on the path of a call, and **MUST**
    check it only on its owner's request, once on each of the three events but at most once a day for
    each pinned contact and after a random delay, or on its owner's period of a day or longer. At
    `certificates.md:69`: "A host refreshes only the contact its owner names, when the owner asks."
19. A flag check **MUST** ask by bucket and never name a root, **MUST** bound each answer by the bytes
    read and all of them by one timeout, and **MUST** pass the address guard of §3. At `certificates.md:3`:
    "Everything a verifier needs is in the chain it is handed; nothing is fetched, and there is no
    directory." (SEP-0008 changes this sentence first.)
20. A host **MUST NOT** un-pin or refuse a contact on an unanswered or failed check, and **MUST** show an
    unsigned, expired or unverifiable answer as not confirmed. At `certificates.md:69`, as for 8.
21. A receiver **MUST** hold a `switch` argument of `request_contact` to its bound, **MUST** answer the
    call as it answers any guest's `request_contact`, and **MUST NOT** apply the switch before the call
    is answered. At `mcp-server.md:49`: "\| `request_contact` \| `card` (string), `note`
    (string, optional, at most 1024 bytes) \| `{"status": "pending"}` \|".
22. A host **MUST NOT** accept a leaf under a new root for an account it holds under another, except with
    a switch statement verified as in steps 1 to 5. At `hosting.md:54`: "\| `expect_root` \| the
    fingerprint of the identity's root, which the wallet proves by §2.2 \|".
23. A host enrolled as a trustee **MUST NOT** answer as a trustee at a hosting address it vacated. At
    `hosting.md:34`: "… answer calls at the old address exactly as it answers calls for an address it never
    served."
24. A host **MUST** refuse a signed trustee object whose type tag is not the one the step expects. At
    `certificates.md:53`, as for 6.

Changed: §14.2 rule 2 (one more exception), §14.3 (SEP-0010's "never replaced" gains two exceptions),
§14.4 (a chain under the new root of an applied switch is followed), §9 (the trustee-record exception),
§9.1 (a purpose), §9.2 (the columns), §5.3 (removed contacts and the claim rule), §6.2 (an
argument), §12 (a limit and conformance). Nothing is removed. Registry entries are assigned when the
text is written.

### Open questions

1. **With SEP-0010, or not at all.** The trustee is a form of SEP-0010's value; if SEP-0010 is deferred,
   this SEP is deferred with it. The two are alternatives a person chooses between in the first cut: a
   successor they keep themselves, or a trustee.
2. **The bounds.** The address's 256 bytes, the 16 KiB `switch` argument, the three answers' caps
   (256, 32 and 16 KiB), at most 4 delegations, and one timeout (10 seconds is proposed) are estimates.
   The measured objects are smaller (a statement 7,993 bytes; the largest bucket answer simulated 8,864;
   the standby's history 16,101 bytes before the statement, computed from the measured records); a
   trustee that rotates yearly for decades needs the history cap, or a rule that drops rotations behind
   a delegation.
3. **The minimum per bucket.** `k` = 256 is proposed. Buckets are uneven, so the width that keeps the
   minimum leaves typical buckets well above it (median 488 for `k` = 256 at a million roots, measured),
   and a trustee with fewer than about 2 × `k` roots has one bucket (estimated from the simulation). Small
   trustees have small buckets.
4. **The statement's encoding.** The measured layout is fixed-width binary. The text may prefer DER, as
   the certificates use; sizes change by a few bytes.
5. **The `none` exception.** Admitting a trustee over a pinned `none` lets a thief of a root without a
   trustee appoint one; refusing it would bar every existing identity from opting in except by a new
   root. This SEP takes the first, with the two safeguards.
6. **A post-quantum R1.** A switch can give an existing identity a post-quantum root; it then pays the
   certificate sizes SEP-0010 measures. Whether R1 may be such a root is left to SEP-0010's open question 4.
7. **The periodic check's floor, and the bound on event checks.** A day is proposed for both: the
   owner's period, and at most one event-caused check per pinned contact, after a random delay. A
   shorter period tells the trustee more about who asks, and costs more requests; a looser bound on
   event checks lets anyone who sends a leaf naming a contact's lineage make a host ask about it.
8. **Is the trustee's first record self-signed?** Recommended: no, because the pin authenticates it and
   a signature adds 7,856 bytes to a record of 76 (measured), and to every history a contact fetches.
   The alternative is a first record signed by the first key it names.
9. **The age of an answer for the newest-state check.** One hour is proposed (estimated). A longer
   bound widens the window in which an attacker who can answer at the trustee's address replays an
   answer from before a correction; a shorter one makes a slow or briefly unreachable trustee leave
   more switches "not confirmed".

## Wire

An implementation of this SEP does not interoperate with a 1.0 implementation: every 2.0 leaf carries
the succession extension, which a 1.0 verifier refuses (`certificates.md:30-32`; the unmodified Go port
refused such leaves with "leaf extensions are not exactly the profile", measured). It moves nothing
SEP-0007 and SEP-0010 do not already move: `X-HDTP-VERSION:2`, envelope `v: 2`, and `hdtp_export: 2`,
whose header gains three columns in the same generation.

Within 2.0, a 2.0 verifier that implements SEP-0010 and not this SEP refuses every leaf that names a
trustee, because the `trustee` alternative is outside its profile. The two therefore ship together. A
contact still on 1.0 is reached after a loss only as today, by a new card over a human channel.

`request_contact`'s new argument is optional. Because this SEP ships with SEP-0010, every 2.0 receiver
reads it; a caller that leaves it out is a stranger's request, as today, and the switch then reaches
that receiver only by its flag check (the third event: a stranger naming a pinned contact's trustee and
lineage).

## Security

**§14.5's cases.**

| The attacker holds | Today | With this SEP |
|---|---|---|
| **The root**, from a stolen and opened wallet record or backup file | a new identity | for an identity that named a trustee: the thief can issue leaves as today, but cannot change or drop the trustee; the person recovers through the trustee, and the switch moves every contact it reaches to R1, refusing the old root from then on. For an identity with no trustee: unchanged, and the thief can appoint a trustee of their own (below) |
| **The root's private key, computed from its public key** | a new identity | as above; a contact that held a successor value instead follows SEP-0010's activation |
| **A deceived trustee** (new row): a forger passes the document check | — | the trustee signs a switch to the forger's root, and every contact the switch reaches moves at once, with everything it held. The person learns from the trustee's notice; the way back is a corrective switch by the same trustee. What was sent in between went to the forger |
| **A trustee's current key** (new row) | — | the thief can sign switches until the trustee rotates to its committed next key, which outranks the stolen one; a contact that checks the newest state follows the rotation, so the stolen key signs nothing that counts from then on. Switches applied before the rotation stay applied: the way back is a corrective switch to a fresh root, and a former root cannot be returned to. A forged first record is refused by the pin (measured) |
| **A trustee that shows two faces** (new row): different answers to different contacts | — | a contact that holds both, or a statement whose hash the answer contradicts, follows neither and puts the contact to its owner (measured, in simulation). Done on purpose and kept consistent per contact, nothing in this SEP detects it: the notice to the person is the trustee's own |
| **The lodged delegation, released early** (new row) | — | whoever holds it can take every lineage of that trustee. No contact can check the release condition; it is held by the requirements, not by the protocol |
| **A forged appointment on first pin** (new row) | — | the first pin of a trustee value rests on the old root's signature, which is classical for every identity that exists today; whoever forges it before a contact sees the true value pins a trustee of their own there |
| **A replayed switch statement** (new row) | — | against a trustee answering live, refused once the trustee shows a later state: a host follows the newest state, never the statement handed to it (measured, in simulation, with an honest trustee that was reachable: a verifier checking the serial alone followed the replay; one following the newest state did not). Replayed together with old, still-valid bucket answers by someone who can answer at the trustee's address, it is refused only by step 4's age bound and its rule against an answer older than one already accepted (not measured) |
| **A leaf key**, from a host | renewal outranks it | unchanged. A leaf key signs no trustee object, and a host cannot write the appointment |

**What remains, stated plainly.**
- **One trustee, switching at once, is a single point of takeover.** A forger who passes its document
  check, two colluding staff, a thief of its key, a trustee compelled by a court, or a standby that
  publishes its lodged delegation early moves the identity at every contact the switch reaches, with no
  window to object. The remedy is the same trustee verifying the true person and switching again.
  What was sent in between went to the attacker.
- **It replaces something no one could do with something an institution must not get wrong.** The
  person and the thief are told apart exactly as well as the document check holds.
- **A trustee that is also the host can take the identity by itself.** The requirements separate the
  roles on paper; the wire cannot.
- **A trustee can show a switch to one contact and hide it from everyone else.** Nothing in this SEP
  detects that when it is done on purpose. A receipt to the old address, or a public log, would; neither
  is taken (Alternatives).
- **After a switch, anyone who knew the old root can ask the trustee where the identity is now**, a
  blocked or removed contact and the thief included, for as long as the person keeps the pointer there.
- **Every enrolled root is tied to a legal name at one party.** A root that was a pseudonym to everyone
  is no longer one to the trustee, and a breach there exposes every such tie; together with its key, a
  breach is a mass takeover.
- **A trustee that keeps who has whom in contacts**, a later layer some may add, would hold for every
  enrolled person their legal name and their contacts: a directory and a social graph, at the party that
  is already the single point of takeover. It is outside this SEP.
- **The flag check tells the trustee something.** A periodic check tells it regularly, though one bucket
  answer for many contacts tells it less than one question per contact would. For a self-hosted node, the
  address that asks is one person.
- **The flag check is an oracle.** A leaf's lineage id is public, so anyone can send a host a stranger's
  leaf naming a contact's trustee and lineage, and the host then fetches that contact's bucket. Whoever
  sends the leaf and can see the trustee's requests (the trustee itself, or anyone who reads its logs)
  can learn whether that host holds that identity, whatever the bucket's size. The bound of one
  event-caused check per pinned contact a day, after a random delay, slows this and does not stop it.
- **The person's notice can go to the forger.** The trustee's notice is the only way the person learns
  of a switch made on a deceived check, and it goes to the channels enrolled with the trustee. A forger
  who has taken over the person's phone number or email address receives it too, and the person may
  not.
- **An answer can be replayed within its age bound.** Someone who can answer at the trustee's address
  (through its name, its certificate, or a stale cache in front of it) can serve a host signed answers
  from before a correction, as long as they are within step 4's bound and no older than what that host
  has already seen from the trustee.
- **A stolen root with no trustee can be given one by the thief**, at any time. The contacts' owners are
  shown an event; the person is not, unless a contact tells them. Nothing stops it, and the true person
  can never remove that trustee, because removal needs the trustee.
- **A wrong switch hands over everything at once**: every permission and every thread. The contact's
  owner can block or remove afterwards; nothing waits for them. A wrong switch is not undone: the person
  who still holds the old root moves to a fresh one, because a former root cannot be returned to.
- **A switch reaches only contacts that hear of it.** A contact the push missed, whose owner never asks,
  to whom no event comes and whose period is off, keeps talking to whoever holds the old root.
- **After a total loss** (root, host account and the wallet's book) there is no list to push to. Contacts
  learn when R1 knocks as a stranger naming the same trustee and lineage, or when their owner asks.
- **Lock-in.** Changing or leaving a trustee needs that trustee. Fees, delay or refusal are an audit
  matter and nothing more, and a trustee that vanishes with no lodged delegation cannot be left at all.
- **People will misread it.** "Trustee" sounds like someone who holds messages; an enrolled phone number
  feels like recovery and is not; recovery does not bring back messages or a lost book; a contact reads
  "moved by trustee" as proof. Wallet and host wording has to carry this.
- **History under the old root.** A host's audit keeps the records it wrote about the old root under that
  root; they are read as the contact's only through its former roots.
- **Not designed here:** death and inheritance, a person without documents, a person under duress beyond
  the one private step the requirements ask for.
- **Not known:** whether certified hardware signs with SLH-DSA today; what an audit of this kind costs or
  who accredits it; the statutory retention periods; any deployed post-quantum recovery through trustees
  to compare with.

**§11's trade-offs.** "Renewal" and "Custodial hosting" change as the sentence table says. **§13.5's.**
The trustee's signatures are post-quantum from the start; the appointment's first pin is not, because it
rests on the old root's signature.

**Intrusion scenarios.** Each is forged before it is signed: a leaf with the fault, then signed by the
root named; a trustee object with the fault, then signed by the key named. In `vectors/intrude.mjs`, a
new category `trustee`, with the attacker's identity and keys new every run:

1. a leaf whose trustee value carries a 15-byte lineage id: rule 1;
2. a leaf whose trustee address is not in the normal form (a trailing slash): rule 1;
3. a signing request that carries a succession value: refused by the wallet;
4. a leaf naming a trustee, returned without the trustee's acceptance: refused by the wallet;
5. a switch statement under a trustee whose first record does not hash to the pinned value (the forger's
   own well-formed key and history): refused at step 2;
6. a switch signed by the trustee's key before a rotation the history shows, which the fresh answer
   under the current key does not list: refused;
7. a rotation to a key that was not committed: refused;
8. a delegation signed by a voided key: refused;
9. a history with a rotation left out: refused;
10. a switch for another lineage: refused;
11. a replay at a serial not above the one held: refused;
12. a validly signed switch the trustee's fresh answer shows as not on the current path: refused and kept;
    and the same replay served with signed bucket answers from before the correction, still within their
    validity period but older than an answer the host has already accepted from that trustee: refused
    and kept;
13. two validly signed switches with one serial: neither followed; the contact goes to its owner;
14. a valid switch while the trustee cannot be reached: nothing applied; "not confirmed";
15. a valid switch whose new chain names another lineage: refused;
16. after a switch, a newer leaf under the former root, signed by it: resolves to no contact;
17. a leaf under the same root naming another trustee, with no delegation: accepted as a leaf; contested;
18. a valid switch for a root removed 10 days earlier, under `auto`: put to the owner under `ask`;
19. a valid switch at a new address, under `ask`: the root moves, the address waits for the owner;
20. a valid switch whose new root is already a blocked contact: not applied; put to the owner;
21. a `request_contact` whose `switch` argument is over its bound: refused before any signature;
22. an export row whose `switch_serial` is below the importer's: the importer's stays;
23. a signed trustee object whose type tag is a bucket answer's, offered as a statement: refused.

Each is shown red against a verifier or wallet without the matching MUST.

**The controls that must get through**, run last because they change the pin: a valid switch from the
pinned trustee's current key, confirmed by its fresh answer, moves the contact; then a valid switch
signed by the standby after a delegation from the pinned record, which moves it again. Two more, on
contacts of their own: a switch signed before a rotation that the fresh answer under the rotated key
still lists, which moves the contact; and a contact pinned to R0 that missed R0→R1 and R1→R2, which
verifies both and moves to R2 in one step. A probe of an earlier round passed the first two
against a scratch verifier (Evidence); the last two are new and not yet run.

## Alternatives

What was considered and not taken into the first cut, each for the owner to bring back:

- **A waiting period in which the old root can cancel, or two independent parties.** The design's
  choice is a switch at once by one trustee. Either alternative would narrow the single point of
  takeover above; each would also let a thief who holds the old root delay or block the person.
- **A public log of switches, witnessed by others.** The one thing that would let anyone detect a
  trustee showing different answers to different contacts. It reverses "no log" (`index.md:5`), and a
  public link from one root to the next can never be erased once the trustee has tied it to a name.
- **A receipt.** A contact's host that applies a switch sends the statement once to the old root's
  address, and the person's own host checks its own lineage when it gets a new leaf. The only detectors
  of a two-faced trustee short of a log that do not depend on the trustee. An addition nobody ordered.
- **Trustee and committed successor together.** The person also commits to the next root in advance
  (SEP-0010), and the trustee may only confirm that root, so a deceived or dishonest trustee cannot name
  a root of its choosing. It costs the person a second secret to keep, which a trustee was meant to spare
  them. The stronger choice where the trustee is a host.
- **A warning the person can raise by passkey** ("new addresses need approval until a date"), which moves
  nothing and expires. Useful in the hours before a document check.
- **More than one trustee, or a threshold.** One is the aim. The `CHOICE` can carry more later.
- **Binding the appointment into a new root's fingerprint**, so that no leaf can ever name another. It
  closes the first-pin gap for new identities, and means a trustee can be chosen only when the root is
  made, which the design's "any time" excludes. Likewise **appointment only at the root's making or at an
  identity's first 2.0 leaf**.
- **The pointer to the new address off by default.** Contacts are to get the new identity from the
  trustee, so it is on.
- **Holding permissions beyond the basic preset until the contact's owner confirms them.** The design
  moves everything at once.
- **An undo by the contact for 30 days.** It could never be used: after any switch the trustee shows the
  old root as switched away.
- **A freeze signed by the root or a leaf.** Any host holding a live leaf could kill the identity.
- **A switch on a court order or a death certificate.** A death report stops future switches and publishes
  nothing; inheritance is another flow.
- **A trustee property in the card** beside the leaf: a second copy of a value the leaf already holds.
- **A notice signed by the old root.** The root "signs nothing but certificates" (`index.md:7`), and in the
  case that matters the thief signs the same notice.
- **Refusing a leaf that names another trustee value.** A forger copies the true value, and whoever arrived
  first becomes permanent.
- **Pinning the trustee's key rather than its first record.** A thief of that key could write a second
  history with a next key of their own, and every honest rotation would look like another trustee.
- **Re-keying the audit at a switch.** The reference node's audit table refuses every update, and the
  whole re-keying rolled back when it was included (measured); an audit that a switch rewrites is not an
  audit.
- **Carrying the switch in `update_contact`.** The caller arrives under a root nobody pinned, at the
  guest tier, where `update_contact` is not offered.
- **A list of approved auditors that contacts check.** A certificate authority by another name.

## As the 2.0 draft takes it

On 2026-12-24 and 2026-12-27 the owner decided that identities move to 2.0 by a one-time hand-over and
that a trustee signs every hand-over. The compiled 2.0 draft (branch `hdtp-2.0`,
`docs/2.0-compile-notes.md`) takes this SEP as section 16, with these changes:

- The trustee signs with the root's algorithm, `id-MLDSA65-Ed25519-SHA512`, not SLH-DSA, since SEP-0010
  and its verifier are gone; open there (choice 9). `docs/trustee-requirements.md` point 8 follows.
- A trustee's statements are compact JWS, like everything else signed, not fixed-width binary
  (choice 10).
- The hand-over: the old root signs one certificate that names the trustee, and the trustee signs the
  move; the old root does not sign the new one. Someone whose old root is already lost cannot hand
  over (choice 11).
- A move pins the platform it arrives with; the person's other platforms are met again as new ones
  (SEP-0018; choice 16).
- The closing date is held to each host's own clock (choice 29).
- A contact contested by a leaf's value still follows a move by the trustee pinned for it, where MUST 16
  stopped it: the owner's decision of 2026-12-30. MUST 16 stands for a trustee that shows two faces.
- The trustee's history leaves out what concerns one person. A bucket lists for each root
  the switch from it, or else the delegation or release of its lineage, and no longer its serial; and a switch
  counts under any key of the walk when it is listed (choice 31).
- A lineage keeps its id and its serials when it passes to another trustee.
- A statement by a trustee that has handed everything over counts only when its successor lists it, and
  is not two faces: a delegation lodged in advance is older than the switches signed after it.
- The trustee's tag in the succession extension is `[0]` (choice 8).
- A switch carries no hash of the one before it, and a bucket no validity period: no check reads them.
- The history is not signed as a whole: each rotation and delegation in it is, and its bucket width is not. The minimum `k` is not published but fixed at 256 roots (section 16.5).

Before a release: at least one trustee that meets these requirements has to be running, and who that is
has not been decided.

## Evidence

**How it was measured.** All on 2026-12-05, in scratch programs, with nothing written to any repository.

- *The trustee's signatures.* SLH-DSA-SHA2-128s, pure, empty context, deterministic, with the Rust crate
  `slh-dsa` 0.2.0 (checked byte for byte against NIST's ACVP vectors for that set, as SEP-0010's Evidence
  records), in fixed-width big-endian layouts of the probe's own: a switch statement (137-byte body, 7,993
  bytes signed), the trustee's first record (76 bytes, unsigned), a rotation (7,972), a delegation
  (7,977). Accepted: a switch by the trustee's rotated key walked from the pin, and a switch by the standby
  walked through a rotation and a delegation. Refused, each with its reason: a forged first record; a
  switch checked against the pre-rotation key; a rotation to an uncommitted key; a delegation by a voided
  key; a delegation naming one key and signed by another; a history with the rotation left out; a flipped
  bit of the new root; a replay at a serial not above the one held; another lineage; a record after the
  hand-over. Times, Rust native: signing 151.385 ms (median of 11), verifying a statement 0.158 ms (median
  of 101), the standby's walk 0.474 ms (median of 51). Both statements verified in Go with
  `github.com/cloudflare/circl` v1.6.5 and in a WebAssembly build, and both refused a flipped body bit.
  Go 1.26.6 and 1.26.11 have no SLH-DSA (search of the sources, API files and documentation).
- *The appointment.* A scratch program built 2.0 leaves with hdtp-identity's Go port at `2d9f09a`, after
  rebuilding the 1.0 vectors `root_a` and `leaf_a` byte for byte, and added the succession extension in
  three hypothetical DER forms. A scratch profile check accepted the six 2.0 leaves and refused, as
  separate mutants, a 15-byte lineage id, a trustee address with a trailing slash, the extension twice,
  the extension critical, a byte after the value, and an unlisted third extension; the unmodified port
  refused every 2.0 leaf. Sizes as given above. The pointer card was built with hypothetical property
  names and measured against two QR libraries.
- *The replay.* A simulation with Ed25519 standing in for the trustee's key and buckets of 4 bits, so no
  size or time from it applies to SLH-DSA. A verifier that checks signature, old root, lineage and serial
  followed a replayed statement the trustee had since corrected; a verifier that follows the trustee's
  fresh answers ended at the corrected root. With the trustee unreachable, the second applied nothing and
  finished the switch when the trustee answered again. With two validly signed statements under one
  serial, the first verifier took whichever came first and the second followed neither and put the contact
  to its owner. A single honest switch got through; a statement under another key was refused by both.
  With the second verifier's newest-state step removed, its checks failed (the mutation run then stopped
  early, so it is red but not a full report).
- *The re-keying.* The reference node's SQLite schema at hdtp-gateway `3324f09` (all seven migrations,
  34 tables), in stock SQLite: twelve columns in twelve tables hold a contact's root. Moving eleven of
  them in one transaction committed; adding the audit table's column rolled the transaction back on its
  append-only trigger; a new root that already had a waiting request rolled it back on the contacts
  table's unique key. The node's Postgres schema has the same twelve columns, the same trigger and the
  same keys (`migrations/postgres/0001_base.sql`, read, not run). Step 6's rules are written from these
  results; the transaction step 6 now prescribes was not itself run (below).
- *The bucket.* A simulation of 1,000, 10,000 and 1,000,000 random roots, ten trials each, finding the
  widest bucket that keeps a stated minimum in every bucket, and the answer's size with 0.1% and 1% of
  roots switched; numbers as given above. Framing and the validity period were not counted.

**Not measured, and stated as such above.** Any real trustee, enrolment or document check; any network
fetch of the flag check; SLH-DSA signatures inside a certificate; a phone, a browser or a serverless
runtime; the history cap for a long-lived trustee; the cost of an audit. The transaction of step 6 as
now written (re-key the working state, keep the removal record under R0, discard R0's waiting address,
withdraw a waiting request from R1, write one audit record), which differs from the eleven columns the
probe moved; a re-key on Postgres; the person's own host taking a new root for an account it holds
(MUST 22); a bucket answer replayed from before a correction by someone answering at the trustee's
address; the bound on event-caused checks.

**Vectors.** Appendix B gains, from stated seeds: a trustee's first record and its pin; a leaf naming
that trustee under an Ed25519 root and a P-256 root; a rotation; a delegation to a standby; a release;
an acceptance; a switch statement and a second one chained to it; a bucket answer; and the cases of a
replay under an older state, two statements with one serial, a lineage mismatch, a two-link delegation, a
broken one, a removed contact and a release. Generated by Rust and by Go and held to both by
`vectors/check.mjs`. The seed's own generation needs an SLH-DSA implementation that its runtime does not
have (SEP-0010's Evidence).

**Intrusion scenarios.** The twenty-three above and the two controls, in the seed and in the identity
core's intrusion suite by name.

**Implementations.** None is built. When this SEP is accepted:

| Holder | Change |
|---|---|
| the specification | the new section, §14.1 to §14.4, §9 to §9.2, §5.3, §6.2, §11, §12, the introduction; Appendix B; the scenarios; the trustee requirements as a document beside it |
| the identity core, both ports | the `trustee` alternative in the profile; the trustee objects' parsing and verification with SLH-DSA; the decision that applies a switch, refuses former roots and raises the events; the wallet's record of the value and the acceptance |
| the wallet | choosing a trustee, showing its audit statement, the `appoint` purpose, the acceptance before release, and the events in its book |
| a host | the pin's new state and its travel; `request_contact`'s argument; the flag-check client under the address guard with its caps and timeout; the owner's check of one contact and the periodic setting; step 6 in its store, which leaves the audit alone; accepting a new root for an account only with a verified switch |
| a reference trustee | the lineage store, the three answers, the signing, the notices; the document check is an operator's step outside engineering |
| SEP-0008 | a fetch at the pointer after a verified switch is one more case in which a host fetches |
| SEP-0010 | the `CHOICE` gains `[1]`; its scenario 4 moves to `[2]`; its "never replaced" gains two exceptions |
