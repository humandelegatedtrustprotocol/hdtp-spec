## Appendix A: worked examples

The first example and the two at the end are JSON-RPC messages as they cross the wire. Every other call and answer is shown as it stands inside the envelope (§13.2): the plaintext's `method` and `params`, and the `result` sealed back. Certificates, credentials, signatures and envelope members are shortened with `…`. What MCP itself requires beside these (§6), such as a request's `_meta` and headers and a result's `resultType`, is left out here.

**Listing tools, as a guest.** A plain `tools/list` needs no envelope and always answers with the guest tier (§6). Every other call is sealed.

```json
{ "jsonrpc": "2.0", "id": 1, "method": "tools/list" }
```

```json
{ "jsonrpc": "2.0", "id": 1, "result": { "tools": [
    { "name": "redeem_invite", "inputSchema": { "type": "object" } },
    { "name": "request_contact", "inputSchema": { "type": "object" } },
    { "name": "sealed_call", "inputSchema": { "type": "object",
        "required": ["protected", "enc", "ct", "sig"],
        "properties": { "protected": { "type": "string" }, "enc": { "type": "string" },
                        "ct": { "type": "string" }, "sig": { "type": "string" } },
        "additionalProperties": false } } ] } }
```

**Redeeming an invite.** Bharat's agent redeems Alina's invite (§4, §5.1), in an envelope that carries Bharat's chain. The invite does not auto-accept, so the answer is `pending`, with Alina's signed card.

```json
{ "method": "tools/call", "params": {
    "name": "redeem_invite",
    "arguments": {
      "token": "3f9c2a7b51e04d8c9a6f0b2e7d1c4a85",
      "card": "BEGIN:VCARD\r\nVERSION:4.0\r\nFN:Bharat Mehta\r\nX-HDTP-VERSION:2\r\nX-HDTP-ROOT:sha256:…\r\nX-HDTP-ENDPOINT:https://bharat.example/mcp\r\nX-HDTP-LEAF:sha256:…\r\nX-HDTP-LEAF-NOT-BEFORE:2027-01-10T08:00:00Z\r\nX-HDTP-SUCCESSION:none\r\nEND:VCARD\r\n"
    } } }
```

```json
{ "content": [ { "type": "text",
    "text": "{\"status\":\"pending\",\"card\":\"BEGIN:VCARD\\r\\n…\\r\\nEND:VCARD\\r\\n\",\"card_sig\":\"hoqEtTzpoQOTFZ6x…\",\"card_cred\":\"eyJhbGciOi…\",\"chain\":[\"MIIUQD…\",\"MIIV0T…\"]}" } ] }
```

Before it pins anything, Bharat's agent validates the chain (§14.2), checks that the card names it, and verifies the credential and `card_sig` (§3).

**A message.** Alina's agent writes to Bharat's server; Bharat has granted `message.text` (§8).

```json
{ "method": "tools/call", "params": {
    "name": "send_message",
    "arguments": {
      "msg_id": "b2f6b7f0-3f0a-4d55-9f6e-2a1c9d4e8a11",
      "thread_id": "0f6e2c1a-7d4b-4f0e-9a51-3c2b8d9e4f10",
      "topic": "Coffee catch-up",
      "text": "Alina's assistant here. Alina would like 45 minutes with Bharat next week, mornings, Koregaon Park. What works?",
      "sender": "agent"
    } } }
```

```json
{ "content": [ { "type": "text",
    "text": "{\"thread_id\":\"0f6e2c1a-7d4b-4f0e-9a51-3c2b8d9e4f10\",\"status\":\"delivered\"}" } ] }
```

**A refusal.** Bharat has not granted `message.media`, so `send_media` is not in Alina's `tools/list`, and a call to it is refused (§6.2).

```json
{ "isError": true, "content": [ { "type": "text",
    "text": "{\"code\":\"permission_denied\"}" } ] }
```

**A spent budget.** The per-contact budget holds no call; one refills in 3 seconds (§12).

```json
{ "isError": true, "content": [ { "type": "text",
    "text": "{\"code\":\"rate_limited\",\"retry_after\":3}" } ] }
```

**The calendar example.** With `calendar.availability` and `calendar.book` granted (§6.2, §8), availability and a booking — the arguments, and then the text of each result:

```json
{ "name": "check_availability",
  "arguments": { "window": { "from": "2026-08-24T00:00:00+05:30", "to": "2026-08-29T23:59:59+05:30", "tz": "Asia/Kolkata" },
                 "duration_min": 45 } }
```

