## 9. Hosting

Direct calls need the recipient's server reachable. The hours it is not are answered by the thing a person-held root makes safe: **being hosted**. A host runs the identity's server all the time, under a leaf the person issued, and can be replaced, or joined by another, without the person losing anything. There is no relay role, and no store-and-forward gateway that would see every sender, recipient and timestamp for its trouble: a host delivers directly and, when the peer is unreachable until a deadline it sets, reports failure (§7). It never writes a gateway property on a card, and never honours one a card names (§3). This section is what a host holds, what it must do when the person leaves, and how the wallet on the other side behaves.

**Platforms.** A **platform** is one hosting relationship between a person and a host. The wallet gives each platform a **platform ID** of 16 random bytes when it first issues a leaf for it, and records it in its ledger with the endpoint. Under one root an endpoint has one platform ID: a later leaf for an endpoint the ledger holds carries that platform's, whatever the request asks for. A platform ID is an identifier, never a name. A wallet **MUST NOT** issue a platform ID that a request asks for: it chooses the ID, and it issues an existing platform's ID only for a renewal at the same endpoint or, by the person's deliberate act, a move of that platform to a new endpoint; the platforms of a new root (§16.4) so have new IDs. A person may have several platforms at once, one live leaf for each, and each host sees and does only what is its own: its conversations, its settings, its agents. What a person keeps on one platform is not on another unless they carry it there (§9.2).

Each platform has an **epoch**, an integer from 0, that the wallet raises by one when the person **resets** the platform: after a suspected compromise of its host, or to end at once every credential the host has signed. A reset is a new leaf with fresh keys at the higher epoch; the host then makes every working key and its credential anew (§14.6). Every contact that sees that leaf refuses everything of a lower epoch (§14.3). A renewal and a move keep the epoch.

**What a host holds.** The leaf certificate for the identity at its endpoint, that leaf's private key and its sealing key; a superseded leaf's sealing key until its `notAfter` (§2); the keys it certifies (§14.6); the identity's data — contacts, threads, media, invites, settings, audit log. Never the root. A host obtains a leaf by sending the wallet a certificate signing request (PKCS #10, RFC 2986) carrying the host's leaf key, its sealing key and the endpoint it will serve; the wallet shows the person the endpoint and the validity, and signs or does not. A provider's sign-up page for a person who has no wallet runs the same ceremony in the browser: the root is made or derived there (§2.1, §2.3), the first leaf is issued there, a copy is downloaded, or for a keepsake root the card is shown and its words asked back, before anything else happens, and no server sees a root. The ceremony runs in a document the provider's page cannot read — served from an origin that is not the provider's, pinned by integrity hash, and top-level rather than framed, because WebAuthn in a cross-origin frame depends on the embedder delegating permission, which not every browser allows. It hands the page back only the leaf; a page that could read the root would be the provider seeing it.

**Renewal** is §2: a CSR again, for the same endpoint, before the old leaf expires. A host **MUST** generate a fresh leaf key and a fresh sealing key for every leaf, and **MUST NOT** use either for any other leaf, so that a key compromised without anyone noticing dies with its leaf; a suspected compromise is the same act done at once, as a reset. A host **MUST** stop using a leaf's keys when the leaf has expired and **MUST** destroy them, keeping the key id so that an envelope still sealed to it is answered `certificate_renewed` (§14.4). A superseded leaf's own key it destroys as soon as the new leaf is served; the superseded sealing key it keeps until that leaf's `notAfter` and not a moment longer, and **MUST** destroy at once on a reset. It **MUST NOT** use a sealing key for anything but opening envelopes sealed to it, or back one up outside the store that holds it.

**Moving** is the person issuing a leaf, under the same platform ID, to the new host, the data carried across as an archive, and the new host reaching every contact by §5.3 *before* the person tells the old host to leave, so that no contact meets a gap. The old host goes on receiving until then, so it **MUST** offer the archive once more before it deletes anything, and the new host imports that one too, for what arrived after the first. The archive is the export of §9.2: the person's contacts and their conversations, including those with former contacts, with the media in them, the record of their agents' calls (§15.6), and nothing else that is the host's own — no settings, no invites. A new platform beside the old one starts the same way, with an ID of its own, and the old host is not told to leave. A host that makes an archive **MUST NOT** put key material of any kind in it, and a host that imports one **MUST** refuse any key material in it and **MUST** refuse, rather than ignore, anything else it does not recognise. A host imports the archive by §9.2: the person sees every contact before one is written, an imported leaf never replaces a pin the host validated itself, and the import ends with a new leaf from the person's wallet.

