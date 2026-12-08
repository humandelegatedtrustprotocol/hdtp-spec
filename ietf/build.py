#!/usr/bin/env python3
"""Render the reviewed HDTP 1.0.1 sources into a standalone RFCXML v3 draft."""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
RELEASE = "628ca3240697c1a49612143a8cd424beb347b8db"
PREFIX = "docs/specification/1.0"
DRAFT = "draft-agrawal-hdtp-00"
FILES = """architecture identity contact-cards invites adding-contacts mcp-server
messaging permissions hosting deployment security errors-limits-conformance
sealed-envelopes certificates appendix-a-examples appendix-b-test-vectors""".split()
LINK = f"https://github.com/humandelegatedtrustprotocol/hdtp-spec/blob/{RELEASE}/"
# BCP 14 is boilerplate. Other citations are resolved to these reference anchors.
RFC = re.compile(r"\bRFC[ \u00a0-]?([0-9]{4})\b")
SEC = re.compile(r"§\s*([0-9]+(?:\.[0-9]+)*)[a-z]?")
APX = re.compile(r"\bAppendix ([AB])\b")


def source(file):
    return subprocess.check_output(["git", "show", f"{RELEASE}:{file}"], cwd=REPO)


def blocks(short):
    return json.loads(subprocess.check_output(
        ["pandoc", "-f", "gfm", "-t", "json"],
        input=source(f"{PREFIX}/{short}.md")))["blocks"]


def elt(parent, tag, body_text=None, **attrs):
    child = ET.SubElement(parent, tag, attrs)
    child.text = body_text
    return child


def append(parent, text):
    if len(parent):
        parent[-1].tail = (parent[-1].tail or "") + text
    else:
        parent.text = (parent.text or "") + text


def plain(items):
    result = []
    for item in items:
        kind, val = item["t"], item.get("c")
        if kind == "Str":
            result.append(val)
        elif kind in ("Space", "SoftBreak", "LineBreak"):
            result.append(" ")
        elif kind == "Code":
            result.append(val[1])
        elif kind in ("Strong", "Emph"):
            result.append(plain(val))
        elif kind == "Link":
            result.append(plain(val[1]))
        else:
            raise ValueError(f"Unsupported title token: {kind}")
    return "".join(result)


def inlines(node, items):
    # Group textual runs so references such as "RFC 5280" also resolve.
    pending = ""
    def flush():
        nonlocal pending
        pattern = re.compile(f"({SEC.pattern})|({RFC.pattern})|({APX.pattern})")
        last = 0
        for m in pattern.finditer(pending):
            append(node, pending[last:m.start()])
            tok = m[0]
            sec, ref, apx = SEC.fullmatch(tok), RFC.fullmatch(tok), APX.fullmatch(tok)
            dest = ("s-" + sec[1].replace(".", "-") if sec else
                    "RFC" + ref[1] if ref else "appendix-" + apx[1].lower())
            if sec or apx:
                elt(node, "xref", tok, target=dest, format="none")
            else:
                elt(node, "xref", target=dest)
            last = m.end()
        append(node, pending[last:])
        pending = ""
    for item in items:
        kind, val = item["t"], item.get("c")
        if kind == "Str":
            pending += val
        elif kind in ("Space", "SoftBreak", "LineBreak"):
            pending += " "
        else:
            flush()
            if kind in ("Strong", "Emph"):
                inlines(elt(node, "strong" if kind == "Strong" else "em"), val)
            elif kind == "Code":
                elt(node, "tt", val[1])
            elif kind == "Link":
                url = val[2][0]
                known = re.fullmatch(r"https://datatracker\.ietf\.org/doc/html/(rfc[0-9]{4})", url)
                if known:
                    elt(node, "xref", target=known[1].upper())
                elif url.startswith(("https://", "http://")):
                    elt(node, "eref", plain(val[1]), target=url)
                else:
                    raise ValueError(f"Unexpected link: {url}")
            else:
                raise ValueError(f"Unsupported inline token: {kind}")
    flush()


