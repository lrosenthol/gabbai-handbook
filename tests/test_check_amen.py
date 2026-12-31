import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_amen import unmarked


class CheckAmenTest(unittest.TestCase):
    def test_marked_phrases_pass(self):
        self.assertEqual(unmarked(
            "וְנֹאמַר אָמֵן. (קָהָל: אָמֵן)\n"
            "וְאִמְרוּ אָמֵן: (קָהָל: אָמֵן)\n"
            "*ve-imru Amen.* (Congregation: *Amen*)\n"), [])

    def test_unmarked_phrases_are_reported_by_line(self):
        self.assertEqual(unmarked(
            "וְנֹאמַר אָמֵן.\n\nוְאִמְרוּ־אָמֵן.\n*Ve-nomar Amen.*\n"),
            [1, 3, 4])

    def test_unanswered_readings_are_excepted(self):
        self.assertEqual(unmarked(
            "וּלְרָצוֹן וְנֹאמַר אָמֵן.\n"
            "הַחוֹסִים בּוֹ וְנֹאמַר אָמֵן.\n"
            "*u-li-ratzon ve-nomar Amen.*\n"
            "*le-chol ha-chosim bo ve-nomar Amen.*\n"), [])

    def test_comments_are_ignored(self):
        self.assertEqual(unmarked("<!-- ve-nomar\nAmen -->\nve-imru Amen\n"),
                         [3])


if __name__ == "__main__":
    unittest.main()
