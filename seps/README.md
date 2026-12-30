# Specification Enhancement Proposals (SEPs)

A SEP proposes a change to what an implementation of HDTP must do: a new tool, a new or changed
rule, a change on the wire. It is where the reasoning is written down before the text changes, so
that the specification never carries a requirement nobody argued for. A correction that changes
no requirement does not need one; `GOVERNANCE.md` says which changes are which.

## Writing one

1. Copy `TEMPLATE.md` to `seps/NNNN-short-title.md`, where `NNNN` is the next free number, four
   digits.
2. Fill in every section. "Specification changes" names each section of the draft it targets
   (`docs/specification/draft/`, or `docs/specification/draft-1/` for 1.x) that the SEP touches and each MUST it adds, changes or removes. "Wire" says whether a version that
   implements the SEP still interoperates with one that does not, and if not, which version number
   moves.
3. Open a pull request with the SEP alone, status `Draft`.

## Statuses

| Status | Meaning |
|---|---|
| `Draft` | Open for discussion in its pull request. The author may change anything. |
| `In review` | The author asks for a decision; the text stops changing except to answer review. |
| `Accepted` | The maintainers merged it. It may now be written into the draft it targets. |
| `Rejected` | The maintainers declined it; the SEP is merged with this status and its reasons, so the question has an answer on record. |
| `Withdrawn` | The author stopped it. Merged like a rejection, with the reason. |
| `Final` | Its text is in a released version. The SEP names that version. |

## From SEP to text

An accepted SEP becomes text by a second pull request, against the draft it targets, that
also:

- adds the `CHANGES.md` lines it will carry when the draft is released;
- regenerates the vectors (`npm run vectors`) if it touched the wire, and the schema
  (`npm run schema`) if hdtp-identity's contract changed with it;
- names the SEP in its description.

When the draft is released, as the next Z of its X.Y or as a new `docs/specification/<X.Y>/`, every
SEP it carries moves to `Final`, naming that version.

## Index

| SEP | Title | Status |
|---|---|---|
| [0001](0001-reading-a-pasted-card.md) | Reading a card whose folding was damaged in transit | Final; in 1.0.0 |
| [0002](0002-an-address-belongs-to-the-hosting.md) | An address belongs to the hosting | Final; in 1.0.1 |
| [0003](0003-the-pending-tier-and-the-account-that-keeps-an-address.md) | The pending tier's refusal, and the account that keeps a left address | Final; in 1.0.1 |
| [0004](0004-a-removed-contacts-conversation-travels.md) | A removed contact's conversation travels in the export | Accepted |
| [0005](0005-a-closed-envelope.md) | A closed envelope | Accepted |
| [0006](0006-two-forms-of-a-thread-id.md) | Two forms of a `thread_id` | Accepted |
| [0007](0007-a-sealing-key-of-its-own.md) | A sealing key of its own | Accepted |
| [0008](0008-the-current-chain-for-whoever-names-the-root.md) | The current chain for whoever names the root | Accepted |
| [0009](0009-the-card-as-a-pointer.md) | The card as a pointer | Accepted |
| [0010](0010-a-root-names-its-successor.md) | A root names its successor | Withdrawn |
| [0011](0011-the-transport.md) | The transport | Accepted |
| [0013](0013-a-root-from-a-keepsake.md) | A root from a keepsake | Accepted |
| [0014](0014-a-trustee-may-move-an-identity-to-a-new-root.md) | A trustee may move an identity to a new root | Accepted |
| [0015](0015-hdtp-2-a-delegated-authority-layer.md) | HDTP 2.0, a delegated-authority layer for agents | Accepted |
| [0016](0016-per-tool-integration-permissions.md) | Per-tool integration permissions | Accepted |
| [0017](0017-passkey-prf-optional.md) | A passkey without PRF still makes a wallet | Accepted |
| [0018](0018-platforms-and-purpose-keys.md) | Platforms, and a key for each purpose | Accepted |
| [0019](0019-delegation-grants-and-signed-receipts.md) | Delegation grants, and a signed receipt for every agent call | Accepted |
| [0020](0020-a-hybrid-root-and-the-move-to-it.md) | A hybrid root, and the one-time move to it | Accepted |