def table(parent, data):
    _, caption, _cols, head, bodies, foot = data
    if caption[0] or caption[1]:
        raise ValueError("Unexpected table caption")
    t = elt(parent, "table")
    def rows(where, records, head=False):
        for _, cells in records:
            tr = elt(where, "tr")
            for _, _, rowspan, colspan, items in cells:
                if rowspan != 1 or colspan != 1:
                    raise ValueError("Unexpected spanning table cell")
                c = elt(tr, "th" if head else "td")
                if not items:
                    append(c, "")
                elif len(items) == 1 and items[0]["t"] in ("Plain", "Para"):
                    inlines(c, items[0]["c"])
                else:
                    for item in items:
                        block(c, item)
    if head[1]:
        rows(elt(t, "thead"), head[1], True)
    for _, n, subhead, body in bodies:
        if n:
            raise ValueError("Unexpected table row headers")
        rows(elt(t, "tbody"), subhead + body)
    if foot[1]:
        rows(elt(t, "tfoot"), foot[1])


def block(parent, item):
    kind, val = item["t"], item.get("c")
    if kind in ("Para", "Plain"):
        inlines(elt(parent, "t"), val)
    elif kind in ("BulletList", "OrderedList"):
        list_el = elt(parent, "ul") if kind == "BulletList" else elt(parent, "ol", start=str(val[0][0]))
        for li in val if kind == "BulletList" else val[1]:
            li_el = elt(list_el, "li")
            for b in li:
                block(li_el, b)
    elif kind == "CodeBlock":
        types = val[0][1]
        if "mermaid" in types:
            elt(parent, "t", "Diagram source (informative; Mermaid notation):")
            elt(parent, "artwork", "\n" + val[1] + "\n", type="ascii-art")
        elif types and types[0] in {"json", "csv", "sh", "bash", "xml"}:
            elt(parent, "sourcecode", "\n" + val[1] + "\n", type=types[0])
        else:
            elt(parent, "artwork", "\n" + val[1] + "\n")
    elif kind == "Table":
        table(parent, val)
    elif kind == "BlockQuote":
        quote = elt(parent, "blockquote")
        for b in val:
            block(quote, b)
    elif kind != "HorizontalRule":
        raise ValueError(f"Unsupported block: {kind}")


def section_at(parent, name, anchor, numbered=True):
    s = elt(parent, "section", anchor=anchor, numbered="true" if numbered else "false")
    elt(s, "name", name)
    return s


def body_file(parent, short):
    stack = []
    for item in blocks(short):
        if item["t"] == "Header":
            level, attr, name = item["c"]
            heading = plain(name)
            match = re.match(r"(\d+(?:\.\d+)*)\.?(?:\s+)(.+)", heading)
            apx = re.match(r"Appendix ([AB]): (.+)", heading)
            if match:
                anchor, title = "s-" + match[1].replace(".", "-"), match[2]
            elif apx:
                anchor, title = "appendix-" + apx[1].lower(), apx[2].capitalize()
            else:
                anchor, title = short + "-" + attr[0], heading
            while stack and stack[-1][0] >= level:
                stack.pop()
            sec = section_at(stack[-1][1] if stack else parent, title, anchor)
            stack.append((level, sec))
        elif short == "appendix-b-test-vectors" and item["t"] == "CodeBlock":
            original = item["c"][1]
            # The released appendix and the writable vector generator can diverge.
            # Bind to the original, not the current generator or mutable main.
            json.loads(original)
            t = elt(stack[-1][1], "t", "The full JSON corpus is available in the ")
            e = elt(t, "eref", "released Appendix B source", target=LINK + f"{PREFIX}/{short}.md")
            e.tail = ". The SHA-256 digest below covers the JSON fence body, excluding the fences and the final newline."
            elt(stack[-1][1], "artwork", "\n" + hashlib.sha256(original.encode()).hexdigest() + "\n")
        else:
            block(stack[-1][1], item)


