"""Annual Form API contract, using synthetic values only."""
import contextlib
import io
import unittest
from form import Form, FilingStatus


class Example(Form):
    def title(self):
        return 'Synthetic form'


class FormContract(unittest.TestCase):
    def test_enums(self):
        self.assertEqual([FilingStatus.SINGLE, FilingStatus.JOINT,
                          FilingStatus.SEPARATE, FilingStatus.HEAD,
                          FilingStatus.WIDOW], list(range(5)))

    def test_overrides_defaults_comments(self):
        f = Example({'Example': {'1': 12.5}})
        self.assertEqual(f['1'], 12)
        self.assertEqual(f['missing'], 0)
        self.assertIsNone(f.get('missing'))
        self.assertNotIn('missing', f)
        f.comment['1'] = 'Synthetic amount'
        self.assertEqual(f.comment['1'], 'Synthetic amount')
        f['1'] = None
        self.assertNotIn('1', f)

    def test_registration_and_props(self):
        parent, child = Example({}), Example({})
        parent.addForm(parent)
        child.props['synthetic'] = True
        self.assertIs(parent.addForm(child), child)
        self.assertEqual(parent.forms, [parent, child])
        self.assertTrue(parent.props['synthetic'])

    def test_rounding_toggle(self):
        f = Example({'disable_rounding': True})
        f['1'] = 12.75
        self.assertEqual(f['1'], 12.75)
        f.disable_rounding = False
        f['1'] = 12.75
        self.assertEqual(f['1'], 13)

    def test_printing_and_filing(self):
        parent, child = Example({}), Example({})
        child.must_file = True
        child['1'] = 123
        child.comment['1'] = 'Synthetic amount'
        parent.addForm(child)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            parent.printAllForms()
        self.assertIn('Synthetic form:', output.getvalue())
        self.assertIn('Synthetic amount', output.getvalue())
        self.assertIn('123', output.getvalue())

    def test_spouse_sum_and_rows(self):
        f = Example({})
        self.assertEqual(f.spouseSum({'status': FilingStatus.JOINT,
                                    'wages': [10, 20]}, 'wages'), 30)
        f['1a'], f['1b'] = 10, 20
        self.assertEqual(f.rowsum(['1[a-b]']), 30)


if __name__ == '__main__':
    unittest.main()
