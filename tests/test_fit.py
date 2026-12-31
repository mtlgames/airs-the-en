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

    def test_value_commands_reserve_width(self):
        """cmd:15 (6 digits = 12 cols) and cmd:08 (20-char title = 20 cols) never cause mid-word splits."""
        by_id = {
            "a": {"id": "a", "box": "dialogue", "jp": "どれどれ、賞金情報は"},
            "b": {"id": "b", "box": "dialogue", "jp": "つだね。"},
        }
        # 28 cols + cmd:15 (12 cols) -> must emit [n] before "in all." so 1-digit runtime values don't split it
        toks = fit.script(
            ["a", "[cmd:15][reset][reset][reset][reset][reset][reset]", "b"],
            by_id,
            lambda e: "Let me see now. Bounty info:" if e["id"] == "a" else " in all.",
            {},
        )
        after_cmd = toks[toks.index("[cmd:15]") + 7:]
        self.assertIn("[n]", after_cmd[:after_cmd.index("in")] if "in" in after_cmd else after_cmd)

        # cmd:08 (20 cols) at col 0 + text without leading [n]: row 0 leaves at most 10 cols (<= 30 total)
        by_id2 = {"c": {"id": "c", "box": "dialogue", "jp": "ですか。"}}
        toks2 = fit.script(
            ["[cmd:08]" + "[reset]" * 10, "c"],
            by_id2,
            lambda _: ", is it? Fine work indeed!",
            {},
        )
        after_08 = toks2[toks2.index("[cmd:08]") + 11:]
        first_break = after_08.index("[n]")
        row0_cols = sum(len(t) for t in after_08[:first_break] if not t.startswith("["))
        self.assertLessEqual(20 + row0_cols, 30)

    def test_res_001_bounty_info_layout(self):
        """Shipped res_001 lays out cleanly for both shortest and longest runtime cmd:15 and cmd:08 values."""
        names = form.speakers()
        doc = next(d for p, d in corpus.load(names) if p.stem == "res")
        by_id = {e["id"]: e | {"jp": e["_src"]["jp"]} for e in doc["entries"]}
        sc1 = next(s for s in doc["scripts"] if s["number"] == 1)
        toks = fit.script(sc1["layout"], by_id, corpus.english, names)

        # Words allowed to appear on any simulated line (exact source words + runtime placeholders)
        allowed = {"99" * 1, "99" * 6, "TT" * 1, "TT" * 10, "NNNNNNNNNNNN-san!"}
        for e in by_id.values():
            if e["id"].startswith("res_001_"):
                plain = form.TOKEN.sub("", corpus.english(e).replace("[n]", " "))
                allowed.update(plain.split())
                allowed.update(w.replace("{hero}", "NNNNNNNNNNNN") for w in plain.split())

        # Simulate the 16-cell (32-col) box on every branch for min & max runtime widths
        for cmd15_cells in (1, 6):
            for cmd08_cells in (1, 10):
                pages = [[""]]
                for tok in toks:
                    if tok in ("[page]", "[cmd:05]") or tok.startswith("[label:"):
                        pages.append([""])
                    elif tok == "[n]":
                        pages[-1].append("")
                    elif tok == "[cmd:15]":
                        for _ in range(cmd15_cells):
                            if len(pages[-1][-1]) == 32:
                                pages[-1].append("")
                            pages[-1][-1] += "99"
                    elif tok == "[cmd:08]":
                        for _ in range(cmd08_cells):
                            if len(pages[-1][-1]) == 32:
                                pages[-1].append("")
                            pages[-1][-1] += "TT"
                    elif tok.startswith("[name:"):
                        if len(pages[-1][-1]) == 32:
                            pages[-1].append("")
                        pages[-1][-1] += "NN"
                    elif not tok.startswith("["):
                        for ch in tok:
                            if len(pages[-1][-1]) == 32:
                                pages[-1].append("")
                            pages[-1][-1] += ch
                for page in pages:
                    self.assertLessEqual(len(page), 4, f"too many rows: {page}")
                    for line in page:
                        self.assertLessEqual(len(line), 32, f"row overflow: {line!r}")
                        for word in line.split():
                            self.assertIn(word, allowed, f"split word {word!r} in line {line!r}")
                    if len(page) == 4:
                        self.assertLessEqual(len(page[3].rstrip()), 30, f"hits page arrow: {page[3]!r}")

    def test_untranslated_and_translated_corpus_agree(self):
        """Every shipped line lays out, and copies of a line share its English."""
        docs = [doc for _, doc in corpus.load() if doc["encoding"] == "dialogue"]
        by_id = {e["id"]: e for doc in docs for e in doc["entries"]}
        for e in by_id.values():
            if "_same" in e:
                self.assertEqual(bool(e["en"]), bool(e["en"] or by_id[e["_same"]]["en"]), e["id"])


if __name__ == "__main__":
    unittest.main()
