# SEP-0017: A passkey without PRF still makes a wallet

| | |
|---|---|
| Status | Draft |
| Author | Sumit Agrawal <security@hdtp.io> |
| Created | 2026-12-13 |
| Target | 1.1 |

## Summary

§2.1 says a wallet that can use a WebAuthn credential **MUST** derive the root from it, which needs the
authenticator to answer the `prf` extension. Many authenticators and platform providers in use today
do not, so a browser wallet on those devices has no conforming way to make an identity. This SEP
keeps derivation as the preferred path and adds the fallback: when the authenticator returns no PRF
output, the wallet generates the root and keeps it at rest exactly as §9 already says for a wallet
that cannot use WebAuthn, under a passphrase and a memory-hard function. Nothing on the wire changes.
It is part of milestone M1 of SEP-0015.

## Motivation

Issue #77 asks that PRF be optional. Today a person whose passkey provider lacks PRF is told, in
effect, to use a different device or a command-line wallet. The protocol already has a conforming
generated root (§2, §9), and a derived root is indistinguishable from it on the wire (§2.1), so the
requirement protects nothing a verifier can see; it only decides how the person's own copy is kept.

## Specification changes

§2.1's first paragraph becomes:

> A wallet that can use a WebAuthn credential whose authenticator answers the `prf` extension
> **MUST** derive the root's private key from it rather than generate and store it. A wallet that
> cannot (a command-line tool, or a browser whose authenticator returns no PRF output for the
> credential) generates the key and keeps it as §9 says. A wallet **MUST** decide which path to take
> from the authenticator's actual answer at registration, not from the platform's advertised
> support, and **MUST** tell the person which path it took and what it means for their copies.

and this follows the three properties:

> **A root made one way stays that way.** A wallet **MUST NOT** switch an existing identity between
> a derived and a generated root: a later PRF answer from the same credential yields a different
> key, which is a different identity. A person whose provider gains PRF later keeps their generated
> root, or makes a new identity.

§9 is unchanged in substance; its sentence on the root at rest gains a pointer to §2.1's fallback, and
§14.5's root row gains: "for a root generated because the passkey had no PRF, the wallet record
itself is a copy, as for any generated root".

## Wire

None. A generated root is a self-signed X.509 root validated by §14.2 like any other.
`X-HDTP-VERSION`, `v` and `hdtp_export` are unchanged.

## Security

The fallback is no weaker than the generated root 1.0 already allows; it is weaker than a derived
root in one way, which the wallet must say: the wallet record now holds the root, so stealing the
record and the passphrase is enough, where with a derived root it also needed the credential. The
passphrase step **MUST** use the memory-hard derivation §9 requires (Argon2id is the expected
choice), and a hardware wrap remains optional. A wallet **MUST NOT** silently fall back: a PRF
failure caused by the wrong credential or a cancelled prompt is not the same as an authenticator
without PRF, and only the second takes the fallback.

## Alternatives

- **Keep the MUST.** Leaves people on common devices with no browser wallet.
- **Derive from something else the passkey offers** (a signature over a fixed challenge, or the
  `largeBlob` extension). Signatures are not deterministic for every algorithm, and `largeBlob` is
  storage, not derivation; both bring their own support gaps.
- **A root from a keepsake** (SEP-0013, a draft): a root derived from a written secret, which
  reproduces the same identity in any wallet. It answers a different need, a root the person can
  rebuild from paper, and the two can stand side by side: this SEP is the smaller change, for a
  wallet that offers neither PRF nor a keepsake.
- **Wrap the generated root with the passkey's PRF later, when available.** Possible as a wallet
  feature without changing the identity, and left to wallets.

## Open questions

1. Should the wallet record say which path made the root, so a wallet on another device can explain
   it? It never reaches the wire either way.

## Evidence

To come before acceptance: a wallet branch that registers against an authenticator without PRF and
completes §2.2's proof; the existing Appendix B vectors are unaffected.
