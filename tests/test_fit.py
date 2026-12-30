"""The translator form of a line and the English layout in the 16-cell, 4-row dialogue box."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import corpus
import fit
import form

HERO = "".join(f"[name:{c}]" for c in "ABCDEF")


def rows(tokens):
    """Cells used per row, split at [n] and [page]; a full row wraps by itself."""
    out, cells = [[0]], 0
    for token in tokens:
        if token == "[page]":
            out.append([0])
        elif token == "[n]":
            out[-1].append(0)
        elif not token.startswith("[") or token.startswith("[name:"):
            size = 1 if token.startswith("[") else len(token) // 2 if token.isascii() else len(token)
            for _ in range(size):
                if out[-1][-1] == 16:
                    out[-1].append(0)
                out[-1][-1] += 1
    return out


def lay(jp, english, box="dialogue", names=None):
    writer = fit.Writer()
    fit.entry(writer, {"id": "x", "box": box, "jp": jp}, english, names or {})
    return writer.out


class TestFit(unittest.TestCase):
    def test_form_takes_staging_and_header_out(self):
        p = form.parts(f"[voice:0][color:6]ゴウ[n]よう、{HERO}！[voice:5]")
        self.assertEqual((p.prefix, p.header, p.core, p.tail), ("[voice:0]", "ゴウ", "よう、{hero}！", "[voice:5]"))

    def test_label_without_its_line_break_is_no_speech(self):
        girl = "".join(f"[name:{c}]" for c in "GHIJKL")
        for text in (f"[voice:0][color:6]{girl}そのようね。[voice:5]", f"[color:6]{girl}：[n]そのようね。"):
            p = form.parts(text)
            self.assertEqual((p.header, p.colour, p.core), ("{girl}", form.PLAIN, "そのようね。"))
        p = form.parts("[color:6]グウヤ人ギャウグ！[n]バギギ")
        self.assertEqual((p.header, p.core), ("グウヤ人", "[color:6]ギャウグ！[color:7][n]バギギ"))

    def test_every_page_fits_the_box(self):
        english = "It is a long story, {hero}, and nobody knows how it began. " * 8
        pages = rows(lay(f"[color:6]ゴウ[n]よう、{HERO}！", english.strip(), names={"ゴウ": "Gou"}))
        self.assertGreater(len(pages), 2)
        for page in pages:
            self.assertLessEqual(len(page), 4)
            self.assertLessEqual(max(page), 16)

    def test_staging_and_colour_survive(self):
        out = lay("[voice:0]これ[color:3]目覚し[color:7]だ[voice:5]", "An [color:3]alarm clock[color:7]!")
        self.assertEqual(out[0], "[voice:0]")
        self.assertEqual(out[-1], "[voice:5]")
        self.assertIn("[color:3]", out)
        self.assertIn("[color:7]", out)

    def test_choice_rows(self):
        out = lay("『いいよ』[n]『いやだ』", "'Sure.'[n]'No way.'", "choice")
        self.assertEqual(out.count("[n]"), 1)
        with self.assertRaises(fit.Overflow):
            lay("『いいよ』[n]『いやだ』", "'Sure.'", "choice")
        with self.assertRaises(fit.Overflow):
            lay("『いいよ』[n]『いやだ』", "'This option is far too long.'[n]'No.'", "choice")

    def test_untranslated_and_translated_corpus_agree(self):
        """Every shipped line lays out, and copies of a line share its English."""
        docs = [doc for _, doc in corpus.load() if doc["encoding"] == "dialogue"]
        by_id = {e["id"]: e for doc in docs for e in doc["entries"]}
        for e in by_id.values():
            if "_same" in e:
                self.assertEqual(bool(e["en"]), bool(e["en"] or by_id[e["_same"]]["en"]), e["id"])


if __name__ == "__main__":
    unittest.main()
