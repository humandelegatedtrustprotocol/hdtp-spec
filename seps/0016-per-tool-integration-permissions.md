# SEP-0016: Per-tool integration permissions

| | |
|---|---|
| Status | Accepted (by the owner, 2026-12-27) |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-13 |
| Target | 1.1 |

## Summary

§8 grants an integration to a contact as one switch, `integration.<slug>`, which gates every tool the
integration exposes. This SEP adds a narrower grant, `integration.<slug>.<tool>`, which gates one of
those tools, so an owner can let a contact check a shared drive's file list without letting them
delete files. `integration.<slug>` keeps its meaning. It is the first piece of milestone M1 of
SEP-0015 and needs no wire break.

## Motivation

An integration commonly exposes tools of very different weight: a project tracker's `list_issues`
and `delete_project` are the same switch today. An owner who wants a contact to use the first must
hand over the second, or refuse both. Issue #77 asks for per-tool grants; they are also the unit
delegation in 2.0 attenuates to (SEP-0015, principle 2), so landing them in 1.1 lets 2.0 build on a
permission model owners already use.

## Specification changes

In §8, the `integration.<name>` row becomes two rows:

| Permission | Gates | In "basic" preset |
|---|---|---|
| `integration.<slug>` | every tool that integration exposes, now and later | ✖ |
| `integration.<slug>.<tool>` | the one tool exposed as `<slug>_<tool>` | ✖ |

and this text follows the paragraph on tool names:

> `<tool>` in a per-tool permission is the tool's own name normalised exactly as in its exposed name
> (lowercased; every run of characters other than `a`–`z` and `0`–`9` replaced by one `_`; none at
> either end). A contact may call `<slug>_<tool>` when it holds `integration.<slug>` **or**
> `integration.<slug>.<tool>`; a host **MUST** list the tool in that contact's `tools/list` on the
> same condition. Per-tool grants sit outside preset bundles, as `integration.<slug>` does.
>
> When an integration starts exposing a tool it did not expose before, a host **MUST** withhold it
> from every contact that holds `integration.<slug>` until the owner confirms it, and **MUST** tell the
> owner which contacts would gain it, at the time it first appears, so the owner can confirm it or
> narrow those contacts to per-tool grants. Until then the tool is absent from those contacts'
> `tools/list` and a call to it is answered as for a tool the contact may not call. A contact holding
> only per-tool grants gains nothing.
>
> When an integration stops exposing a tool, its per-tool grants are inert: a host **MAY** keep
> them, and **MUST NOT** honour them for a different tool that later takes the same name unless the
> owner grants it again.

## Wire

No break on the live protocol. Permission names already travel as strings in `redeem_invite`'s
result and in `contact_accepted`, and a 1.0 peer treats a name it does not recognise as informative.

**The export is the one place a 1.0 host cannot follow.** §9.2 says `permissions` holds names of §8,
and a 1.0 importer refuses the whole file for a row that breaks its column; a writer also drops
non-§8 names from `their_permissions`, and an importer refuses a file that breaks that as hostile. A
book or archive holding a per-tool name is therefore refused whole by a 1.0 host, contacts and
conversations with it. So:

> A 1.1 writer **MUST** keep per-tool names in `permissions` and `their_permissions`. When the
> person exports for a host that speaks only 1.0, the writer **MUST** offer a **1.0 export** instead:
> it leaves every per-tool name out of both columns, never widens one to `integration.<slug>`, and
> leaves `integration.<slug>` out of `permissions` for every contact from whom a tool of that
> integration is withheld awaiting the owner's confirmation, since a 1.0 host would read that grant as
> holding the withheld tool. It **MUST** list for the person, before writing the file, each contact
> and the tools and grants that contact loses in it. A writer **MUST NOT** produce a 1.0 export silently, and **MUST NOT** call a file
> holding a per-tool name a 1.0 file.

A 1.0 export is a valid 1.0 file and imports anywhere; the contacts it narrows can be granted their
tools again on the new host. `X-HDTP-VERSION`, `v` and `hdtp_export` are unchanged, since a 1.1 file
differs only in the strings its permission columns may hold; the schema's permission strings gain a
pattern for the new form. Whether a 1.1 export should carry a marker that tells a 1.0 importer why it
refuses is an open question.

## Security

Narrows what an owner must grant; widens nothing. Withholding a newly exposed tool until the owner
confirms it closes the one way an existing grant would grow without the owner's act. A name collision across a tool's removal and a new tool is
refused by the rule above. §11 gains a sentence that per-tool grants limit what a contact may call,
not what the integration does once called: a tool that itself reaches further is the integration's
property.

## Alternatives

- **Change `integration.<slug>` to mean only the tools exposed when it was granted.** Safer by
  default, but silently changes what every existing grant means and needs a stored snapshot per
  grant. Left as an open question.
- **Wildcards** (`integration.<slug>.list_*`). More expressive, harder to reason about; not needed
  for the cases in issue #77.
- **Leave per-tool control to the host's local policy (Cedar).** Works on one host, but the grant
  would not travel in an export or show to the contact.

## Open questions

1. Should a 1.1 host, on a newly exposed tool, withhold it from `integration.<slug>` holders until
   the owner confirms, rather than only telling the owner? Answered: withhold, as the compiled 2.0
   draft also takes it, since SEP-0015 forbids a grant that widens silently.
2. Should `tools/list` let a contact see which grant a tool came from?
3. Should a 1.1 export carry a marker, such as a manifest field, so a 1.0 importer that refuses it can
   tell the person why? §9.2's manifest has exactly the members it lists, so the marker could only help
   hosts from 1.1 on.

## As the 2.0 draft takes it

The compiled 2.0 draft (branch `hdtp-2.0`, `docs/2.0-compile-notes.md`) takes this SEP as section 8. A newly exposed tool is also withheld from agent calls under a grant that names the integration; a tool whose exposed name is empty in either part, over 64 bytes or already taken is not exposed; an integration grant that an import brings opens nothing until the owner confirms its tools; the column `their_permissions` is gone; and the 1.0 export falls away, since nothing of 2.0 interoperates with 1.x (choice 1).

## Evidence

To come before release: vectors for tool-name normalisation of per-tool permissions, a 1.0 export accepted by a 1.0
importer and a 1.1 file it refuses, the writer's report of what a 1.0 export leaves out, and a gateway branch enforcing both forms. The gateway already
resolves `integration.<slug>` in one place (its contact presets), which is where the check lands.
