## 5. Adding contacts

Contacts are always mutual and always human-approved (an invite's `auto_accept` is the issuer *pre-approving* at share time). Contact state on each side:

```mermaid
stateDiagram-v2
    [*] --> none
    none --> pending_out : I redeemed an invite /<br/>sent a request
    none --> pending_in : someone requested me
    pending_in --> active : I approve
    pending_in --> blocked : I reject
    pending_in --> none : request expires
    pending_out --> active : they approve<br/>(contact_accepted call)
    pending_out --> none : rejected<br/>(contact_rejected call)
    pending_out --> none : expired
    active --> blocked : I block
    blocked --> active : I unblock<br/>a former contact
    blocked --> none : I unblock<br/>anyone else
    active --> none : remove_contact<br/>(either side)
```

A request waiting in `pending_in` or `pending_out` expires after a lifetime the host sets — for example, 30 days — and its row returns to `none`.

### 5.1 Invite flow (QR / link)

```mermaid
sequenceDiagram
    autonumber
    actor A as Alina (human)
    participant AS as Alina's MCP server
    actor B as Bharat (human)
    participant BA as Bharat's agent

    A->>A: create invite (expiry, uses, preset)
    A-->>B: QR / link via any channel
    B->>BA: scan QR
    BA->>AS: redeem_invite(token, card_B)  [sealed · B's chain]
    Note over AS: chain valid (§14.2)? card_B names the chain (§3)?<br/>token valid? not expired / revoked / uses left?
    alt auto_accept invite
        AS-->>BA: pending + card_A  [sealed · A's chain]
        AS->>BA: contact_accepted, at once, with card_A
        Note over BA: validate chain_A · card_A names it · pin A's root, endpoint and leaf · save vCard to phone book
    else manual approval
        AS-->>BA: pending + card_A  [sealed · A's chain]
        AS->>A: notify: contact request (Bharat, via "Pune conference" invite)
        A->>AS: approve
        AS->>BA: contact_accepted(card_A)  [sealed · A's chain]
        Note over BA: caller's root = pinned root · endpoint = pinned endpoint
    end
    Note over AS,BA: both sides active · both phone books updated
```

No further exchange is needed: **B proved who B is** in step 4, by the signature on the sealed `redeem_invite` (§13) under a chain the submitted card names — and **A's chain reached B signed, over the endpoint A personally handed out** in the QR.

### 5.2 Manual flow (vCard shared over existing channels)

```mermaid
sequenceDiagram
    autonumber
    actor A as Alina (human)
    actor B as Bharat (human)
    participant BA as Bharat's agent
    participant AS as Alina's MCP server

    A-->>B: vCard via WhatsApp / email / AirDrop / contact QR
    B->>BA: opens the card
    BA->>B: "This contact has an HDTP agent - connect?"
    B->>BA: yes
    Note over BA: fetch A's chain from the card's endpoint (§14.4)<br/>and judge it against the card (§3)
    BA->>AS: request_contact(card_B, note)  [sealed · B's chain]
    AS-->>BA: pending
    AS->>A: notify: request from Bharat (unsolicited - always manual)
    A->>AS: approve + choose permission preset
    AS->>BA: contact_accepted(card_A)  [sealed · A's chain]
    Note over BA: caller's root = the root the vCard B already holds names<br/>endpoint = the card's
```

The vCard B received out-of-band is the trust anchor: the `contact_accepted` caller is accepted only with a chain that validates to the root the card names, at the endpoint it names. Trust in the card equals trust in the channel that carried it — which is the same trust people already place in a shared phone number.

**What "pin" means.** In both flows the thing pinned is the **root fingerprint**, its succession value (§14.1), and for the platform met the **endpoint** and the latest leaf seen (§3, §14.3). Every later call is validated to that root and checked against that entry.

**Rejection:** declining a request is a demotion, not a deletion. The requester's row moves to `blocked`, so a rejected stranger cannot simply knock again — their next `request_contact` receives the same `{"status": "pending"}` any stranger gets, while nothing is recorded and the owner is never bothered: blocked **MUST** be indistinguishable from never-met (§12). The rejecting side **MAY** tell the peer by calling the pending-tier `contact_rejected` tool (§6.2), the mirror of `contact_accepted`; the default is silence. A requester that receives `contact_rejected` returns its own `pending_out` row to `none` and tells its owner; the host does not ask again by itself.

**Two people who ask at once.** A host that asks someone who is not yet a contact records `pending_out` before the call leaves, and asking a person whose own request waits here approves that request instead. A `request_contact` or `redeem_invite` from a root I hold as `pending_out` is that person's yes: the contact becomes active, as `contact_accepted` would have made it. From a root that is already active — a person whose new host has lost the book — it changes nothing. Both are answered `accepted` (§6.2), unless the address waits for the owner (§5.3).

**Removal / blocking:** `remove_contact` notifies the peer and deletes the pin on both sides, with every platform it holds (effective locally regardless — enforcement is "your root is no longer in my list"). Blocking is local-only: the contact silently drops to guest tier; no notification is sent. A host whose call to an active contact, sent with its chain, is refused `envelope_invalid` or `blocked_or_unknown` in a sealed result is probably no longer known there — removed, blocked, forgotten, or approved after the request had expired — though a wrong clock looks the same. It **SHOULD** tell its owner, who can ask again by `request_contact`.

**An address that belongs to someone.** A stranger whose leaf names an endpoint the receiver has pinned for another root, or had pinned for another root within the last 30 days, is never auto-accepted — an invite's `auto_accept` does not apply — and is shown to the owner beside the name of the contact who holds or held that address. The honest case exists: a person who lost their root starts a new identity at the same address, and their contacts must see that it is a new identity. The dishonest one is a former provider re-using an address it was asked to vacate, wearing the departed person's name.

### 5.3 A contact at a new address

When a person moves a platform to another host, the new host holds a fresh leaf naming its own endpoint, under the same platform ID (§9), and a copy of the person's contact book, and nothing of the old host's keys. It reaches each contact from the new address by calling `update_contact` with the new card, in an envelope carrying the new chain. The receiver validates the chain to the root it has pinned — so this is provably the same person — and finds, for that platform, an endpoint different from the one it pinned and a leaf newer than the one it holds. What happens next is the owner's setting, **`accept_new_hosts`**:

- `auto`, the default: the platform's endpoint and leaf are replaced, the call answers `ok`, and the next message flows to the new address; the change is recorded in the owner's audit and shown to the owner as an event — "Alina now writes from a new address" — because a stolen root re-homes contacts in exactly this way, and a person who is told can ask. The default is `auto` because the root's signature on the new leaf is the person's own authorisation of the new host, and asking their contact to confirm what they already signed adds a human step to a question the cryptography has settled.
- `ask`: the call answers `{"status": "pending"}`, as a `request_contact` or `redeem_invite` from there does; the request appears beside contact requests, naming the contact, the old address and the new one; until the owner decides, every other call from the new address answers `pending_approval`, and the older leaf is finished all the same (§14.3): its calls are answered as a superseded leaf's, nothing is sealed to it, and the host keeps the owner's messages to that platform until the owner decides, reporting them as failed on a refusal. Approving re-pins as `auto` would have, and completes the call that waited: a `contact_accepted` takes effect, and a `request_contact` or `redeem_invite` is answered by calling `contact_accepted` at the new address; rejecting pins nothing: the receiver keeps the refused leaf and answers it from then on as a superseded one (§14.3), and only a later leaf asks again.

**After a removal.** A host that is being left, and still holds a valid leaf, could call `remove_contact` at every contact before the new host arrives, and the person would find their contacts gone. A receiver therefore **MUST** keep, for 30 days after a `remove_contact`, the removed root with its succession value and former roots, its entry for each platform (§14.3), and which leaf removed it; inside that window a superseded leaf stays superseded, and any other chain from that root but the removing leaf's is handled as a new address under `ask`, whatever the setting says, since a host that removed a contact and a host that returns cannot both have been the person's wish. A person who removes a contact and returns meets the same question. A root approved after a removal comes back as a new contact, with a preset the owner chooses then.

The rule applies to a root held as active or `pending_out` — a peer may move between my request and their `contact_accepted`: under `auto` the endpoint is re-pinned and the call proceeds in the tier its state earns; under `ask` it waits as above. A requester whose request still waits (`pending_in`) is answered as a guest (§13.3), and its later leaf and address replace the ones it asked with, since the owner has not decided yet.

Either way the old host's leaf — still within its validity, and still in the old host's hands unless it has done what §9 requires — is now *older* than the one pinned, or waiting for the owner, for that platform, so a call from the old address proves nothing (§14.3). A contact the new host could not reach — asleep for the whole validity of the old leaf, or absent from the contact book — needs the card again over a human channel: the person re-shares it, or publishes the QR where people find them, and the next exchange carries the current leaf.

### 5.4 A contact on another platform

A leaf under a pinned root whose platform ID the receiver has not seen is a **new platform** of that identity (§9), not a move: the platforms it already holds stand. The receiver handles it as §5.3 handles a new address, under the same `accept_new_hosts`, with the same rule after a removal, and shows it to the owner as an event of its own — "Alina is now also hosted at …" — never merged with a move. The new platform introduces itself as a moved one does, by `update_contact` with its card.

A contact is one identity whatever number of platforms it has: one row, one permission profile, one `accept_new_hosts`. `remove_contact` from any platform ends the contact with all of them, and blocking blocks all.

**Where a call goes.** A message in an existing thread goes to the platform that thread was last used from. A new conversation goes to the contact's **default platform**: the first one pinned, until the owner chooses another. While a platform's leaf is within its dates, a host **MUST NOT** send that platform's messages to another without its owner's word, even when it cannot be reached: a second host is a second party the person chose for a reason of their own. Once the leaf has expired, the default passes to the platform last heard from, and the owner is told.

**Open.** The routing rule above is this draft's proposal: the default could instead be the platform the person marks as primary on their own side. Nothing tells a contact at once that a person has left one of several platforms; its leaf running out does.

---

