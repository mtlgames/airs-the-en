"""The script as translators see it, shared by batches.py and the build.

load() reads script/*.json. In dialogue banks each entry's jp becomes the translator form (form.py), speaker the English
label above the box, and box "choice" only where the hand appears. A line that repeats (same speaker, same words)
takes the English of its first occurrence unless it has its own. save() puts the raw fields back."""
import json
import re

from check_rom import ROOT
import form
import fit

SCRIPT = ROOT / "script"
CHOOSE = re.compile(r"(?:\[(?!page|choose)[^\]]*\]|　)*\[choose:\d\]")
# Kept as extracted: the name-entry sheet, the runtime-filled card title and the debug-only name table.
KEEP = {"keys", "card_title"}
# Repeats in these boxes are separate records with the same meaning.
SHARED = {"npc", "categories", "item_names", "menu_skills", "battle_skills", "attacks", "characters", "town_descs"}


def view(doc, names):
    """Rewrite a dialogue doc's entries in place, keeping the raw fields in _src."""
    rows = {e["id"]: e for e in doc["entries"]}
    for script in doc["scripts"]:
        layout, who, face = script["layout"], "", ""
        for n, part in enumerate(layout):
            if part not in rows:
                if "[label:" in part and (who or face):  # another branch may have named somebody else
                    who = (who or f"portrait {face}").rstrip("?") + "?"
                if faces := re.findall(r"\[portrait:(\d+)\]", part.rpartition("[label:")[2]):
                    who, face = "", faces[-1]
                continue
            e = rows[part]
            e["_src"] = {k: e[k] for k in ("jp", "speaker", "box")}
            if e["box"] != "museum":
                e["box"] = "choice" if n + 1 < len(layout) and CHOOSE.match(layout[n+1]) else "dialogue"
            if e["box"] == "choice":
                e["jp"], e["speaker"] = form.choice(e["jp"])[1], "(options)"
                continue
            p = form.parts(e["jp"])
            if p.header:
                who = names.get(p.header, p.header)
            e["jp"], e["speaker"] = p.core, who or (f"portrait {face}" if face else "")
            e["_where"] = f"script {script['number']}"


def load(names=None):
    """[(path, doc)] with views applied and repeated lines resolved."""
    names = form.speakers() if names is None else names
    docs = [(p, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(SCRIPT.glob("*.json"))]
    first = {}
    for path, doc in docs:
        if doc["encoding"] == "dialogue":
            view(doc, names)
        for e in doc["entries"]:
            if e["status"] == "data" or not e["jp"]:
                continue
            box = e["box"]
            if doc["encoding"] in ("le", "bitmap"):  # cell padding
                e["_src"] = {"jp": e["jp"]}
                e["jp"] = re.sub(r"(?: |　|\[pad\])+$", "", e["jp"])
            if doc["encoding"] == "dialogue":
                said = e["jp"] if box == "choice" else re.sub(r"\[n\]|　", "", e["jp"])  # copies differ in line breaks
                key = (box, e["speaker"].rstrip("?"), said)
            elif box in SHARED:
                key = (box, "", e["jp"].rstrip(" 　"))
            else:
                continue
            leader = first.setdefault(key, e)
            if leader is not e:
                e["_same"] = leader["id"]
                if not e["en"] and leader["en"]:
                    e["en"] = e["_inherited"] = leader["en"]
                elif e["en"] != leader["en"]:
                    e["_override"] = True  # words of its own, so a reviewer must read it too
    return docs


def save(path, doc):
    out = dict(doc, entries=[])
    for e in doc["entries"]:
        row = {k: v for k, v in (e | e.get("_src", {})).items() if not k.startswith("_")}
        if "_inherited" in e and e["en"] == e["_inherited"]:
            row["en"] = ""
        out["entries"].append(row)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def translatable(entry):
    """Text a translator must see. fit.auto converts pure punctuation. Unused town_descs only hold their number."""
    if entry["status"] == "data" or entry["box"] in KEEP or not entry["jp"]:
        return False
    if entry["box"] == "town_descs" and not fit.JAPANESE.search(entry["jp"]):
        return False
    return fit.auto(entry["jp"]) is None


def english(entry):
    """The core to draw: the translation, or the converted punctuation."""
    return entry["en"] or fit.auto(entry["jp"]) or ""
