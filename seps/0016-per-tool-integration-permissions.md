# SEP-0016: Per-tool integration permissions

| | |
|---|---|
| Status | Draft |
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
> When an integration starts exposing a tool it did not expose before, every contact holding
> `integration.<slug>` gains it. A host **MUST** tell the owner which contacts gained a newly exposed
> tool that way, at the time it first appears, so the owner can narrow those contacts to per-tool
> grants. A contact holding only per-tool grants gains nothing.
>
> When an integration stops exposing a tool, its per-tool grants are inert: a host **MAY** keep
> them, and **MUST NOT** honour them for a different tool that later takes the same name unless the
> owner grants it again.

## Wire

No break. Permission names already travel as strings in `redeem_invite`'s result, in
`contact_accepted` and in the export's `permissions` and `their_permissions` (§9.2), and a 1.0 peer
treats a name it does not recognise as informative: the §9.2 writer drops non-§8 names from
`their_permissions`, and nothing else acts on them. A 1.0 host that imports an export holding
per-tool grants keeps them in `permissions` but, not knowing them, enforces none: the contact loses
those tools there until the owner grants `integration.<slug>` or the host is upgraded. A 1.1 writer
**MUST** keep per-tool names in `their_permissions`. `X-HDTP-VERSION`, `v` and `hdtp_export` are
unchanged; the schema's permission strings gain a pattern for the new form.

## Security

Narrows what an owner must grant; widens nothing. The new-tool notice closes the one way an existing
grant grows without the owner's act. A name collision across a tool's removal and a new tool is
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
   the owner confirms, rather than only telling the owner?
2. Should `tools/list` let a contact see which grant a tool came from?

## Evidence

To come before acceptance: vectors for tool-name normalisation of per-tool permissions, an export
round trip through a 1.0 reader, and a gateway branch enforcing both forms. The gateway already
resolves `integration.<slug>` in one place (its contact presets), which is where the check lands.
