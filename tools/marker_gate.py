"""Cold-boot the marker disc, collect measurement shots, and run the width gate."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import re
import struct
import subprocess
import sys
import unicodedata

from PIL import Image

from markers import QA, ROOT
from latin import pairs, font

ROM = "build/airs_en.cue"
SHOTS = QA / "shots"
SCENES = """dialogue_choice race_results museum menu_items menu_news menu_status menu_spec
shop_buy tune_parts name_entry title_load save_screen race_ranking dock talk_list
test_names battle_normal""".split()
PANELS = {panel: ("battle_normal", "35 -") for panel in
          "rewards inventory_full level_up attacks battle_skills".split()}
PANELS.update(retire=("race_ranking", "40 -"), random_names=("name_entry", "8 -;5 square;40 -"),
              exit=("shop_buy", "10 -;100 down;50 -"))


def panel(name):
    base, route = PANELS[name]
    run("tools/skill.py", "emu.py", ROM, "--out", SHOTS / name, "--smoke",
        "--state-in", SHOTS / base / "end.sstate", "--route-str", route,
        "--script", "tools/debug/boxprobe.lua", "--var", f"PANEL='{name}'",
        "--shot-every", "15")
    if name == "inventory_full":
        # The notice retires its sprites within the game's update, before
        # the Lua frame callback. Verify both visible rows including the icon.
        screen = Image.open(SHOTS / name / "f000015.png").convert("RGB")
        for y, cells in ((176, 16), (192, 8)):
            for x in range(128, 128+8*cells, 8):
                if not any(min(screen.getpixel((x+i, y+j))) > 235
                           for i in range(8) for j in range(16)):
                    raise ValueError(f"missing notice glyph at ({x}, {y})")
    elif name in ("level_up", "rewards", "attacks", "battle_skills", "retire"):
        log = (SHOTS / name / "log.txt").read_text("utf-8")
        if not re.search(r"SPRITES [0-9]+ [1-9]", log):
            raise ValueError(f"{name}: no active text sprites")


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, check=True)


def torture():
    chars = bytes(range(32, 127))
    names = b"".join(b"\x81\x9a" + chr(0xff21+i).encode("cp932") for i in range(6))
    pages = [
        chars + b" " + pairs("Ma MW  double  spaces. Odd!"),
        b"\x81\x4f" + "０００２".encode("cp932") +
        pairs("[ID] The quick brown fox jumps W"*3 + "Fourth row with the arrow -> W"),
        names + pairs("-san, hello!"),
        b"".join(b"\x81\x9a" + chr(0xff27+i).encode("cp932") for i in range(6))
        + pairs(" Six letters"),
        # 382-byte multi-page probe, 2.5x the original 152-byte museum script.
        b"\x81\x97".join(pairs(f"[P{i}] The quick brown fox jumps W"*3 +
                                "Fourth row with the arrow -> W") for i in range(3)),
    ]
    path = QA / "torture.bin"
    path.write_bytes(b"".join(struct.pack("<IH", i, len(page))+page for i, page in enumerate(pages, 1)))
    return ["--script", "tools/debug/strview.lua", "--var", f"QUEUE_FILE='{path.as_posix()}'",
            "--var", "MARKER_NAMES=1", "--debugger", "--frames", "5000"]


def check_ink(image, text, x0=56, y0=164):
    """Compare every foreground bit with the 1bpp source after VRAM upload."""
    pixels = Image.open(image).convert("RGB")
    bitmap = font()
    for i, char in enumerate(text):
        x = x0 + i%32*8
        y = y0 + i//32*16
        for row in range(16):
            expected = bitmap[(ord(char)-32)*16+row]
            ink = sum(128 >> dx for dx in range(8) if min(pixels.getpixel((x+dx, y+row))) > 200)
            if ink != expected:
                raise ValueError(f"{image.name}: {char!r} at ({x},{y}) row {row}: {ink} != {expected}")


def check_card(out):
    header = (out / "memcard1.mcd").read_bytes()[8192:8260]
    title = unicodedata.normalize("NFKC", header[4:].decode("cp932"))
    if header[:4] != b"SC\x11\x01" or not re.fullmatch(
            r"ID[0-9A-Z]{3}.{6}Slot01 [1-4]/[0-9]{2} [ap]m[0-9]{2}:[0-9]{2}C[0-9]", title):
        raise ValueError(f"unexpected card title {title!r}")
    print("Game-written memory card title", title)


def capture(scene):
    if scene in PANELS:
        return panel(scene)
    out = SHOTS / scene
    if scene == "torture":
        args = torture()
    elif scene == "boot":
        args = ["--route", "tools/routes/boot.txt"]
    else:
        config = (ROOT / "tools/debug/scenes.tsv").read_text("utf-8").splitlines()
        config += ["talk_list\t800EB620=D4\t2800","dock\t800EB620=D4\t2700",
                   "tune_parts\t800E00DF=80\t2850","test_names\t800EB620=D4\t2800"]
        flag, frames = next(s.split("\t")[1:] for s in config if s.startswith(scene+"\t"))
        addr, value = flag.split("=")
        warp = "talk_list" if scene == "test_names" else scene
        frames = {"save_screen": "3200", "battle_normal": "3600"}.get(scene, frames)
        args = ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{warp}'",
                "--var", f"SCENE_FLAG=0x{addr}", "--var", f"SCENE_VAL=0x{value}",
                "--frames", frames, "--state-out", out / "end.sstate"]
        if scene == "menu_news":
            args.extend(["--shots", "2430,2480,2530,2580,2630"])
        if scene == "menu_spec":
            args.extend(["--var", "PRESET_MODEL=1"])
        if scene == "test_names":
            args.extend(["--var", "TEST_NAMES=1"])
        if scene == "battle_normal":
            args.extend(["--shots", "3400,3550"])
        if scene == "save_screen":
            args.extend(["--script", "tools/debug/cardprobe.lua"])
    run("tools/skill.py", "emu.py", ROM, "--out", out, "--smoke", *args)
    log = (out / "log.txt").read_text("utf-8", errors="replace")
    if scene == "torture":
        for i in range(1, 5):
            if not (out / f"str_{i:08X}_p01.png").is_file():
                raise ValueError(f"missing torture page {i}")
        check_ink(out / "str_00000001_p01.png", bytes(range(32, 127)).decode()+" Ma MW  double  spaces. Odd!")
        check_ink(out / "str_00000002_p01.png", "[ID] The quick brown fox jumps W"*3+"Fourth row with the arrow -> W")
        check_ink(out / "str_00000003_p01.png", "-san, hello!", 56+5*16)
        check_ink(out / "str_00000004_p01.png", " Six letters", 56+6*16)
        for page in range(3):
            check_ink(out / f"str_00000005_p0{page+1}.png",
                      f"[P{page}] The quick brown fox jumps W"*3+"Fourth row with the arrow -> W")
    elif scene == "save_screen":
        check_card(out)
    elif scene != "boot" and log.rfind("SCENE_OK") <= log.rfind("SCENE_FAIL"):
        raise ValueError(f"failed to reach {scene}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", help="retake selected shots on current build")
    args = parser.parse_args()
    if not args.only:
        run("tools/build.py", "--marker")
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(capture, args.only or ["boot", "torture", *SCENES]))
        if not args.only:
            list(pool.map(panel, PANELS))
    if not args.only:
        run("tools/skill.py", "boxes.py", QA / "text.tsv", "docs/boxes.tsv")