def build():
    rfc = ET.Element("rfc", {"version": "3", "docName": DRAFT, "ipr": "trust200902",
                             "category": "exp", "submissionType": "IETF", "tocInclude": "true"})
    front = elt(rfc, "front")
    elt(front, "title", "Human Delegated Trust Protocol (HDTP)", abbrev="HDTP")
    elt(front, "seriesInfo", name="Internet-Draft", value=DRAFT)
    elt(front, "author", initials="S.", surname="Agrawal", fullname="Sumit Agrawal")
    elt(front, "date", year="2026", month="December", day="8")
    abstract = elt(front, "abstract")
    elt(abstract, "t", "The Human Delegated Trust Protocol (HDTP) enables an agent acting for one person to communicate with an agent acting for another. A person retains control of a root identity and authorizes a hosting endpoint with a short-lived certificate. Contacts pin the root identity; their agents authenticate requests and authorize individual capabilities according to each person's policy.")
    elt(abstract, "t", "This document describes HDTP 1.0.1: contact establishment using vCards and invitations, mutual TLS, access to Model Context Protocol (MCP) tools, and a sealed envelope for deployment paths where TLS terminates before the recipient. It specifies the wire objects, validation rules, and interoperability constraints of that release.")
    mid = elt(rfc, "middle")
    # Leave main-body section numbers aligned with the published release.
    intro = section_at(mid, "Introduction", "introduction", False)
    for b in blocks("index"):
        if b["t"] == "Header" and b["c"][0] == 2:
            break
        if b["t"] == "Header":
            continue
        raw = plain(b["c"]) if b["t"] == "Para" else ""
        if raw.startswith(("Version ", "The key words")):
            continue
        block(intro, b)
    terms = section_at(mid, "Terminology and requirements language", "terminology", False)
    t = elt(terms, "t", 'The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in BCP 14 ')
    elt(t, "xref", target="RFC2119")
    elt(t, "xref", target="RFC8174").tail = " when, and only when, they appear in all capitals, as shown here."
    elt(terms, "t", "A root identifies a person; a leaf is the certificate the person issues to an endpoint. A contact is a peer whose root identity is pinned after the contact establishment process. A capability is an MCP tool exposed by the receiver subject to that receiver's permission settings.")
    t = elt(terms, "t", "The protocol uses TLS 1.3 ")
    elt(t, "xref", target="RFC8446").tail = " and the tool-listing and tool-call interfaces defined by "
    elt(t, "xref", target="MCP").tail = ". The MCP revision is not fixed by HDTP; see "
    elt(t, "xref", target="s-6").tail = "."
    for name in FILES[:-2]:
        body_file(mid, name)
    privacy = section_at(mid, "Privacy Considerations", "privacy")
    elt(privacy, "t", "Stable root fingerprints can correlate an identity across renewed certificates and hosting moves. Contact cards and invitation links should be shared only through an appropriate channel. The envelope does not hide timing, length or the recipient key from terminating edges. The security and metadata limits are described in Sections 11 and 13.5.")
    section = section_at(mid, "IANA Considerations", "iana")
    elt(section, "t", "This document makes no request of IANA. Review of the vCard extension properties and error identifiers remains a pre-submission task; no identifier is represented as registered by this draft.")
    back = elt(rfc, "back")
    refs = ET.parse(HERE / "references.xml").getroot()
    back.extend(list(refs))
    for name in FILES[-2:]:
        body_file(back, name)
    anchors = [n.attrib["anchor"] for n in rfc.iter() if "anchor" in n.attrib]
    if len(anchors) != len(set(anchors)):
        raise ValueError("Duplicate anchors")
    for x in rfc.iter("xref"):
        if x.get("target") not in anchors:
            raise ValueError(f"Unresolved reference: {x.get('target')}")
    # Keep mixed-content text and literal examples byte-for-byte intact.
    block_tags = {"rfc", "front", "abstract", "middle", "back", "section",
                  "ul", "ol", "li", "table", "thead", "tbody", "tfoot", "tr",
                  "blockquote", "references", "reference", "author"}
    def indent(node, depth=0):
        if node.tag not in block_tags or not len(node):
            return
        node.text = "\n" + "  " * (depth + 1)
        for i, child in enumerate(node):
            indent(child, depth + 1)
            child.tail = "\n" + "  " * (depth + (i != len(node) - 1))
    indent(rfc)
    xml = ET.tostring(rfc, encoding="unicode", short_empty_elements=True)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + xml + "\n"


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    target = HERE / f"{DRAFT}.xml"
    content = build()
    if args.check:
        if target.read_text(encoding="utf-8") != content:
            raise SystemExit(f"{target.name} is not synchronized")
        print(f"{target.name}: reproducible, all cross-references resolve")
    else:
        target.write_text(content, encoding="utf-8")
