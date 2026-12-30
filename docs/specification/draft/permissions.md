## 8. Permissions

Per-contact switchboard, controlled by the owner, enforced at the owner's server on every call — changes apply instantly, no wire protocol needed (flip a switch → the tool disappears from that caller's `tools/list` and calls return `permission_denied`).

| Permission | Gates | In "basic" preset |
|---|---|---|
| `message.text` | `send_message` | ✔ |
| `message.media` | `send_media` | ✖ |
| `status.view` | `get_status` (status visibility) | ✖ |
| `calendar.availability` | `check_availability` (the calendar example, §6.2) | ✖ |
| `calendar.book` | `book_slot`, `cancel_booking` (the calendar example, §6.2) | ✖ |
| `integration.<slug>` | every tool that integration exposes | ✖ |
| `integration.<slug>.<tool>` | the one tool exposed as `<slug>_<tool>` | ✖ |

An integration's tools appear in a contact's `tools/list` under the name `<slug>_<tool>`: the integration's slug and the tool's own name joined by `_`, lowercased, with every run of characters other than `a`–`z` and `0`–`9` replaced by one `_` and none left at either end. `<slug>` and `<tool>` in a permission are written in that same form. A host **MUST NOT** expose a tool whose slug or own name leaves nothing, whose exposed name is longer than §12 allows, or whose exposed name is a core tool's or another exposed tool's: its owner renames it first. A contact may call `<slug>_<tool>` when it holds `integration.<slug>` **or** `integration.<slug>.<tool>`, and a host **MUST** list the tool in that contact's `tools/list` on the same condition. Integration grants of both forms sit outside preset bundles in both directions — no bundle names them, so applying a preset never grants one and never revokes one; they are always an explicit per-contact decision.

**No silent widening.** When an integration starts exposing a tool it did not expose before, a host **MUST** withhold that tool from every contact holding `integration.<slug>`, and from every agent call under a grant that names it (§15), until the owner confirms it for them, and **MUST** tell the owner, when the tool first appears, which contacts would gain it. A contact holding only per-tool grants gains nothing. When an integration stops exposing a tool, its per-tool grants are inert: a host **MAY** keep them, and **MUST NOT** honour them for a different tool that later takes the same name unless the owner grants it again. An integration grant of either form that an import brings (§9.2) opens nothing until the owner confirms, for that contact, the tools it would open at this host.

Presets are owner-editable bundles assigned at approval time and adjustable per contact afterwards; four are defined as defaults:

| Preset | Grants |
|---|---|
| `basic` | `message.text` |
| `work` | `message.text` · `calendar.availability` · `calendar.book` |
| `friend` | `message.text` · `message.media` · `status.view` · `calendar.availability` · `calendar.book` |
| `family` | the same bundle as `friend` — the distinction is the owner's to draw, not the protocol's |

A preset is a label for a bundle, not a lock: hand-toggle one switch and the grant is bespoke. Beyond visibility, the owner's agent applies its own policy on top (auto-reply vs. surface-to-human, auto-book windows, quiet hours) — that is local behavior, not protocol. A limit on what a tool's arguments may hold — an amount, a hotel, a list of recipients — is such a policy.

**A contact's agents.** The profile above says what a contact may do. Whether the contact's *agents* may do it under a grant (§15) is a separate setting per contact, **`accept_delegated`**: `off`, the default; `on`; or a list of agents the owner has seen, each as its platform ID and its `agent` value joined by `.`, since each platform assigns its own. What an agent call may then use is never more than the contact itself may.

```mermaid
flowchart LR
    subgraph B["B's server - per-contact profiles"]
        P1["Alina: text+media+availability+book"]
        P2["Vendor X: text only"]
        P3["Unknown callers: guest tier"]
    end
    A1["Alina's host"] -->|"tools/list shows 9 tools"| B
    A2["Vendor X's host"] -->|"tools/list shows 5 tools"| B
    A3["Stranger"] -->|"tools/list shows 3 guest tools"| B
```

Each list holds `sealed_call` (§6.2). Alina's profile grants five tools, and every contact also sees `update_contact`, `remove_contact` and `get_card`; Vendor X's grants `send_message`; a stranger sees `redeem_invite` and `request_contact`.

---

