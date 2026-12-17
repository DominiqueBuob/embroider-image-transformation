import unittest

from preview import build, check, seg_contact


class T(unittest.TestCase):
    def test_contact_kinds(self):
        self.assertEqual(seg_contact((0, 0), (2, 2), (0, 2), (2, 0))[0], 'cross')
        self.assertEqual(seg_contact((0, 0), (2, 0), (1, 0), (1, 5))[0], 'touch')  # T-junction
        self.assertEqual(seg_contact((0, 0), (1, 0), (1, 0), (2, 3))[0], 'touch')  # shared endpoint
        self.assertIsNone(seg_contact((0, 0), (1, 0), (0, 1), (1, 1)))

    def test_closed_outline_has_no_self_issues(self):
        _, strokes = build()
        self.assertEqual(check(strokes[:1]), [])

    def test_sun_report(self):
        _, strokes = build()
        issues = check(strokes)
        self.assertEqual([f["b"] for f in issues if f["kind"] == "cross"], ["ray 9 (sloppy)"])
        self.assertEqual(sum(f["kind"] == "touch" for f in issues), 4)  # the four rays starting on the outline


if __name__ == "__main__":
    unittest.main()
