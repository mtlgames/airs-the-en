"""Pixel widths of the narrow menu font for names, items, skills and teams.

These tables hold 4-10 one-byte sprites of 8 px. Full English names need about 5 px per letter, so the insertion
phase draws each name as one strip in the same space (docs/re/font.md, Menu name strips). The width gate uses these
widths now, so nothing has to be abbreviated later."""

WIDTH = {c: 5 for c in map(chr, range(33, 127))}
WIDTH |= dict.fromkeys("mwMW", 6) | dict.fromkeys("ftrI-\"", 4) | dict.fromkeys("j()[]", 3) | dict.fromkeys(" ", 3)
WIDTH |= dict.fromkeys("il.,:;!'", 2)
# (cells) each 8 px, per box
CELLS = {"item_names": 10, "tune": 10, "menu_skills": 10, "battle_skills": 10, "attacks": 8, "categories": 8, "npc": 8,
         "characters": 8, "teams": 8, "defaults": 6, "models": 6, "random_names": 6, "retire": 4, "exit": 6}


def width(text):
    """Ink width, without the last letter's gap."""
    return max(sum(WIDTH[c] for c in text) - 1, 0)


def limit(box):
    return CELLS[box] * 8
