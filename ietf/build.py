#!/usr/bin/env python3
"""Compile the committed HDTP specification into a standalone RFCXML v3 draft."""
from datetime import date, datetime, timezone
import calendar
import hashlib
import json
import re
import subprocess
from string import Template
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DRAFT = "draft-agrawal-hdtp-00"
BLOB_URL = "https://github.com/humandelegatedtrustprotocol/hdtp-spec/blob/"
# BCP 14 is boilerplate. Other citations are resolved to these reference anchors.
RFC = re.compile(r"\bRFC[ \u00a0-]?([0-9]{4})\b")
SEC = re.compile(r"§\s*([0-9]+(?:\.[0-9]+)*)[a-z]?")
APX = re.compile(r"\bAppendix ([AB])\b")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def load_spec(ref, version):
    if version is not None and not re.fullmatch(r"\d+\.\d+", version):
        raise SystemExit("--version must name a released X.Y directory; the draft is not compiled to RFCXML")
    data = json.loads(subprocess.check_output(
        ["node", HERE / "source.mjs", ref, version or ""], cwd=REPO))
    if not data["references"]:
        raise ValueError("No canonical bibliography at the selected ref or current build revision")
    return data, data["version"]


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
    # Labeled records avoid the plaintext renderer's minimum widths for wide
    # tables. Keep header text, row order, markup and empty cells.
    _, caption, _cols, head, bodies, foot = data
    if caption[0] or caption[1] or len(head[1]) != 1:
        raise ValueError("Expected a single, uncaptioned table header")
    def read_cell(cell):
        _, _, rowspan, colspan, items = cell
        if rowspan != 1 or colspan != 1:
            raise ValueError("Unexpected spanning table cell")
        return items
    headers = [read_cell(c) for c in head[1][0][1]]
    if any(h and (len(h) != 1 or h[0]["t"] not in ("Plain", "Para")) for h in headers):
        raise ValueError("Expected inline table headers")
    records = []
    for _, n, subhead, body in bodies:
        if n or subhead:
            raise ValueError("Unexpected table row headers")
        records.extend(body)
    records.extend(foot[1])
    listing = elt(parent, "ul", empty="true")
    for _, cells in records:
        if len(cells) != len(headers):
            raise ValueError("Different table header and row widths")
        row = elt(listing, "li")
        for column, (header, cell) in enumerate(zip(headers, cells), 1):
            label = elt(elt(row, "t"), "strong")
            if header and header[0]["c"]:
                inlines(label, header[0]["c"])
            else:
                label.text = f"Column {column}"
            label.tail = ":"
            items = read_cell(cell)
            if len(items) == 1 and items[0]["t"] in ("Plain", "Para"):
                label.tail += " "
                inlines(row[-1], items[0]["c"])
            else:
                for item in items:
                    block(row, item)


def graphical_table(parent, data):
    """The graphical formats have resizable columns, so keep real tables."""
    _, _caption, _cols, head, bodies, foot = data
    table_el = elt(parent, "table")

    def group(tag, rows):
        if not rows:
            return
        group_el = elt(table_el, tag)
        for _, cells in rows:
            row = elt(group_el, "tr")
            for _, _, rowspan, colspan, items in cells:
                cell = elt(row, "th" if tag == "thead" else "td")
                if rowspan != 1 or colspan != 1:
                    raise ValueError("Unexpected spanning table cell")
                if len(items) == 1 and items[0]["t"] in ("Plain", "Para"):
                    inlines(cell, items[0]["c"])
                else:
                    for item in items:
                        block(cell, item, graphical=True)

    group("thead", head[1])
    for _, _, subhead, body in bodies:
        group("tbody", subhead + body)
    group("tfoot", foot[1])