```json
{ "slots": [ { "start": "2026-08-25T10:00:00+05:30", "end": "2026-08-25T10:45:00+05:30", "tz": "Asia/Kolkata" } ] }
```

```json
{ "name": "book_slot",
  "arguments": { "msg_id": "5d0c7e21-9b4a-4f3e-8c1d-2a6b7e9f0c13",
                 "slot": { "start": "2026-08-25T10:00:00+05:30", "end": "2026-08-25T10:45:00+05:30", "tz": "Asia/Kolkata" },
                 "subject": "Coffee catch-up", "thread_id": "0f6e2c1a-7d4b-4f0e-9a51-3c2b8d9e4f10" } }
```

```json
{ "booking_id": "bk_91h2", "ics": "BEGIN:VCALENDAR\r\n…\r\nEND:VCALENDAR\r\n" }
```

**The envelope around it.** The message above as it crosses the wire (§13). The arguments of `sealed_call` are the envelope's four members:

```json
{ "jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {
    "name": "sealed_call",
    "arguments": { "protected": "eyJjdHkiOiJhcHBsaWNhdGlv…", "enc": "BDtCX1LmUSqSnb_0…",
                   "ct": "kCRX1NHxkygGve7H…", "sig": "FALrKT-0zNjr4vwA…" } } }
```

`protected` decodes to the header, and `ct` opens to the plaintext. Bharat already holds Alina's leaf, so it is named by fingerprint, beside the credential of the key that made `sig`:

```json
{"cty":"application/hdtp-call+json","exp":1799301400,"kid":"sha256:zCJ2MAykJsOSW0BAAOFRDSisojCaqSSnI_A7-XQtOXE","msg_id":"6d2f…","suite":"HDTP-SEAL-XWING","ts":1799300800,"v":2}
```

```json
{"method":"tools/call","params":{"name":"send_message","arguments":{"msg_id":"b2f6b7f0-…","text":"…"}},"leaf":"sha256:…","cred":"eyJhbGciOi…"}
```

The credential's claims (§14.6):

```json
{"epoch":0,"exp":1799366400,"jti":"mX3v…","key":{"crv":"Ed25519","kty":"OKP","x":"11qY…"},"nbf":1799280000,"platform":"q83vEjRWeJCrze8SNFZ4kA","purpose":"sign","root":"sha256:…"}
```

The answer is a tool result whose text is an envelope of the same four members, sealed back to Alina's sealing key; it opens to `{"result": …, "leaf": "sha256:…", "cred": "…"}`.

**An agent's call.** Alina's agent books at Bharat's server under a grant (§15). `sig` is the agent's, and `agent` stands where `cred` stood:

```json
{"method":"tools/call","params":{"name":"book_slot","arguments":{"msg_id":"5d0c7e21-…","slot":{…},"subject":"Coffee catch-up"}},"leaf":"sha256:…","agent":{"cred":"eyJhbGciOi…","grants":[{"grant":"eyJhbGciOi…","cred":"eyJhbGciOi…"}]}}
```

The grant's claims, and those of the receipt that comes back beside the result:

```json
{"agent":"Zm9v…","aud":["sha256:…"],"cnst":{"calls":5},"depth":0,"epoch":0,"exp":1799304400,"iss":"NzbL…","jti":"c0pR…","nbf":1799300800,"perm":["calendar.availability","calendar.book"],"platform":"q83vEjRWeJCrze8SNFZ4kA","root":"sha256:…","sub":"0ZcO…"}
```

```json
{"caller":{"agent":"Zm9v…","platform":"q83vEjRWeJCrze8SNFZ4kA","root":"sha256:…"},"decision":"permit","epoch":0,"grant":"c0pR…","iat":1799300802,"jti":"h7Qe…","out":"Vn3s…","platform":"Kx1p…","req":"pZGm…","root":"sha256:…","tool":"book_slot"}
```

**A renewed key.** An envelope sealed to a key the host has since replaced is answered in plaintext with the current chain (§14.4); the caller validates it against its pin and seals again.

```json
{ "jsonrpc": "2.0", "id": 11, "result": { "isError": true, "content": [ { "type": "text",
    "text": "{\"code\":\"certificate_renewed\",\"data\":{\"chain\":[\"MIIUQD…\",\"MIIV0T…\"]}}" } ] } }
```
