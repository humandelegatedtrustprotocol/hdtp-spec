## 16. Moving to a new root

A root is never replaced by its own word: whoever holds a stolen root could say the same. An identity moves to another root only when a **trustee** the person named signs the move, after checking the person's legal documents. Contacts who see that signature follow at once, with the conversation, the permissions and the name they gave. There are two occasions: **recovery**, after a root is lost or stolen, and the one-time **hand-over** of a classical root of an earlier generation (§16.6). Every move, of either kind, is signed by a trustee.

Naming a trustee is the person's choice, at any time, and an identity can do without one. A person without one who loses their root starts a new identity (§2).

### 16.1 The actors

- **The person, their wallet and their host**, as everywhere.
- **The trustee**: a party with one long-lived signing key, the next key committed in advance and kept offline, an HTTPS address, and one **lineage** for each person enrolled: a random 16-byte id, the identity's roots in order, and every move, numbered from 1; it stays the same lineage, with the same id, when it passes to another trustee. A trustee holds no root key, no leaf key, no contact and no message. A host that is also a trustee holds a trustee key, record and address of their own, under a consent of their own, and **MUST NOT** answer as a trustee at a hosting address it vacated.
- **A standby trustee**, named by the trustee in advance, for the day it stops.

What a trustee must be — how it checks documents, keeps its keys and is audited — is set out in the requirements for trustees, beside this specification. No contact checks any of that: a contact trusts a trustee's signature because the person's own leaves named it. The wallet shows the person the trustee's audit statement before they name it, and where the trustee is also their host, says that one operator will then hold both powers.

### 16.2 Naming a trustee

The succession value of every leaf (§14.1) is `none` or the trustee: the SHA-256 of its first record, its address, and the lineage id. It names the **first record** and not a key, so the value never changes when the trustee changes keys. The record is canonical JSON of exactly `{"key": <JWK>, "next": "<hash>"}`: the trustee's first key, and the thumbprint (§14.6) of the key that will follow it. It is not signed: the hash authenticates it.

1. The person goes to the trustee, which verifies their legal documents and creates a lineage.
2. The person's wallet writes the trustee's value into the next leaf of each platform (§9.1, `appoint`) and shows the first to the trustee. Only the holder of the root can put the trustee's random id under the root's signature, so this proves the person holds the root, and the root still signs nothing but a certificate.
3. The trustee signs an **acceptance** and records the root as the lineage's first. A wallet **MUST NOT** give a host a leaf that names a trustee for the first time, or another trustee, before it holds that acceptance; an appointment (§16.6) and a first leaf under a new root (§16.4) need none, since they count for nothing before the trustee's switch.

A host that serves a renewed leaf naming a trustee for the first time, or another, **MUST** then call `update_contact` at every active contact, so that each pins the value before there is a loss.

**Open.** How the wallet and the trustee exchange the value, the leaf and the acceptance — through the trustee's own page, a file, or a call — is not fixed here, and no contact depends on it.

Only the wallet writes the value, from its own record: it **MUST** refuse a signing request that carries one (§9.1), or a custodial host could have the person's own root appoint a trustee the host chose.

### 16.3 What a trustee signs

A trustee's key is of the root's algorithm (§14.1), so a verifier needs one hybrid signature and not two. As a JWK (RFC 9964) it has `kty` `AKP`, `pub`, the base64url of the 1,984 bytes, and `alg` `id-MLDSA65-Ed25519-SHA512`, a name of this document's own, since JOSE registers none for this pair. Its signature is made and checked as §14.1 says, with the empty context. A trustee signs these objects of §14.6 and no others, each with `kid` its key's thumbprint. `rec` is the record hash of the trustee that signs, and `lin` the lineage id it knows the person by:

