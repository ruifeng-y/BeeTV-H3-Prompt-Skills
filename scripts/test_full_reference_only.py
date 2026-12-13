"""H3 Ref2VA six-field structure and complete-file command checks."""
from __future__ import annotations
import copy
import json
import tempfile
import io
from contextlib import redirect_stdout
from pathlib import Path
import unittest

import canvas_assets as support
import canvas_bundle as cli
import h3_full_reference as full


class SixFieldOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project_file = Path(__file__).parent.parent / 'assets/project-example/project.json'
        cls.project = json.loads(cls.project_file.read_text(encoding='utf-8'))

    def rendered(self):
        project = full.prepare_project(copy.deepcopy(self.project))
        numbering = support.build_numbering(project, {})
        return full.render_full(project, numbering)

    def test_export_and_check(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'project.json'
            source.write_text(json.dumps(self.project, ensure_ascii=False), encoding='utf-8')
            before = source.read_bytes()
            target = Path(temp) / 'complete.txt'
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(['export', str(source), '-o', str(target)]), 0)
                self.assertEqual(cli.main(['check', str(target)]), 0)
                self.assertEqual(cli.main(['check', str(target), '--project', str(source)]), 0)
            self.assertEqual(source.read_bytes(), before)
            text = target.read_text(encoding='utf-8-sig')
            for field in cli.SIX_FIELDS:
                self.assertEqual(text.count(field), len(self.project['segments']))
            self.assertIn('<Picture 1>', text)
            self.assertIn('<Audio 1>', text)

    def test_command_surface(self):
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
            cli.main(['--help'])
        self.assertEqual(stopped.exception.code, 0)
        self.assertIn('{export,check}', output.getvalue())

    def test_each_field_required_once_in_order(self):
        text = self.rendered()
        for field in cli.SIX_FIELDS:
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, '六个唯一H3字段'):
                    cli.check_text(text.replace(field, '', 1))
                with self.assertRaisesRegex(ValueError, '六个唯一H3字段'):
                    cli.check_text(text.replace(field, field + '\n' + field, 1))
        with self.assertRaisesRegex(ValueError, '六个唯一H3字段'):
            cli.check_text(text.replace('summary:', 'temporary:', 1).replace(
                'retention_analysis:', 'summary:', 1).replace('temporary:', 'retention_analysis:', 1))

    def test_nonempty_fields_and_exact_schema(self):
        text = self.rendered()
        block = text.split('【第1段｜8秒】', 1)[1].split('【第2段', 1)[0]
        fields = full.parse_six_fields(block, 1)
        self.assertEqual(tuple(fields), full.SIX_FIELDS)
        with self.assertRaisesRegex(ValueError, '必须有内容'):
            full.parse_six_fields(block.replace(fields['summary'], '', 1), 1)
        with self.assertRaisesRegex(ValueError, '六个唯一H3字段'):
            full.parse_six_fields(block + '\nsupplement: extra field', 1)

    def test_full_reference_structure(self):
        project = full.prepare_project(copy.deepcopy(self.project))
        numbering = support.build_numbering(project, {})
        result = full.render_full(project, numbering)
        self.assertEqual(full.structural_check(result, project, numbering)[0], len(project['segments']))
        self.assertEqual(result.count('【第1段'), 1)
        self.assertEqual(result.count('【第2段'), 1)


if __name__ == '__main__':
    unittest.main()
