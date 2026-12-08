from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import build


class DraftTemplateTest(unittest.TestCase):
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
                draft = ET.fromstring(build.build(bundle, version, date(2026, 12, 8)))
        items = draft.findall("./middle/section[@anchor='example']/ul/li")
        self.assertEqual(["".join(item.itertext()) for item in items],
                         ["Check both signatures.", "One two"])