| `typ` | Says | Claims |
|---|---|---|
| `hdtp-switch+jws` | this identity moves to a new root | `rec`, `lin`, `from`, `to` (root fingerprints), `serial` (one more than the lineage's last, from 1), `iat` |
| `hdtp-accept+jws` | this root is enrolled | `rec`, `lin`, `root`, `iat` |
| `hdtp-rotation+jws` | my key is now this one | `rec`, `key`, `next`, `iat`; signed by the new key, which is the one the record or the rotation before it committed to |
| `hdtp-delegation+jws` | my lineages, or this one, pass to another trustee | `rec`, `lin` (absent for all), `to_rec`, `to_address`, `iat` |
| `hdtp-release+jws` | this lineage has no trustee any more | `rec`, `lin`, `iat` |
| `hdtp-bucket+jws` | these roots of this bucket have moved, or their lineage has left me | `rec`, `bits`, `prefix`, `moved` (an array of objects of `root`: the root's bucket hash, and `statement`: the SHA-256 of the switch from it or, where this trustee holds none, of the delegation or release of its lineage), `iat` |

A root's **bucket hash** is the SHA-256 of the 32 bytes its fingerprint encodes. In a bucket object every hash, and `prefix`, is lower-case hex. A statement is hashed as the bytes its signature covers, the header and claims parts of its compact serialisation with the dot between them: two signatures over one statement are one statement.

A switch is about 5 KB. A rotation to the committed key outranks anything the current key signs, and the next key stays hidden from any attacker until it is used. A trustee that stops hands its lineages and its address to its standby, by a delegation without `lin`: the standby serves the stopped trustee's history there, and lists in its own buckets all that trustee listed. A trustee lodges such a delegation with its auditor in advance, for a stop nobody planned, and lodges a new one at every rotation, which voids the old. A key that has handed everything over signs nothing more. A verifier walks at most 4 delegations between the pinned record and the signing key.

**Open.** The trustee's algorithm could be SLH-DSA-SHA2-128s, which rests on hash functions alone, at 11 KB a switch and a second signature algorithm in every verifier. Proposed: the root's own.

### 16.4 Making the move

1. The person proves themselves to the trustee with legal documents, at the level of enrolment. A phone number, an email address or a passkey gets them a session and never a move.
2. Their wallet makes a new root, R1. Their host asks for its first leaf (§9.1, `new_root`), which names the same trustee and lineage and is shown to the trustee.
3. The trustee signs the switch from the old root, R0, to R1, adds R1 to the lineage, and tells the person on every channel they enrolled, when the case opens and again when the switch is signed. That notice delays nothing; it is how a person learns of a move they did not ask for.
4. From then on the trustee's answers (§16.5) show R0 as moved.

**The person's own host** keeps that leaf aside until it has verified the switch as §16.5 has a contact do, asking the trustee itself; a host **MUST NOT** put an account it holds under one root under another on any other word. It then serves R1, destroys every key of the leaves under R0, and calls every contact. A host that never held R0 checks the switch by the trustee and the lineage that R1's leaf names, in the place of a pinned value.

### 16.5 How a contact follows

**The switch object.** What proves a move travels as one JSON object, `switch`: `statement`, the switch; and, for a hand-over, `appointment` and `root`, the two certificates of §16.6, base64url DER. It reaches a contact's host in three ways:

- **Pushed.** The new root is pinned nowhere, so its call arrives at the guest tier: `request_contact` carries `switch` (§6.2): the one from the last root that contact is known to have accepted, or else the identity's first. The host calls every contact so after a move, and again one that answers a later call as a stranger's; a message so answered is then retried as to a peer that cannot be reached (§7).
- **With a chain.** A fetch that names a former root at an endpoint that serves its successor, and a call sealed to a key of that root's leaf, are answered with the current chain and `switch` (§14.4). The switch given is the one whose `from` is the root the asker holds, with its appointment where it had one.
- **Asked for.** A host that holds a trustee's value asks that trustee whether a root has moved, with these `GET`s at the trustee's address, under the address guard of §3, with no credential, all under one timeout:

| Path under the trustee's address | Answer | At most |
|---|---|---|
| `/history` | JSON: `record`, `signed`, the trustee's rotations and its delegations without `lin`, in order, and `bits`, its current bucket width, 0 to 16 | 1 MiB |
| `/bucket/<bits>/<hex>` | the bucket object for the first `bits` bits of a root's bucket hash, written in whole hex digits with the spare bits zero, and `0` when `bits` is 0 | 256 KiB |
| `/statement/<hex>` | JSON: `statement`, the one with that hash in hex, and, with a switch, `endpoint`, where the new root answers, which the person keeps current there | 16 KiB |

A question names a bucket, or the hash of a statement a bucket listed, and never a root. A trustee chooses `bits` so that every bucket holds at least 256 roots, or uses one bucket while it has fewer, and a host asks by no width above 16.

**When a host asks.** Never for a message as such, and never before the call in hand has been answered. It asks when a `switch` reaches it, in any of the ways above; when its owner asks about a contact; when an import names a later root of one (§9.2); after a call has been answered, once, when that call showed a pinned contact at a new address, a leaf with another succession value than the pinned one, or a stranger whose leaf names a pinned contact's trustee and lineage; and on a period its owner chose, of a day or longer, with a random offset. The checks that calls cause are at most one a day for each pinned contact, each after a random delay, because anyone can send a leaf with a public lineage id. A `switch` that verifies under the key of step 2 below is checked at once.

**What it checks.** A host **MUST** take these steps in order, after the call that brought a switch has been answered, and **MUST** apply nothing unless all hold:

1. *Before any signature.* `from` is a root it has pinned, or removed within 30 days (§5.3), and the pinned succession value names a trustee; or a classical root it has pinned, with an appointment that passes §16.6, whose value then stands for the pinned one; or the `to` of a switch it verified just before in this same run. The bounds hold, and a pushed switch is within the guest budget (§12).
2. *The trustee's key.* Starting from the first record, which hashes to the named value, it walks the rotations, and a delegation of all lineages where there is one, to the signing key. It takes the history from the trustee's own address, or the standby's after a delegation, and never from the caller, who could leave a rotation out. It keeps the last key a walk from that record reached, and refuses a later walk that does not pass it, unless a rotation has since replaced the key that signed a delegation on the way there. A delegation of all lineages signed by a key that a rotation has replaced is refused.
3. *The switch.* Its `lin` is the named lineage, its `rec` a record of the walk, and its signature verifies under that key, or, when step 4 lists this very switch, under any key of the walk; and its `serial` is above the highest the host holds for this contact, and its `to` is no former root of it and no root already met in this run.
4. *The newest state.* It asks the trustee it walked to for the bucket of `from`, and follows what is listed there, each statement signed by a key of the walk: a switch to its new root, asked about next; a delegation to the trustee it names, walked to by step 2 and asked about the same root. It ends at a root that is not listed, or at a release. An answer counts only if it is signed, at most one hour old, and not older than what the host already holds from this trustee about this root, a switch or an answer. A switch the answers do not list on that path is refused and kept. If the trustee cannot be reached, the switch is kept, the owner is shown "not confirmed", and the next check finishes it.
5. *The new root's chain*, from the call or fetched at `endpoint` (§14.4), validates by §14.2 with the newest root in the place of the pinned one, and its leaf names this lineage and a trustee of the walk, or any value where step 4 ended at a release.

Two switches with one `serial` and different contents, or one whose hash differs from the switch the answers list for its root, are a trustee showing two faces: the host **MUST** follow neither, keep both, and mark the contact **contested** (§16.7) until its owner settles it. An unanswered or failed check changes nothing and never un-pins (§14.3); an answer that is unsigned, too old or unverifiable is shown as "not confirmed", never as "clear".

**What it does then**, at once and in one transaction:

- The new root is pinned, with the endpoint and leaf of its chain, and `from` joins the contact's **former roots**. For as long as the contact is kept, a chain under a former root is answered as a superseded leaf is (§14.3), with nothing recorded, shown to the owner or accepted; and an address the contact had under a former root is its own for §5's rule on addresses.
- The contact's row moves: its threads and messages, its permissions, `accept_delegated` (a list of agents becomes `off`, since it names platforms of the old root), the name its owner gave, its open requests and its settings. A blocked contact moves and stays blocked. Its other platforms are dropped, and each is met again under the new root as a new platform (§5.4). A new address or platform of `from` still waiting for the owner is discarded.
- The `serial` and the hash of the switch are kept with the pin and travel with it (§9.2); nothing lowers them but a release (§16.7), after which a new lineage counts from 1. The host's audit is history and is not rewritten; the move adds one record, naming both roots and the switch.
- The owner is shown one event: "moved by their trustee", with the trustee's address and the date, never "verified".

Four cases do not move by themselves. A contact contested by two faces (above) waits for its owner. A new address that comes with the move is still handled under `accept_new_hosts` and by §5's rule on an address that belongs to someone: under `ask`, the root and the row move at once, the address waits for the owner, the row has no address, platform or leaf, and nothing is sent until they accept one. A switch for a root removed within the last 30 days goes to the owner under `ask`. And when the new root already is a contact — active, `pending_out` or blocked — the owner chooses between the two, because a host **MUST NOT** hold two contacts for one root; a mere request from it, still waiting, is withdrawn into the moved contact.

### 16.6 The hand-over of a classical root

A **classical root** is a root of an earlier generation of HDTP, whose key is Ed25519 or P-256 alone. It is not a root of §14.1: no chain validates under it, and an identity that has only one cannot call or be called. It moves to a hybrid root once, by §16.4 and §16.5, with a trustee's switch like every other move.

A pin of a classical root names no trustee, so the old root names one, once, by an **appointment**: a certificate it signs, whose succession value is the trustee's. This is the same act as §16.2, a root's signature on a certificate that names the trustee, and it is the last thing the old root signs. It does not name the new root: the appointment already proves the old root, and its holder chose the trustee.

```mermaid
sequenceDiagram
    autonumber
    actor P as Person (wallet)
    participant T as Trustee
    participant H as Person's host
    participant C as A contact's host
    P->>T: legal documents, checked
    T-->>P: record, address, lineage id
    H->>P: signing request (appoint)
    P-->>H: appointment, signed by the old root
    H->>P: signing request (new_root)
    P-->>H: first leaf under the new root
    P->>T: both, shown
    T->>T: sign the switch, old root to new root
    H->>T: has the old root moved? (§16.5)
    T-->>H: yes: the switch
    H->>C: request_contact, with the switch and the appointment
    C->>T: is that the newest state? (§16.5)
    C->>C: pin the new root, keep the conversation
```

An appointment is a certificate of §14.1's leaf profile with these differences: its `signatureAlgorithm` and issuer key are the classical root's, Ed25519 or ECDSA P-256 with SHA-256 in the form with `s ≤ n/2`; it carries no platform extension and no sealing key, which the wallet leaves out though the CSR has one; and its key is the leaf key of the host that asked (§9.1). It authorises nothing but the naming, and no call is accepted under it. Beside it travels the classical root certificate, `root`.

A host **MUST** accept an appointment only when all hold:

1. `root` is self-signed, hashes to the classical root it has pinned, and had not passed its `notAfter` at the switch's `iat`;
2. the appointment verifies under that root's key, names a trustee, and was within its dates at the switch's `iat`;
3. the host's own clock has not passed the **closing date**.

A person whose classical root is already lost cannot appoint, and starts a new identity.

**The closing date** is 24 months after this version is released, and ends the hand-over for everyone at one instant. After it a classical signature proves nothing here, because a quantum computer that forged one could name a trustee of the forger's own, and that trustee could write any date it liked. So the date is held to each host's own clock, and a contact that has not heard of a move by then needs the person's new card.

**Until a contact moves.** A host whose contact is still pinned by a classical root keeps the row and its conversations, shows it as waiting, and sends it nothing until it has moved. The move reaches it by the first two ways of §16.5 only, since it knows of no trustee to ask: it is called, or it asks. When its owner writes to such a contact, and once for each after a move of its own identity, the host fetches the chain at the pinned endpoint by the classical root (§14.4) and checks the switch the answer brings. Once the contact has moved, the host calls it with the switch of its own move, where it has made one (§16.5), and then sends the message it kept. Two people who both move find each other so, while one of them still answers at the address the other knows. The new root therefore **SHOULD** be served at the old endpoint first, and a person who moves to another address in the same step, with a contact the call missed, shares a new card.

**Before there is a trustee.** The hand-over needs a trustee that meets the requirements, and an identity cannot move until its person has enrolled with one. A conforming host or wallet does not stand in for it. The wire cannot enforce that: whoever holds the old root can appoint a key of their own (§16.8). Until then the identity stays where it is, on the earlier generation, or the person makes a new identity and shares a new card.

**Open.** What a person may do before a trustee exists, proposed as above.

### 16.7 Changing or leaving a trustee

A verifier replaces a pinned succession value in three cases and no other, but that one which only a card gave yields to the first leaf's (§3):

- **`none` becomes a trustee** on a leaf's word, with an event to its owner: a trustee may be named at any time.
- **A trustee becomes another, or `none`**, with the pinned trustee's own signature. When a leaf names another value, the host asks the pinned trustee about the contact's root (§16.5, steps 2 and 4) after the call has been answered. If the walk passes the trustee the leaf names, for the same lineage, that value is pinned; if it ends at a release, the pinned value is `none`, and the leaf is read by the case above. Otherwise the leaf is accepted as a leaf, the pinned value stands, and the contact is shown as **contested**. A contact contested so **MUST** still follow a move by its pinned trustee (§16.5), and none by the trustee the leaf names: otherwise one leaf from a thief of the root would stop the recovery. It stops being contested at such a move, when such a statement is found, or when its owner settles it. One contested by two faces (§16.5) **MUST NOT** follow a move until its owner settles it.
- **A move** of §16.5: by the value the new root's leaf names.

An identity's platforms renew at different times, so a verifier reads a succession value only from a leaf whose `notBefore` is later than that of the leaf the pinned value came from.

The person asks their current trustee for a delegation or a release with legal documents, at the level of a move: a phone number, an email address or a passkey gets neither. The root alone can do none of this, or a thief would shed the trustee first. The new trustee runs its own check before it accepts; the lineage moves, and the documents never do. A trustee that vanished with no lodged delegation leaves the identities that named it naming it for good.

There is no undo. The way back from a wrong move is another move by the same trustee, to a fresh root: a switch **MUST NOT** name a former root of its lineage as `to`.

### 16.8 What remains

- **One trustee is a single point of takeover.** A forger who passes its document check, two colluding staff, a thief of its key, or a court's order moves the identity at every contact the switch reaches, with no window to object. The remedy is the same trustee, checking the true person and moving again.
- **A stolen root with no trustee can be given one by the thief**, a real one on the thief's own genuine documents, or a key and an address of the thief's own, which no contact can tell from it, and the true person can never remove it. The contacts' owners see an event; nothing tells the person. A person who names a trustee early closes this. For a classical root the same thief can make the hand-over in either way, and the first move to reach a contact stands. A real trustee refuses an enrolment whose legal name does not match the card's without a signed declaration, and that check is the trustee's, not the wire's.
- **A trustee can show a move to one contact and hide it from the rest.** Done consistently, nothing here detects it.
- **Every enrolled root is tied to a legal name at one party.** A root that was a pseudonym is no longer one to its trustee.
- **The questions tell the trustee something**: the bucket and the asker's address at every check, and the very person once there is a statement to fetch. Anyone who sends a stranger's leaf can make a host ask, at most once a day.
- **A move reaches only contacts that hear of it**, and that had pinned the trustee before the loss (§16.2). A contact the push missed, whose owner never asks and whose period is off, keeps talking to whoever holds the old root, until that root's leaves expire.
- **Recovery does not bring back** messages, a lost contact book or a lost host account. It brings back being known.

---

