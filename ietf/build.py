#!/usr/bin/env python3
"""Compile the committed HDTP specification into a standalone RFCXML v3 draft."""
from datetime import date, datetime, timezone
import calendar
import hashlib
import json
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DRAFT = "draft-agrawal-hdtp-00"
BLOB_URL = "https://github.com/humandelegatedtrustprotocol/hdtp-spec/blob/"
VERSION_LINE = re.compile(r"^\*\*Version (\d+\.\d+\.\d+) · \d{4}-\d{2}-\d{2}\*\*$", re.M)
# BCP 14 is boilerplate. Other citations are resolved to these reference anchors.
RFC = re.compile(r"\bRFC[ \u00a0-]?([0-9]{4})\b")
SEC = re.compile(r"§\s*([0-9]+(?:\.[0-9]+)*)[a-z]?")
APX = re.compile(r"\bAppendix ([AB])\b")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def load_spec(ref, version):
    if version is not None and not re.fullmatch(r"\d+\.\d+", version):
        raise ValueError("--version must name a released X.Y directory")
    data = json.loads(subprocess.check_output(
        ["node", "--input-type=module", "-e", """
         import { loadSpecBundleAt } from './site/spec-source.mjs'
         const [ref, selected] = process.argv.slice(1)
         console.log(JSON.stringify(loadSpecBundleAt(ref, selected || undefined)))
        """, "--", ref, version or ""], cwd=REPO))
    match = VERSION_LINE.search(data["files"][0]["markdown"])
    if not match or match[1].rsplit(".", 1)[0] != data["dir"]:
        raise ValueError("Committed specification is not a release in the selected directory")
    if not data["references"]:
        raise ValueError("No canonical bibliography at the selected ref or current build revision")
    return data, match[1]


def blocks(markdown):
    return json.loads(subprocess.check_output(
        ["pandoc", "-f", "gfm", "-t", "json"], input=markdown, encoding="utf-8"))["blocks"]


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


def body_file(parent, page_blocks, short, link):
    stack = []
    for item in page_blocks:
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
            e = elt(t, "eref", "released Appendix B source", target=link)
            e.tail = ". The SHA-256 digest below covers the JSON fence body, excluding the fences and the final newline."
            elt(stack[-1][1], "artwork", "\n" + hashlib.sha256(original.encode()).hexdigest() + "\n")
        else:
            block(stack[-1][1], item)


def add_references(parent, groups):
    for group in groups:
        section = elt(parent, "references")
        elt(section, "name", group["name"])
        for entry in group["entries"]:
            ref = elt(section, "reference", anchor=entry["id"], target=entry["url"])
            front = elt(ref, "front")
            elt(front, "title", entry["title"])
            for author in entry["authors"]:
                if "organization" in author:
                    elt(elt(front, "author"), "organization", author["organization"])
                else:
                    elt(front, "author", **author)
            elt(front, "date", **({"year": entry["year"]} if entry["year"] else {}))
            if re.fullmatch(r"RFC\d{4}", entry["id"]):
                elt(ref, "seriesInfo", name="RFC", value=entry["id"][3:])
                elt(ref, "seriesInfo", name="DOI", value="10.17487/" + entry["id"])


