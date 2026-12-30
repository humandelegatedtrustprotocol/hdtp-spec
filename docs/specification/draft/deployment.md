## 10. Deployment

```mermaid
flowchart TB
    subgraph SH["Self-hosted at home"]
        N1["Agent + MCP server<br/>on home machine<br/>leaf issued by the owner's wallet"]
    end
    subgraph TU["Reachability options"]
        T1["Port forward / static IP<br/>TLS ends at the host"]
        T2["TCP/TLS passthrough tunnel<br/>TLS ends at the host"]
        T3["Edge-terminating tunnel or proxy<br/>the edge sees ciphertext<br/>and metadata only (§13)"]
    end
    subgraph PF["Provider-hosted"]
        H1["Provider runs MCP servers,<br/>contact stores, invite pages<br/>under leaves its customers issued"]
    end
    N1 --> T1
    N1 --> T2
    N1 --> T3
```

**Self-hosting:** anything that makes the machine reachable over HTTPS serves — a forwarded port, a tunnel that routes TLS by its server name without decrypting it, or a tunnel or proxy that terminates TLS at its edge. Identity and confidentiality are the envelope's (§13), so an edge that terminates TLS sees ciphertext plus metadata and an unsealed `tools/list`, and can speak for nobody. The endpoint needs an ordinary web certificate for its name, on the host or at the edge. A machine that is not always on is not an HDTP host; a person whose machine is not always on is hosted by a provider (§9), beside their own machine or in its place.

**Provider mode:** the operator hosts each customer's MCP server (per-tenant paths or hostnames) and renders invite links/QRs. It holds one leaf per platform, issued by the customer's own root for the address the operator serves it at, and never the root: a customer who leaves issues a leaf to the next host, that host reaches every contact from its own address (§5.3), and the operator deletes what it held (§9). Every change of address — a custom domain, a rename, a move between the operator's environments — is a leaf the person signs and a new address at every contact (§5.3); an operator gates such changes behind that ceremony rather than performing them alone. A person arriving with nothing makes their first identity in the browser on the operator's sign-up page: the root is made there, the first leaf issued there, the root's backup file (§9) downloaded before anything else happens.

**Keys at a provider.** The leaf key signs key credentials about once a day for each purpose and agent and nothing on the path of a call (§14.6), so it can sit in a cloud or hardware key store at little cost. The process that serves requests holds the signing key and the sealing key. An edge in front of it holds a web certificate's key, which is no HDTP key.

**An ingress** — an HDTP host's front door on a VPS routing per-subdomain, either passing TLS through untouched or terminating public TLS and re-originating to the home machine over a link that authenticates both ends — is the self-hosted form of provider mode, and a provider is that ingress run for many tenants. Where it terminates, both legs are peer links and hold §2's transport rules.

---