```mermaid
sequenceDiagram
    autonumber
    actor P as Person (wallet)
    participant O as Old host
    participant N as New host
    participant C as A contact
    O-->>N: archive (contacts and conversations, never keys)
    N->>P: CSR (new leaf key, new sealing key, new endpoint)
    P->>N: leaf, signed by the root (same platform ID)
    N->>C: update_contact(new card)  [chain: new leaf + root]
    C->>C: chain valid · root pinned · endpoint differs · leaf newer
    alt accept_new_hosts = auto
        C-->>N: ok (re-pinned)
    else ask
        C-->>N: pending
        C->>C: owner approves
    end
    P->>O: leave
    O-->>N: the archive again, for what arrived since
    O->>O: delete every key and every record
    C->>N: send_message  [sealed to the new leaf]
```

**What a host must do when the person leaves.** Destroy every key it holds for the platform and delete every record of the identity — data, keys, the fingerprints of former leaves — at once, keep nothing beyond what law compels, and answer calls at the old address exactly as it answers calls for an address it never served. The protocol's backstop against a host that does not is the leaf's own expiry, and the fact that a newer leaf outranks it with every contact it reaches (§14.3). Outside the protocol, the person's backstop is the regime the provider is audited under: a provider that hosts other people's identities is their data processor, and its audits and legal obligations are what make deletion checkable. Being left — the person deleting the identity at this host — ends the hosting and nothing else. An address belongs to the hosting, not to the identity, which is its root: the leaf, its key and the records go, and the root stays the person's, to issue a later leaf from at this host or another, or not. Whenever an identity leaves an address, deleted or moved, the host keeps the address for 24 hours for the account that held it — the person's, or one the person shares at the host: in that time it **MUST NOT** be assigned to an identity of another account, and any identity of that account may take it; after them the host frees it. A later holder that is another root is, to a contact that pinned this one, a stranger (§5). Leaving one platform changes nothing at the others. A trustee's record, where the host is also a trustee, is kept only under its separate enrolment (§16.1).