def build(bundle, version, doc_date):
    commit, directory, files = (bundle[key] for key in ("commit", "dir", "files"))
    rfc = ET.Element("rfc", {"version": "3", "docName": DRAFT, "ipr": "trust200902",
                             "category": "exp", "submissionType": "IETF", "tocInclude": "true"})
    front = elt(rfc, "front")
    elt(front, "title", "Human Delegated Trust Protocol (HDTP)", abbrev="HDTP")
    elt(front, "seriesInfo", name="Internet-Draft", value=DRAFT)
    elt(front, "author", initials="S.", surname="Agrawal", fullname="Sumit Agrawal")
    elt(front, "date", year=str(doc_date.year), month=calendar.month_name[doc_date.month], day=str(doc_date.day))
    abstract = elt(front, "abstract")
    elt(abstract, "t", "The Human Delegated Trust Protocol (HDTP) enables an agent acting for one person to communicate with an agent acting for another. A person retains control of a root identity and authorizes a hosting endpoint with a short-lived certificate. Contacts pin the root identity; their agents authenticate requests and authorize individual capabilities according to each person's policy.")
    elt(abstract, "t", f"This document describes HDTP {version}: contact establishment using vCards and invitations, mutual TLS, access to Model Context Protocol (MCP) tools, and a sealed envelope for deployment paths where TLS terminates before the recipient. It specifies the wire objects, validation rules, and interoperability constraints of that release.")
    mid = elt(rfc, "middle")
    # Leave main-body section numbers aligned with the published release.
    intro = section_at(mid, "Introduction", "introduction", False)
    for b in blocks(files[0]["markdown"]):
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
    provenance = elt(intro, "t", f"This draft was compiled from HDTP {version} at ")
    elt(provenance, "eref", f"source commit {commit[:12]}", target=(
        BLOB_URL + f"{commit}/docs/specification/{directory}/index.md")).tail = "."
    if bundle["referenceRef"] != commit:
        t = elt(intro, "t", "The historical source predates the shared bibliography. Its references are rendered from the ")
        elt(t, "eref", "build revision's bibliography", target=(
            BLOB_URL + f"{bundle['referenceRef']}/docs/specification/references.md")).tail = "."
    appendices = []
    for page in files[1:]:
        name = page["name"]
        page_blocks = blocks(page["markdown"])
        if not page_blocks or page_blocks[0]["t"] != "Header":
            raise ValueError(f"{name}: expected a section heading")
        section = plain(page_blocks[0]["c"][2])
        link = BLOB_URL + f"{commit}/docs/specification/{directory}/{name}"
        if section.startswith("Appendix "):
            appendices.append((page_blocks, Path(name).stem, link))
        else:
            if appendices:
                raise ValueError("The index places a body section after an appendix")
            body_file(mid, page_blocks, Path(name).stem, link)
    privacy = section_at(mid, "Privacy Considerations", "privacy")
    elt(privacy, "t", "Stable root fingerprints can correlate an identity across renewed certificates and hosting moves. Contact cards and invitation links should be shared only through an appropriate channel. The envelope does not hide timing, length or the recipient key from terminating edges. The security and metadata limits are described in Sections 11 and 13.5.")
    section = section_at(mid, "IANA Considerations", "iana")
    elt(section, "t", "This document makes no request of IANA. Review of the vCard extension properties and error identifiers remains a pre-submission task; no identifier is represented as registered by this draft.")
    back = elt(rfc, "back")
    add_references(back, bundle["references"])
    for page in appendices:
        body_file(back, *page)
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


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ref", default="HEAD", help="Git commit or tag (default: HEAD)")
    p.add_argument("--version", help="Released X.Y directory (default: newest at --ref)")
    p.add_argument("--date", type=date.fromisoformat, help="Draft date (default: commit date, UTC)")
    p.add_argument("--out", type=Path, default=REPO / "dist" / "ietf", help="Output directory")
    p.add_argument("--check", action="store_true", help="Compare against an existing generated file")
    args = p.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(REPO) and not out.is_relative_to(REPO / "dist"):
        p.error("--out must be under dist/ or outside the repository")
    bundle, version = load_spec(args.ref, args.version)
    commit = bundle["commit"]
    doc_date = args.date or datetime.fromtimestamp(int(git("show", "-s", "--format=%ct", commit)), timezone.utc).date()
    target = out / f"{DRAFT}.xml"
    if target.is_symlink():
        p.error("refusing to write or read a symbolic-link output file")
    content = build(bundle, version, doc_date)
    if args.check:
        if not target.is_file() or target.read_bytes() != content.encode("utf-8"):
            raise SystemExit(f"{target}: not synchronized; build before checking")
        print(f"{target.name}: reproducible, all cross-references resolve")
    else:
        out.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content.encode("utf-8"))
        print(f"{target.name}: HDTP {version} at {commit}")


if __name__ == "__main__":
    main()
