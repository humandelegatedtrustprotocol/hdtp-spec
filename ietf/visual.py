"""Render the RFC layout as a graphical fragment; PDF and web supply their own skins."""
from datetime import date
from html import escape
import json
import re
import sys

from build import build_tree


def make_visual(root, mark_must=False):
    headings, diagrams = [], []
    anchors = {}
    sections = {}

    def slug(anchor):
        if anchor == "intro":
            return "introduction"
        if re.fullmatch(r"s-\d+(?:-\d+)*", anchor):
            return "s" + anchor[2:]
        return anchor

    def outline(nodes, level=2, parent=(), appendix=False):
        n = 0
        for node in nodes:
            if node.get("numbered") != "false":
                n += 1
                number = (*parent, chr(64 + n) if appendix and level == 2 else str(n))
            else:
                number = ()
            tag = "Appendix" if appendix else "Section"
            prefix = ".".join(number)
            name = node.findtext("name")
            label = (f"Appendix {prefix}: {name}" if appendix and level == 2 and prefix
                     else f"{prefix}{'.' if level == 2 else ''} {name}" if prefix else name)
            ident = slug(node.get("anchor"))
            sections[node] = {"level": level, "id": ident, "title": label}
            anchors[node.get("anchor")] = (ident, f"{tag} {prefix}" if prefix else name)
            outline(node.findall("section"), level + 1, number, appendix)

    body, back = root.find("middle"), root.find("back")
    outline(body.findall("section"))
    outline(back.findall("section"), appendix=True)
    for ref in back.iter("reference"):
        tag = ref.get("anchor")
        anchors[tag] = ("ref-" + tag.lower(), "[" + tag + "]")

    def words(value, must):
        if not must:
            return escape(value or "", quote=False)
        return "".join(f'<span class="must">{part}</span>' if part in ("MUST", "MUST NOT")
                       else escape(part, quote=False)
                       for part in re.split(r"(\bMUST NOT\b|\bMUST\b)", value or ""))

    def children(node, must):
        return words(node.text, must) + "".join(
            render(child, must) + words(child.tail, must) for child in node)

    def title(level, ident, label):
        if not 2 <= level <= 6:
            raise ValueError("Too many nested headings for graphical output")
        if len(label) > 120:
            raise ValueError(f"Graphical heading over 120 characters: {label}")
        headings.append({"level": level, "id": ident, "title": label})
        return f'<h{level} id="{escape(ident)}">{escape(label)}</h{level}>\n'

    def render(node, must):
        key = node.tag
        if key == "section":
            h = sections[node]
            return title(h["level"], h["id"], h["title"]) + "".join(
                render(child, must) for child in node if child.tag != "name")
        if key in ("sourcecode", "artwork"):
            lang = node.get("type", "text")
            raw = (node.text or "").removeprefix("\n").removesuffix("\n")
            if lang == "mermaid":
                diagrams.append(raw)
                return f'<figure class="diagram"><pre class="mermaid">{escape(raw, quote=False)}\n</pre></figure>\n'
            return (f'<div class="code-block" data-lang="{escape(lang)}"><pre>'
                    f'<code class="language-{escape(lang)}">{escape(raw, quote=False)}\n</code></pre></div>\n')
        if key == "xref":
            ident, label = anchors[node.get("target")]
            return f'<a href="#{escape(ident)}">{children(node, must) or escape(label)}</a>'
        if key == "eref":
            href = node.get("target")
            if not href.startswith(("https://", "http://")):
                raise ValueError("Expected HTTP(S) external reference")
            return f'<a href="{escape(href)}">{children(node, must) or escape(href)}</a>'
        if key == "table":
            return '<div class="table-wrap">\n<table>\n' + children(node, must) + '</table>\n</div>\n'
        if key == "reference":
            ident, label = anchors[node.get("anchor")]
            meta = node.find("front")
            credits = "; ".join(a.findtext("organization") or " ".join(
                a.get(x, "") for x in ("initials", "surname")).strip() for a in meta.findall("author"))
            year = meta.find("date").get("year", "n.d.")
            return (f'<li id="{escape(ident)}"><a href="{escape(node.get("target"))}">{escape(label)}</a>'
                    f' — {escape(meta.findtext("title"))} — {escape(credits)} — {escape(year)}</li>\n')
        if key in ("t", "tt", "em", "strong", "blockquote", "ul", "ol", "li",
                   "thead", "tbody", "tfoot", "tr", "th", "td"):
            tag = {"t": "p", "tt": "code"}.get(key, key)
            start = f' start="{int(node.get("start"))}"' if key == "ol" and node.get("start") else ""
            suffix = "\n" if key not in ("tt", "em", "strong") else ""
            return f"<{tag}{start}>{children(node, must and key != 'tt')}</{tag}>{suffix}"
        raise ValueError(f"Unsupported graphical element: {key}")

    abstract = root.find("./front/abstract")
    front_html = title(2, "abstract", "Abstract") + children(abstract, mark_must)
    html = "".join(render(s, mark_must) for s in body if s.tag == "section")
    groups = back.findall("references")
    if groups:
        n = 1 + sum(s.get("numbered") != "false" for s in body.findall("section"))
        label = groups[0].findtext("name") if len(groups) == 1 else "References"
        html += title(2, "references", f"{n}. {label}")
        for i, group in enumerate(groups, 1):
            name = group.findtext("name")
            if len(groups) > 1:
                html += title(3, name.lower().replace(" ", "-"), f"{n}.{i} {name}")
            html += "<ul>\n" + "".join(render(ref, mark_must) for ref in group.findall("reference")) + "</ul>\n"
    html += "".join(render(s, mark_must) for s in back if s.tag == "section")
    if len({x["id"] for x in headings}) != len(headings):
        raise ValueError("Duplicate graphical heading IDs")
    return {"html": front_html + html, "frontHtml": front_html, "bodyHtml": html,
            "headings": headings, "diagrams": diagrams}


if __name__ == "__main__":
    data = json.load(sys.stdin)
    doc = build_tree(data["bundle"], data["version"], date.fromisoformat(data["date"]),
                     graphical=True)
    print(json.dumps(make_visual(doc, data["markMust"])))