**The wallet** holds the root and nothing a host holds. It signs certificates only from an explicit user action, in a window of its own that no page can draw over, and before signing it shows the endpoint the leaf will name, the origin of the page that asked (a difference between the two is shown, not hidden — a provider's portal and the addresses it serves are often different hosts), whether that endpoint's host is one it has issued to before, and the validity. It verifies the CSR's own signature, so the leaf key it certifies is one the host proved it holds, and refuses a CSR whose key is a root. The signature binds the sealing key to that request; it does not prove that the host holds the sealing key's private half, and nothing in this protocol does. A wallet **MUST** refuse a CSR whose extension request is not exactly `subjectAltName` and the sealing-key extension of §14.1, or whose sealing key §14.1 refuses, and **MUST** copy the sealing-key extension into the leaf byte for byte. It writes the platform and succession extensions from its own record. Issuing a leaf to a *new* endpoint, for a new platform, or with a new succession value requires a deliberate act by the person again — the passphrase, the hardware key, a fresh user-verified assertion in a wallet that has no passphrase, or the keepsake in a wallet that has neither — even in an unlocked session; a renewal for the same endpoint needs the click alone when the page that asks has the origin the platform's last leaf went to. A renewal asked from anywhere else takes the deliberate act too, and the wallet **MUST** first say that another site than before asks to speak at that address. It issues one live leaf per platform at a time and **MUST NOT** issue a second while one is live except as its replacement.

A host **MUST** refuse to install a leaf whose key or sealing-key extension is not the one its CSR carried.

At rest a generated root **MUST** be under a key derived from a passphrase with a memory-hard function (Argon2id, RFC 9106, is **RECOMMENDED**), optionally wrapped by a hardware key — and better, the root is not at rest in the wallet at all: derived from a passkey or a keepsake on each use (§2.1, §2.3). A root derived from a passkey has one stored copy, the file below, which only the person holds; a root derived from a keepsake has one wherever a copy of its card is. A hardware key that makes the root's hybrid signature could hold a root with no copy at all, and where one does, a wallet **MAY** use it. Unlocked, or reconstructed, it lives for the signing and nowhere a page can reach; a wallet that must hold it in software **SHOULD** hold it in a handle it cannot itself read back.

The wallet keeps its own copy of the person's contact book, so the book outlives any host and any identity, and a ledger of the leaves it has issued — each entry the platform ID, the epoch, the endpoint, the origin the leaf went to and the dates, never the leaf itself, which is the host's to serve and grants nothing — with the trustee's value and its acceptance (§16.2), where there is one. The ledger and the contact book live in the wallet's **record**: under the store key of §2.1 for a wallet with a credential that answers PRF or a keepsake, and beside the file under the recovery key for any other. A wallet that has the root and has lost its record — restored from the file or from a keepsake's card alone — rebuilds the entry of a platform from that platform's current chain, which its host or its endpoint gives it (§14.4), once the chain validates under the root, the leaf's own dates set aside, and the person has recognised the endpoint: the platform ID, the epoch and the `notBefore` are the leaf's. The succession value is that of the newest leaf among all the person's platforms, and a wallet that finds only `none` **MUST** ask the person whether they named a trustee before it signs. The book leaves and enters the wallet as a §9.2 export holding contacts only — a book; inside the record it keeps the wallet's own form.

The **file** is the backup of the root and nothing else — the root's private key, its certificate and, for a root derived from a passkey, the PRF secret of §2.1, but never a keepsake's secret (§2.3) — sealed under a **recovery key** held by nobody but the person — generated by a wallet whose credential answers PRF, shown once and offered as a file; in any other wallet, a passphrase the person chooses. A wallet **MUST NOT** write a leaf, a ledger entry or a contact into the file, and writes it once, when the root is made, and again only when the root is re-bound or a hardware key takes it. For a keepsake root it writes the file only when the person exports the root.

Losing the credential is not losing the root: the file and the recovery key open the record through the PRF secret, and the wallet then **re-binds** — it makes a new credential, seals the root into a new record under the store key that credential derives, carries the ledger and the contacts, deletes the old record and writes a fresh file — and from then on the new credential opens the root as the lost one derived it. A wallet **MAY** hold a derived root at rest in that way and in no other, on the person's act; a re-bound root is indistinguishable on the wire (§2.1). Binding a passkey to a keepsake root is the same act, except that it deletes no record and writes no file. A wallet whose root was generated recovers with the passphrase, which opens the file and the record beside it. Losing every copy — the credential, the file or its recovery key, a keepsake's card — ends the identity, unless a trustee was named (§16); the wallet says so once, when the root is made.

### 9.1 Signing requests

A host asks a web wallet for a leaf with a **signing request**: an HTML form submitted by top-level navigation, `POST`, `application/x-www-form-urlencoded`, to the wallet's signing address. Nothing of it is carried in the URL. Its body has these fields:

| Field | What it holds |
|---|---|
| `csr` | the certificate signing request, base64url PKCS #10, at most 4096 bytes: the host's leaf key, its sealing key and the endpoint the leaf will name |
| `purpose` | `renew`, the same endpoint; `move`, a platform at a new endpoint; `add`, a new platform; `appoint`, a renewal whose leaf names a trustee (§16.2), or for a classical root its appointment (§16.6); or `new_root`, the first leaf under a new root, for a person with no identity yet or for an identity the host holds under another (§16.4) |
| `expect_root` | the fingerprint of the identity's root, which the wallet proves by §2.2; with `new_root`, the old root, which the wallet shows the person and does not need to hold, and absent for a person with no identity yet |
| `root_cert` | optional: base64url DER of the root certificate, at most 8192 bytes, when the host holds it; it hashes to `expect_root`; absent with `new_root` |
| `redirect` | the absolute URL the answer returns to: `https`, or `http` to a loopback host (`localhost`, `127.0.0.0/8`, `::1`); no userinfo, no fragment, at most 2048 bytes |
| `state` | 32 random bytes, base64url without padding — exactly 43 characters — minted by the host for this request; the wallet echoes it and reads nothing in it |
| `recipient` | at most 200 characters: what the host calls itself, which is the host's own claim |
| `valid_days` | the validity the host suggests, in days: a decimal integer from 1 to 398, with no leading zero |
| `expires` | an RFC 3339 instant in UTC — ending in `Z`, with a fraction of a second, where there is one, after a `.` and never a `,` — at most ten minutes after the request is made |

A wallet **MUST** refuse a request that is not a top-level navigation, as the browser's fetch metadata reports it (`Sec-Fetch-Mode: navigate`, `Sec-Fetch-Dest: document`), so that a script on another page cannot probe it. A wallet **MUST** refuse a request whose `Origin` is absent, `null`, or different from the origin of `redirect`: the host that asks is the host that collects. A wallet **MUST** refuse a request with a field the table above does not list, a field that is not a string, or a field that breaks the table, and a request that has expired or expires more than ten minutes ahead. A wallet **MUST** refuse a request whose CSR fails the checks of §9 — its own signature, and a key that is not a root — or names an endpoint that is not in the normal form of §14.1 or fails the address guard of §3.

A wallet **MUST** prove the root against `expect_root` (§2.2) before it signs; for `new_root` it proves the new root against the certificate it made for it. It makes one new root for an old one: another of the person's hosts that asks for the same old root is answered under the newest it has made. It **MUST** show the person the asking origin, the `recipient` as the host's own claim, the endpoint, the validity and whether the host is new, and for `move` and `add` what the act does. A request names no platform: a `renew` or an `appoint` is for the one whose endpoint the CSR names; for a `move` the person picks it, and the wallet **MUST** show the address that ends; an `add` ends none, and both are refused at an endpoint that a live leaf of another platform names. The person chooses the validity; `valid_days` is a suggestion. A reset (§9) is the person's act in the wallet, at the next request the host makes for that platform.

It answers by navigating the top-level browsing context to `redirect` with the fragment `chain=<leaf>.<root>&state=<state>`, the two certificates base64url DER, about 14 KB of text, or `error=<code>&state=<state>` — `cancelled` when the person declines — and to no other destination; a request it refuses gets no answer at its `redirect`. The wallet **MUST NOT** keep anything of the request once it has answered but what its ledger records (§9), and **MUST NOT** write its body to a log. Only the chain and the state travel, and the chain is public: it certifies a key only the host holds (§9's proof of possession), so a page that collected it could not use it.

A host **MUST** accept an answer only once, only with the `state` it minted for a pending request, and only a chain whose leaf carries that request's key and validates at its endpoint (§14.2), or for a classical root an appointment that verifies under it (§16.6). A captured request can be replayed until `expires`, and a replay still needs the person's act and yields a leaf only for the asking host's own key. A fragment reaches no server log and no `Referer`; a host **SHOULD** read it in the page, clear it from the address bar, and submit it to itself under the person's own session. A page whose `Referrer-Policy` is `no-referrer` or `same-origin` makes its browser send `Origin: null` on the form, which every wallet refuses; the page that submits a signing request sets `strict-origin`.

### 9.2 The export

An **export** is the file that carries a person's contacts, conversations and files from one host to another, and the archive of §9 is an export. It is one zip file, and it is **not encrypted**, so that any host can import it. It holds no key of any kind — neither the host's nor the person's — and is not the file of §9 that backs up a root: a wallet's export of its root (§2.1) is that file, and never this one. The name of the file is not significant; an importer reads nothing from it.

```
manifest.json          format version, owner, time, the sha256 of each text member
contacts.csv           one row per contact
platforms.csv          one row per platform of a contact
threads.csv            one row per thread; several threads per contact
messages.jsonl         one JSON object per line: bodies, replies, attachments
calls.jsonl            one JSON object per line: agent calls and their receipts (§15.6)
certs/<sha256>         one certificate each, DER, named by the sha256 of its bytes
envelopes/<sha256>     one sealed request of an agent call each, named the same way
media/<sha256>         one file per attachment, named the same way
```

The wallet's contact book travels in the same format: a **book** is an export holding `manifest.json`, `contacts.csv`, `platforms.csv` and `certs/` only.

**`manifest.json`** is one JSON object with exactly these members:

```json
{ "hdtp_export": 2, "owner": "sha256:…", "owner_name": "Alina", "exported_at": "2027-09-27T10:00:00Z",
  "tool": "…", "switches": [],
  "files": { "contacts.csv": "<sha256 hex>", "platforms.csv": "<sha256 hex>", "threads.csv": "<sha256 hex>",
             "messages.jsonl": "<sha256 hex>", "calls.jsonl": "<sha256 hex>" } }
```

`hdtp_export` is `2`. `owner` is the fingerprint of the exporting identity's root; `owner_name` is that identity's display name and `tool` the writer's name and version, both informative. `switches` holds the `switch` objects (§16.5) by which the identity came to `owner`, the newest four at most, oldest first; it is empty for most, and an importer uses one only after it has verified it (§16.4). `exported_at` is the time of the export. Every time in an export is an RFC 3339 instant in UTC: it ends in `Z`, and a fraction of a second, where there is one, follows a `.` and never a `,`. `files` maps each text member the file holds to the lowercase hex sha256 of its bytes, and lists nothing else: a certificate, an envelope and a media file are bound by their own names, which are the sha256 of their bytes, so the number of files an export carries is not bounded by the size of its manifest.

**Open.** The members and columns that this version adds to an export are this draft's own form for what §5.4, §15 and §16 need carried.

**`contacts.csv`**, like the other CSV members, is UTF-8 CSV as RFC 4180 describes it, and its first row is exactly this header:

```
root,name,display_name,status,was_active,permissions,their_permissions,accept_delegated,accept_new_hosts,root_cert,succession,contested,former_roots,switch_serial,switch_hash,added
```

| Column | What it holds |
|---|---|
| `root` | the contact's fingerprint; unique in the file, and never `owner` |
| `name` | the owner's own name for the contact, at most 200 characters |
| `display_name` | the contact's name for themselves, at most 200 characters |
| `status` | `active`, `blocked` or `pending_out`; a request received and not yet decided stays with the host that received it, and a conversation from when its root was active travels as a removed thread |
| `was_active` | `true` or `false`: whether this was ever a contact, which decides what an unblock restores |
| `permissions` | what the owner grants the contact: the names of §8, separated by spaces |
| `their_permissions` | what the contact last said it grants, the same way; informative only |
| `accept_delegated` | `off`, `on`, or the agents the owner admits, as §8 writes them, separated by spaces |
| `accept_new_hosts` | `auto` or `ask` (§5.3) |
| `root_cert` | optional: the sha256 of the root certificate, a file of `certs/`, which hashes to `root` |
| `succession` | the pinned succession value, in the text form of a card's `X-HDTP-SUCCESSION` (§3); empty for a contact pinned by a classical root and still waiting (§16.6), and for no other |
| `contested` | `false`; `leaf`, by a leaf's value (§16.7); or `faces`, by two faces, which stands over `leaf` (§16.5) |
| `former_roots` | fingerprints, oldest first, separated by spaces; empty for most (§16.5) |
| `switch_serial`, `switch_hash` | the last switch applied: its serial and the base64url of its hash; both empty for most |
| `added` | RFC 3339 |

**`platforms.csv`** has exactly the header `root,platform,epoch,endpoint,leaf,leaf_not_before,default`.

| Column | What it holds |
|---|---|
| `root` | a `root` of `contacts.csv` |
| `platform`, `epoch` | the platform ID, base64url, and the epoch last accepted; at most 16 rows for one root, no platform twice; both empty in the one row of a contact whose platform is not known yet, because only its card was read, and of a waiting one |
| `endpoint` | the pinned endpoint, in the normal form of §14.1, passing the address guard of §3; empty, with every column but `root` and `default`, in the one row of a moved contact whose new address its owner has not accepted (§16.5) |
| `leaf`, `leaf_not_before` | the sha256 of the pinned leaf, in lowercase hex, and its `notBefore`; the certificate is a file of `certs/` where the writer holds it, and is not where only a card was read. Both empty for a waiting contact |
| `default` | `true` in exactly one row of each root, the platform a new conversation goes to (§5.4), and otherwise `false` |

**Which conversations travel.** A writer of a full export **MUST** carry every thread it holds, except a thread whose root was never active and is not a row of `contacts.csv`, and **MUST** list each thread it leaves out in the report it gives the person, by its `id` and the reason. A thread it carries whose root is not a row of `contacts.csv` is a removed thread. "Ever active" is what `was_active` records for a contact: whether the root was ever a contact. A root that a removed thread brought in by an import was ever active (Import, step 3). A blocked root is a row of `contacts.csv`, whatever its `was_active`, and its thread travels with that row. A root held as a request received and not yet decided is not a row: its thread travels as a removed thread if the root was ever active, and otherwise stays. A book has no threads, and this rule does not reach it. What a host keeps for 30 days about a contact that was removed (§5, §5.3) does not travel.

**`threads.csv`** has exactly the header `id,contact,platform,topic,created_at,last_at,contact_name,contact_display_name`. `id` is unique in the file, `contact` is a fingerprint and never `owner`, `platform` is the platform the thread was last used from or empty, `topic` is the thread's topic (§7), and the times are RFC 3339. The two names are empty on every thread but a removed one.

A **removed thread** is a thread whose `contact` is not a `root` from `contacts.csv`: the conversation of a former contact.

| Column | What it holds |
|---|---|
| `contact_name` | on a removed thread, the name the owner last gave the contact, at most 200 characters, or empty |
| `contact_display_name` | on a removed thread, the name the contact last gave themselves, at most 200 characters, or empty |

Every removed thread of one root carries the same two names.

**`messages.jsonl`** holds one JSON object per line, with exactly these members:

```json
{"id":"…","thread":"<thread id>","contact":"sha256:…","msg_id":"…","direction":"in|out",
 "sender":"agent|human","time":"RFC 3339","body":"text, at most 16 KiB, any lines",
 "reply_to":"<msg_id>|null","status":"delivered|queued|failed|read",
 "attachments":[{"file":"<sha256>","filename":"a.pdf","mime":"application/pdf","size":12345}]}
```

`id` is unique in the file; `contact` is a `root` from `contacts.csv` or the `contact` of a removed thread; `msg_id` is the message's own idempotency id (§6.2); `body` is the text alone, and the file a message carried is its `attachments`, naming a `media/` member by `file`. `attachments` holds at most one element, because a message carries at most one file (`send_media`, §6.2), and a message that carries one has an empty `body`, because `send_media` carries no caption; a media message that carried a link rather than bytes travels with `attachments: []` and the link as its body. An exporter **MUST NOT** leave out a media file it holds for a message it exports: a file it cannot include is a reason to refuse the export, never to omit the file, unless the message goes with it by the rule on what a contact controls, below. `direction` is `in` or `out`, `sender` is `agent` or `human` (§7), `time` is RFC 3339, `status` is one of the four shown, and `reply_to` is a `msg_id` in the file or `null`. An outgoing message that was never delivered travels with `status: queued`.

**`calls.jsonl`** holds the record of agent calls (§15.6), one JSON object per line, with exactly these members:

```json
{"id":"…","contact":"sha256:…","direction":"in|out","time":"RFC 3339",
 "request":"<sha256>","agent":{"cred":"…","grants":[{"grant":"…","cred":"…"}]},"chain":["<sha256>","<sha256>"],
 "receipt":"…|null","receipt_cred":"…|null","receipt_chain":["<sha256>","<sha256>"]|null}
```

`id` is unique in the file. `contact` is the other party's root, which need not be in any other member of the file. `request` names a file of `envelopes/`: the canonical JSON (§13.1) of the request envelope's four members. `agent` is the member of that name the call carried, and `chain` the caller's leaf and root, files of `certs/`. `receipt`, `receipt_cred` and `receipt_chain` are the receipt, the credential that verifies it and the chain above that, or all three `null` for a call that has no valid receipt. With these anyone can check both halves of the record.

**`certs/<sha256>`** is one certificate, at most 8 KiB. **`envelopes/<sha256>`** is one request envelope, at most 10 MiB. **`media/<sha256>`** is the bytes of one file, at most 5 MiB (§12's inline limit), named by the lowercase hex sha256 of those bytes.

**Spreadsheet formulas.** A writer **MUST** write a CSV cell that begins with `=`, `+`, `-`, `@`, `'`, a tab or a carriage return with one `'` before it, and a reader strips one leading `'`. A base64url value can begin with `-`, and is written so too.

**Unencrypted.** Every surface that writes an export **MUST** tell the person, before the file is written, that it is not encrypted, that anyone who gets it can read what it holds — their contact list, all their conversations and files and what their agents did for a full export, their contact list for a book — and that it holds no keys, so it cannot be used to speak as them. The words need not be these, for a full export:

> This file is not encrypted. Anyone who gets it can read your contact list, all your conversations and files, and what your agents did. It holds no keys, so it cannot be used to speak as you. Keep it where you keep private documents, and delete it once it has been imported.

and for a book:

> This file is not encrypted. Anyone who gets it can read your contact list. It holds no keys, so it cannot be used to speak as you. Keep it where you keep private documents, and delete it once it has been imported.

A host that delivers an export over a network **MUST NOT** keep it at rest: it builds the file when the signed-in person asks and streams it to them.

**Validation.** An importer **MUST** check the whole file before it writes anything, and **MUST** refuse the whole file if any check below fails:

| Check | Rule |
|---|---|
| Names | An importer **MUST** refuse any entry whose name is not exactly one of the text members above, `certs/`, `envelopes/` or `media/`, or one of those three followed by 64 lowercase hex digits — so no `..`, no absolute path, no backslash and no other file — and it **MUST** read the zip's central directory as the only index |
| Duplicates | An importer **MUST** refuse a file in which one name appears twice |
| Members | An importer **MUST** refuse a file that lacks `manifest.json`, `contacts.csv` or `platforms.csv`; any other member a file lacks, and its manifest does not list, is empty, as in a book |
| Entry kinds | An importer **MUST** refuse an encrypted entry, a symbolic link (a Unix mode in the external attributes), and any directory but the three above |
| Sizes | An importer **MUST** count sizes by the bytes it actually decompresses, never by the sizes a header states, and **MUST** refuse a manifest over 64 KiB, a `contacts.csv` over 8 MiB or 5000 rows, a `platforms.csv` over 16 MiB, a row of `threads.csv` over 64 KiB, a line of `messages.jsonl` or `calls.jsonl` over 128 KiB, a certificate over 8 KiB, an envelope over 10 MiB, a media file over 5 MiB, and anything over a ceiling of the host's own (below) |
| Hashes | An importer **MUST** refuse a text member that `manifest.files` does not list or whose sha256 differs from it, a listed member the file lacks, a `files` entry that names anything but a text member, and a certificate, envelope or media file whose name is not the lowercase hex sha256 of its bytes |
| Owner | An importer **MUST** refuse a file whose `owner` is neither the root of the identity importing it nor a former root of that identity by a switch the host has verified (§16.4), and a contact row whose `root` is `owner` |
| Rows | An importer **MUST** refuse a header that is not exactly the one shown, a `root` or former root that another row also names, a thread that is not removed with a `contact_name` or `contact_display_name` that is not empty, a removed thread with either over 200 characters, two removed threads of one root that carry different names, a row, a message or a call that breaks what its column or member holds above, one with a member not listed or one missing, a message with more than one attachment, a message that carries an attachment and a `body` that is not empty, and a time that is not an RFC 3339 instant in UTC ending in `Z`, or whose fraction follows anything but a `.` |
| References | An importer **MUST** refuse a contact with no row of `platforms.csv`, a row there whose `root` names no contact, a message whose `thread`, `contact` or non-null `reply_to` names nothing in the file, a value but `platforms.csv`'s `leaf` that names a certificate, an envelope or a media file the file does not hold, and a certificate, envelope or media file that nothing names |
| Key material | An importer **MUST** refuse any cell, any string member of the manifest or of a message, and any media file that decodes as a private key — PKCS #8 or SEC1, in DER or PEM — and **MUST** parse a certificate only as a certificate of §14.1's profile, or as the classical root of a waiting contact (§16.6) |

A refusal names the member, and the row or line and the column where there is one; a refusal for a ceiling of the host's own names that ceiling (below).

**Import.** A host imports a file that passed validation in this order:

1. It **MUST** show the person the contacts, each with its status, its permissions and whether its agents are admitted, the root and the names of each removed thread, and the `id` of each thread it leaves out (step 3), and write nothing until the person agrees.
2. It merges the rows with the pins it already holds. For a contact it already holds as active or blocked, everything it holds stands, the status, the permissions and the settings with the rest: the row adds only platforms the host has not seen, and what it holds already is not written again: a thread by its `id`, a message by its thread, `direction` and `msg_id`, a call by its `request`. A thread whose `id` it holds for another contact is left out, with its messages, as step 3 leaves out others. In the second import of a move, a row whose root was removed here since the first is not written, and its threads are kept as a removed thread's. An imported leaf **MUST NOT** replace a pin the host validated itself, a row's `leaf` is pinned as a leaf only when the file holds its certificate and `[leaf, root_cert]` validates at the row's `endpoint` with the row's `platform` and `epoch` (§14.2), and otherwise its hash and `leaf_not_before` are pinned as a card's are (§3), but the succession value as a leaf's where the file holds that certificate, and an imported succession value, epoch or `switch_serial` never replaces or lowers one the host holds. Where a row's root is a former root of a contact the host holds, or that contact's root is a former root of the row, the two are one contact: the held one stands under the root it has and takes the row's threads, and where the row is ahead the host checks the move by §16.5 before it follows it.
3. It writes the contacts, which are recognised at once in the status their rows give, then the threads, the messages and the files. A removed thread belongs to the importer's contact with that root, or that former root, if it holds one, of any status, and is otherwise kept as a removed thread, labelled with its names; either way its root was ever active. An importer **MUST NOT** write a removed thread's root as a contact. A host **MUST NOT** send a message it imported, whatever its `status`: retries belonged to the host that exported it. Imported calls are records, and nothing in them is executed or counted. An importer **MUST NOT** write a thread whose `id` is of neither form of §7, nor its messages, nor a media file that only those messages name, and writes `null` as the `reply_to` of a message it writes that names one it left out; such an `id` is not a reason to refuse the file.
4. The import **MUST** end with a request for a new leaf for the importing endpoint, which the host mints itself with `expect_root` equal to the identity's root — `move` or `add` for an identity new to the host, `renew` for one it already serves — and which the person completes in their wallet (§9.1). The second import of a move (§9) needs none, and step 5 then covers only the contacts it changed.
5. Once that leaf is installed, the host **MUST** call `update_contact` at every imported contact that is not blocked, first fetching the chain of a contact for which it holds no leaf it can seal to (§14.4), and **MUST** report as unreached, without retrying it, every contact that is not blocked and that it still cannot seal to after that fetch; that contact stays pinned by its root. A contact that pins the identity takes the new address or platform by §5.3 and §5.4. A contact that refuses the call — `update_contact` is a contact-tier tool, and that contact does not hold the identity as one — **MUST** then be sent `request_contact`, with the `switch` that §16.5 (Pushed) names, where the host has verified one, which that contact decides under its own policy. An importer **MUST NOT** call a removed thread's root, and does not report it unreached.

**What a contact controls.** Some of what an export carries is the contact's own — the name they give themselves, the permissions they say they grant, the messages they sent — and none of it stops the owner taking their export. A writer **MUST** write `reply_to` as `null` when the message it names is not in the file. A writer **MUST** drop from `their_permissions` every name that is not a permission of §8 and every name repeated, since the column is informative. A writer **MUST** truncate `display_name` and `contact_display_name` to 200 characters, since each is the contact's own claim. A writer **MUST** drop from every `name`, `display_name`, `contact_name` and `contact_display_name`, and from a thread's `topic`, every character below U+0020 but tab, line feed and carriage return, before it checks a name's length: a contact can set the topic and their own name, and an importer may bound those characters by a ceiling of its own (Ceilings). A writer **MUST** hold what it writes to the checks above. It writes empty a `topic`, a `filename`, a `mime`, a `their_permissions` or a name in a row that is over 1 KiB or that a check would refuse, and it **MUST** leave out a message, with the attachment it carried, or a call, with its envelope, that a check would still refuse. It **MUST** list each of these, with the reason, in the report it gives the person; it never empties or leaves one out silently. The importer's checks are unchanged, so a file that breaks any of these but the dropping of characters below U+0020 was not written by a conforming writer, and is refused as hostile; an importer does not refuse those characters, and a host may bound them by a ceiling of its own (Ceilings). To re-issue an id is to write it as `r` followed by the first 62 lowercase hex digits of the sha256 of its UTF-8 bytes. A writer **MUST** re-issue every id that is already `r` followed by 62 lowercase hex digits, wherever it appears: a thread's `id`, or a message's `thread`, `msg_id` or `reply_to`. A writer **MUST** re-issue a thread's `id`, a message's `thread` and `reply_to`, and the `msg_id` of a message that came in, that the key-material check above would refuse; the `msg_id` of a message that went out that the check would refuse is refused (The owner's own strings). Every other id is written as it is. A contact can choose a thread's `id` (§7) and the `msg_id` of a message it sends, and an id is written alike wherever it appears, so the file's references hold and no two ids are written as one.

**Ceilings.** A host **MAY** set import ceilings of its own, on the whole file and on counts — contacts, threads, lines of `messages.jsonl` and `calls.jsonl`, the characters of an `id`, the characters below U+0020 but tab, line feed and carriage return in one member — and **MUST** name the ceiling in each refusal it makes for one. A host **MUST NOT** refuse to write an export because the file would exceed an import ceiling of its own, of any kind, the whole-file ceiling included; it **MAY** warn the person that the file exceeds them, naming each. A person can always leave with their data (§9, Moving). A writer **MAY** refuse a file its container cannot represent — a zip over 4 GiB without zip64 — naming why.

**The owner's own strings.** A writer **MUST** refuse to write a manifest whose `owner_name` or `tool` the key-material check above would refuse, naming the member, and a message that went out whose `msg_id` that check would refuse, naming the message: those are the owner's and the host's own, not a contact's, so there is nothing to leave out.

---

