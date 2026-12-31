import sys
import unittest
from pathlib import Path

from pandocfilters import stringify

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import typst_filter


def prayer_div(prayer_class, label_class, label, words):
    label_span = {
        "t": "Span",
        "c": [["", [label_class], []], [{"t": "Str", "c": label}]],
    }
    return {
        "t": "Div",
        "c": [
            ["", [prayer_class], []],
            [{"t": "Para", "c": [
                label_span, {"t": "Space"}, {"t": "Str", "c": words},
            ]}],
        ],
    }


class RunInPrayerTests(unittest.TestCase):
    def test_bare_run_in_removes_label_and_parentheses_but_keeps_color(self):
        label = {
            "t": "Span",
            "c": [["", [
                "prayer-high-holidays",
                "occasion-label-high-holidays",
            ], []], [{"t": "Str", "c": "Rosh Hashanah and Yom Kippur:"}]],
        }
        words = {
            "t": "Span",
            "c": [["", ["prayer-high-holidays"], []], [
                {"t": "Emph", "c": [{"t": "Str", "c": "ve-li-chvod yom ha-din"}]},
            ]],
        }
        transliteration = {
            "t": "Div",
            "c": [
                ["", ["transliteration"], []],
                [{"t": "Para", "c": [label, {"t": "Space"}, words]}],
            ],
        }
        run_in = {
            "t": "Div",
            "c": [
                ["", ["run-in", "bare-prayer-high-holidays"], []],
                [transliteration],
            ],
        }

        result = typst_filter._run_in([run_in])

        self.assertEqual(stringify(result), "ve-li-chvod yom ha-din")
        self.assertIn(
            "prayer-high-holidays",
            result[0]["c"][1][0]["c"][0]["c"][0][1],
        )
        self.assertEqual(
            typst_filter.PRAYER_COLOURS["prayer-high-holidays"], "teal")

    def test_bare_occasion_keeps_other_conditional_variant_labeled(self):
        blocks = [
            prayer_div(
                "prayer-shabbat",
                "occasion-label-shabbat",
                "Shabbat:",
                "ve-li-chvod ha-Shabbat",
            ),
            prayer_div(
                "prayer-high-holidays",
                "occasion-label-high-holidays",
                "Rosh Hashanah and Yom Kippur:",
                "ve-li-chvod yom ha-din",
            ),
        ]

        result = typst_filter._join_paragraphs(
            blocks, {"prayer-high-holidays"})

        self.assertEqual(
            stringify(result),
            "(Shabbat: ve-li-chvod ha-Shabbat) ve-li-chvod yom ha-din",
        )
        self.assertEqual(
            result[2]["c"][0][1], ["prayer-high-holidays"])

    def test_mixed_sheet_can_make_shabbat_and_festival_words_bare(self):
        transliteration = {
            "t": "Div",
            "c": [
                ["", ["transliteration"], []],
                [
                    prayer_div(
                        "prayer-shabbat",
                        "occasion-label-shabbat",
                        "Shabbat:",
                        "ve-li-chvod ha-Shabbat",
                    ),
                    prayer_div(
                        "prayer-chaggim",
                        "occasion-label-chaggim",
                        "Yom Tov:",
                        "ve-li-chvod ha-regel",
                    ),
                ],
            ],
        }
        run_in = {
            "t": "Div",
            "c": [
                ["", [
                    "run-in",
                    "bare-prayer-shabbat",
                    "bare-prayer-chaggim",
                ], []],
                [transliteration],
            ],
        }

        result = typst_filter._run_in([run_in])

        self.assertEqual(
            stringify(result),
            "ve-li-chvod ha-Shabbat ve-li-chvod ha-regel",
        )


class TransliterationPageTests(unittest.TestCase):
    def test_repeated_heading_is_styled_block_not_heading_element(self):
        header = {
            "t": "Header",
            "c": [2, [["", [], []]], [{"t": "Str", "c": "Opening"}]],
        }

        result = typst_filter._handle_transliteration_page(
            [header], [], [], {"rtl": {"t": "MetaBool", "c": True}})

        typst = "\n".join(
            block["c"][1] for block in result
            if block.get("t") == "RawBlock" and block["c"][0] == "typst")

        self.assertNotIn("#heading(level:", typst)
        self.assertIn("#context block(above: heading-above(2)", typst)
        self.assertIn("#heading-title((body: [", typst)



class IsraelVariantTests(unittest.TestCase):
    def test_colour_is_not_used_by_another_prayer_class(self):
        colours = list(typst_filter.PRAYER_COLOURS.values())
        self.assertEqual(
            colours.count(typst_filter.PRAYER_COLOURS["nusach-israel"]), 1)

    def test_run_in_keeps_the_label_inside_the_line(self):
        variant = {
            "t": "Span",
            "c": [["", ["nusach-israel"], []],
                  [{"t": "Str", "c": "(Israel: pezureihem)"}]],
        }
        prayer = {
            "t": "Div",
            "c": [["", ["prayer"], []], [{"t": "Para", "c": [
                {"t": "Str", "c": "pezureinu"}, {"t": "Space"}, variant]}]],
        }
        run_in = {"t": "Div", "c": [["", ["run-in"], []], [prayer]]}

        self.assertEqual(stringify(typst_filter._run_in([run_in])),
                         "pezureinu (Israel: pezureihem)")


class ResponseTests(unittest.TestCase):
    def test_only_the_words_of_a_response_are_joined(self):
        text = lambda *words: [{"t": "Str", "c": w} if w else {"t": "Space"}
                               for w in words]
        hebrew = {"t": "Para", "c": text(
            "ונאמר", "", "אמן.", "", "(קָהָל:", "", "בְּרִיךְ", "", "הוּא)", "", "סוף")}
        latin = {"t": "Para", "c": text("nomar", "", "(Congregation:", "") + [
            {"t": "Emph", "c": text("Berich", "", "hu")}] + text(")", "", "end")}
        blocks = [hebrew, latin]

        typst_filter._keep_responses(blocks)

        self.assertEqual(stringify(hebrew),
                         "ונאמר אמן. (קָהָל:\u00a0בְּרִיךְ\u00a0הוּא) סוף")
        self.assertEqual(stringify(latin),
                         "nomar (Congregation:\u00a0Berich\u00a0hu) end")


if __name__ == "__main__":
    unittest.main()
