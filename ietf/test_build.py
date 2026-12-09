from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import build
from visual import make_visual


class DraftTemplateTest(unittest.TestCase):
    def test_release_body_and_metadata(self):
        bundle, version = build.load_spec("HEAD", None)
        self.assertEqual(bundle["version"], version)
        draft = ET.fromstring(build.build(bundle, version, date(2026, 12, 9),
                                          "author@example.invalid"))
        self.assertEqual(draft.findtext("./middle/section/name"), "Introduction")
        self.assertFalse(draft.findall("./front/note"))
        self.assertEqual(draft.findtext("./front/author/address/email"), "author@example.invalid")
        self.assertIsNotNone(draft.find(".//reference[@anchor='RFC9846']"))
        self.assertIsNone(draft.find(".//reference[@anchor='RFC8446']"))
        ref = draft.find(".//xref[@target='s-13']")
        self.assertIsNotNone(ref)
        self.assertIsNone(ref.get("format"))

    def test_visual_and_rfc_layout_share_sections_and_preserve_rich_content(self):
        bundle, version = build.load_spec("HEAD", None)
        now = date(2026, 12, 9)
        xml = build.build_tree(bundle, version, now)
        visual = build.build_tree(bundle, version, now, graphical=True)
        self.assertEqual([(s.get("anchor"), s.findtext("name")) for s in xml.iter("section")],
                         [(s.get("anchor"), s.findtext("name")) for s in visual.iter("section")])
        projected = make_visual(visual, mark_must=True)
        ids = [h["id"] for h in projected["headings"]]
        self.assertLess(ids.index("references"), ids.index("appendix-a"))
        self.assertIn('<h2 id="s1">2. Architecture</h2>', projected["html"])
        self.assertIn('<a href="#s13">Section 14</a>', projected["html"])
        self.assertIn('<div class="table-wrap">', projected["html"])
        self.assertTrue(projected["diagrams"][0].startswith("flowchart "))
        self.assertIn('<span class="must">MUST</span>', projected["html"])

    def test_literal_unfolding_preserves_the_original(self):
        marker = chr(92)
        sample = '  {"literal": "' + ("abc " + marker) * 45 + '"}\n  keep spaces  '
        folded = build.fold_literal(sample)
        lines = folded.split("\n")
        self.assertEqual(lines[0], f"NOTE: '{marker * 2}' line wrapping per RFC 8792")
        self.assertEqual(lines[1], "")
        self.assertTrue(all(len(line) <= 60 for line in lines))
        self.assertEqual(folded.split("\n\n", 1)[1].replace(marker + "\n" + marker, ""), sample)
        self.assertEqual(build.fold_literal("short"), "short")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            build.fold_literal("x" * 70 + marker + "\n  " + marker + "data")

    def test_mixed_content_in_template_section(self):
        bundle, version = build.load_spec("HEAD", None)
        template = (build.HERE / "draft.xml").read_text(encoding="utf-8")
        section = """<section anchor="example"><name>Example</name><ul>
          <li>Check <strong>both</strong> signatures.</li>
          <li><em>One</em> <em>two</em></li>
        </ul></section>"""
        with TemporaryDirectory() as directory:
            template_dir = Path(directory)
            (template_dir / "draft.xml").write_text(
                template.replace("<spec-body />", "<spec-body />" + section),
                encoding="utf-8")
            with patch.object(build, "HERE", template_dir):
                now = date(2026, 12, 8)
                draft = ET.fromstring(build.build(bundle, version, now))
                graphical = make_visual(build.build_tree(bundle, version, now, graphical=True))
                self.assertIn('id="example"', graphical["html"])
                self.assertIn('Check <strong>both</strong> signatures.', graphical["html"])
        items = draft.findall("./middle/section[@anchor='example']/ul/li")
        self.assertEqual(["".join(item.itertext()) for item in items],
                         ["Check both signatures.", "One two"])