def fold_literal(value, width=60):
    """Reversible RFC 8792 double-backslash wrapping, with space preserved."""
    lines = value.split("\n")
    if not any(len(line) > width for line in lines):
        return value
    marker = chr(92)
    if width < 37 or "\t" in value:
        raise ValueError("RFC 8792 wrapping needs a sufficient width and spaces, not tabs")
    if any(a.endswith(marker) and b.lstrip(" ").startswith(marker)
           for a, b in zip(lines, lines[1:])):
        raise ValueError("Literal already contains an ambiguous RFC 8792 continuation")
    out = [f"NOTE: '{marker * 2}' line wrapping per RFC 8792", ""]
    for line in lines:
        while len(line) > width:
            out.append(line[:width - 1] + marker)
            line = marker + line[width - 1:]
        out.append(line)
    return "\n".join(out)


def block(parent, item, graphical=False):
    kind, val = item["t"], item.get("c")
    if kind in ("Para", "Plain"):
        inlines(elt(parent, "t"), val)
    elif kind in ("BulletList", "OrderedList"):
        list_el = elt(parent, "ul") if kind == "BulletList" else elt(parent, "ol", start=str(val[0][0]))
        for li in val if kind == "BulletList" else val[1]:
            li_el = elt(list_el, "li")
            for b in li:
                block(li_el, b, graphical)
    elif kind == "CodeBlock":
        types = val[0][1]
        literal = "\n" + (val[1] if graphical else fold_literal(val[1])) + "\n"
        if graphical:
            elt(parent, "sourcecode", literal, type=types[0] if types else "text")
        elif "mermaid" in types:
            elt(parent, "t", "Diagram source (informative; Mermaid notation):")
            elt(parent, "artwork", literal, type="ascii-art")
        elif types and types[0] in {"json", "csv", "sh", "bash", "xml"}:
            elt(parent, "sourcecode", literal, type=types[0])
        else:
            elt(parent, "artwork", literal)
    elif kind == "Table":
        (graphical_table if graphical else table)(parent, val)
    elif kind == "BlockQuote":
        quote = elt(parent, "blockquote")
        for b in val:
            block(quote, b, graphical)
    elif kind != "HorizontalRule":
        raise ValueError(f"Unsupported block: {kind}")


def section_at(parent, name, anchor, numbered=True):
    s = elt(parent, "section", anchor=anchor, numbered="true" if numbered else "false")
    elt(s, "name", name)
    return s


def body_file(parent, page_blocks, short, link, graphical=False):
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
        elif not graphical and short == "appendix-b-test-vectors" and item["t"] == "CodeBlock":
            original = item["c"][1]
            # The released appendix and the writable vector generator can diverge.
            # Bind to the original, not the current generator or mutable main.
            json.loads(original)
            t = elt(stack[-1][1], "t", "The full JSON corpus is available in the ")
            e = elt(t, "eref", "released Appendix B source", target=link)
            e.tail = ". The SHA-256 digest below covers the JSON fence body, excluding the fences and the final newline."
            elt(stack[-1][1], "artwork", "\n" + hashlib.sha256(original.encode()).hexdigest() + "\n")
        else:
            block(stack[-1][1], item, graphical)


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


def build_tree(bundle, version, doc_date, author_email=None, graphical=False):
    commit, directory, files = (bundle[key] for key in ("commit", "dir", "files"))
    template = Template((HERE / "draft.xml").read_text(encoding="utf-8"))
    rfc = ET.fromstring(template.substitute(
        draft=DRAFT, version=version, year=doc_date.year,
        month=calendar.month_name[doc_date.month], day=doc_date.day))

    if author_email:
        author = rfc.find("./front/author")
        if author is None or author.find("address") is not None:
            raise ValueError("Expected one draft author without a template address")
        elt(elt(author, "address"), "email", author_email)

    # Expand each template slot in place so its surrounding sections determine order.
    slots = {}
    for tag in ("spec-introduction", "spec-attribution", "spec-body", "spec-references", "spec-appendices"):
        matches = [(parent, child) for parent in rfc.iter() for child in parent if child.tag == tag]
        if len(matches) != 1:
            raise ValueError(f"Expected one <{tag}/> slot in draft.xml")
        slots[tag] = matches[0]
    attribution = slots["spec-attribution"][1]
    elt(attribution, "t", bundle["copyright"] + ".")
    elt(attribution, "t", bundle["attribution"])
    intro = slots["spec-introduction"][1]
    for b in blocks(files[0]["markdown"]):
        if b["t"] == "Header" and b["c"][0] == 2:
            break
        if b["t"] == "Header":
            continue
        raw = plain(b["c"]) if b["t"] == "Para" else ""
        if raw.startswith(("Version ", "The key words")):
            continue
        block(intro, b, graphical)
    provenance = elt(intro, "t", f"This draft was compiled from HDTP {version} at ")
    elt(provenance, "eref", f"source commit {commit[:12]}", target=(
        BLOB_URL + f"{commit}/docs/specification/{directory}/index.md")).tail = "."
    if bundle["referenceRef"] != commit:
        t = elt(intro, "t", "The source commit has no bibliography of its own for this version. Its references are rendered from the ")
        elt(t, "eref", "build revision's bibliography", target=(
            BLOB_URL + f"{bundle['referenceRef']}/docs/specification/{directory}/references.md")).tail = "."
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
            body_file(slots["spec-body"][1], page_blocks, Path(name).stem, link, graphical)
    add_references(slots["spec-references"][1], bundle["references"])
    for page in appendices:
        body_file(slots["spec-appendices"][1], *page, graphical=graphical)
    for parent, slot in slots.values():
        index = list(parent).index(slot)
        parent[index:index + 1] = list(slot)
    anchors = [n.attrib["anchor"] for n in rfc.iter() if "anchor" in n.attrib]
    if len(anchors) != len(set(anchors)):
        raise ValueError("Duplicate anchors")
    for x in rfc.iter("xref"):
        if x.get("target") not in anchors:
            raise ValueError(f"Unresolved reference: {x.get('target')}")
    return rfc


def build(bundle, version, doc_date, author_email=None):
    rfc = build_tree(bundle, version, doc_date, author_email)
    # Only element-only containers can gain whitespace. List items and blockquotes
    # can contain inline RFCXML, including meaningful spaces between adjacent tags.
    block_tags = {"rfc", "front", "abstract", "note", "middle", "back", "section",
                  "ul", "ol", "table", "thead", "tbody", "tfoot", "tr",
                  "references", "reference", "author"}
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
    p.add_argument("--author-email", help="Confirmed public address for the Datatracker author")
    p.add_argument("--out", type=Path, default=REPO / "dist" / "ietf", help="Output directory")
    p.add_argument("--check", action="store_true", help="Verify an existing draft and render it to text and HTML with xml2rfc")
    args = p.parse_args()
    if args.author_email and not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", args.author_email):
        p.error("--author-email must be an email address")
    out = args.out.resolve()
    if out.is_relative_to(REPO) and not out.is_relative_to(REPO / "dist"):
        p.error("--out must be under dist/ or outside the repository")
    bundle, version = load_spec(args.ref, args.version)
    commit = bundle["commit"]
    doc_date = args.date or datetime.fromtimestamp(int(git("show", "-s", "--format=%ct", commit)), timezone.utc).date()
    target = out / f"{DRAFT}.xml"
    if target.is_symlink():
        p.error("refusing to write or read a symbolic-link output file")
    content = build(bundle, version, doc_date, args.author_email)
    if args.check:
        if not target.is_file() or target.read_bytes() != content.encode("utf-8"):
            raise SystemExit(f"{target}: not synchronized; build before checking")
        paragraphs = ["".join(p.itertext()) for p in ET.parse(target).iter("t")]
        if bundle["attribution"] not in paragraphs:
            raise SystemExit(f"{target}: missing the source release's attribution")
        subprocess.run(["xml2rfc", "--no-network", "--text", "--html", str(target)], check=True)
        lines = target.with_suffix(".txt").read_text(encoding="utf-8").splitlines()
        overlong = [i for i, line in enumerate(lines, 1) if len(line) > 72]
        if overlong:
            raise SystemExit(f"{target.name}: lines over 72 columns: {overlong}")
        print(f"{target.name}: reproducible, attributed, and rendered to text and HTML")
    else:
        out.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content.encode("utf-8"))
        print(f"{target.name}: HDTP {version} at {commit}")


if __name__ == "__main__":
    main()
