"""Phase 8 Visual QA Tour for The Airs (PS1, SLPS-01916).

Runs cold-boot emulator captures for every screen class (front-end, menus + opened detail views, shops,
town facilities, race ranking + race results table, save/load, all 16 towns / 14 unique town banners G10..G23,
all 6 world map slides G24..G29, sky flight, battle + rare battle panels + G7 HUD sprites, all 6 subtitled
movies + ending credits, stress saves with zoomed 2x name/number crops, and zoomed 2x dialogue text-box crops).

Outputs readable contact sheets directly under --out (<sheet_id>.png) so qa_gate.py and vqa.py pair them 1:1
with --jp work/qa/tour_jp.

Usage:
    python -X utf8 tools/tour.py                                        # full EN tour -> work/qa/tour
    python -X utf8 tools/tour.py --rom "rom/Airs, The (Japan).cue" --out work/qa/tour_jp
    python -X utf8 tools/tour.py --resume 01_title_and_options 06_town_facilities
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image

from check_rom import ROOT
from skill import SKILL

EMU = str(Path(SKILL) / "scripts" / "emu.py")
SHEET = str(Path(SKILL) / "scripts" / "sheet.py")
DEFAULT_ROM = "build/airs_en.cue"
DEFAULT_OUT = "work/qa/tour"


def run_py(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-X", "utf8", *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", check=check,
    )


def run_emu(rom: str, out_dir: Path, extra_args: list[str], retries: int = 1) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [EMU, rom, "--out", str(out_dir), *extra_args]
    last = None
    for attempt in range(retries + 1):
        res = run_py(*cmd, check=False)
        if res.returncode == 0:
            return out_dir
        last = res
    raise RuntimeError(f"emu failed ({out_dir.name}, rc={last.returncode}):\n{last.stdout[-600:]}\n{last.stderr[-600:]}")


def make_grid(images: list[Path], out_png: Path, cols: int = 2, zoom: int = 1,
              crop: tuple[int, int, int, int] | None = None, pad: int = 4) -> None:
    """Assemble crisp contact sheet with optional crop+zoom at 1:1 / integer nearest-neighbor scale."""
    tiles: list[Image.Image] = []
    for p in images:
        im = Image.open(p).convert("RGB")
        if crop is not None:
            x, y, w, h = crop
            im = im.crop((x, y, x + w, y + h))
        if zoom > 1:
            im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        tiles.append(im)
    if not tiles:
        raise ValueError(f"no tiles for {out_png}")
    tw = max(t.width for t in tiles)
    th = max(t.height for t in tiles)
    rows = (len(tiles) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * tw + (cols - 1) * pad, rows * th + (rows - 1) * pad), (48, 0, 48))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        canvas.paste(t, (c * (tw + pad), r * (th + pad)))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)


def warp_args(scene: str, frames: int, extra: list[str] | None = None) -> list[str]:
    args = ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--frames", str(frames)]
    if extra:
        args.extend(extra)
    return args


def cap_warp(rom: str, runs: Path, name: str, scene: str, frames: int, extra: list[str] | None = None) -> Path:
    return run_emu(rom, runs / name, warp_args(scene, frames, extra))


def cap_panel(rom: str, runs: Path, name: str, state: Path, route: str, panel: str, shots: str = "15") -> Path:
    return run_emu(rom, runs / name, [
        "--state-in", str(state), "--route-str", route,
        "--script", "tools/debug/boxprobe.lua", "--var", f"PANEL='{panel}'",
        "--shots", shots,
    ])


# --- Individual sheet builders ------------------------------------------------

def s_01_title_and_options(rom: str, runs: Path, out: Path) -> None:
    d_title = cap_warp(rom, runs, "title", "title", 2050)
    d_load = cap_warp(rom, runs, "title_load_occ", "title_load", 2750, ["--sav", "work/saves/base.mcd"])
    d_opt = cap_warp(rom, runs, "option", "option", 2250)
    d_kc = cap_warp(rom, runs, "option_keyconfig", "option_keyconfig", 2250)
    make_grid([d_title / "final.png", d_load / "final.png", d_opt / "final.png", d_kc / "final.png"],
              out / "01_title_and_options.png", cols=2, zoom=2)


def s_02_museum_and_name_entry(rom: str, runs: Path, out: Path) -> None:
    d_mus = cap_warp(rom, runs, "museum", "museum", 2350)
    d_ne = cap_warp(rom, runs, "name_entry", "name_entry", 4500, ["--state-out", str(runs / "name_entry/end.sstate")])
    ne_st = d_ne / "end.sstate"
    d_hira = run_emu(rom, runs / "ne_hira", ["--state-in", str(ne_st), "--route-str", "10 -;6 l1;40 -"])
    d_rand = run_emu(rom, runs / "ne_rand", ["--state-in", str(ne_st), "--route-str", "10 -;6 square;40 -"])
    make_grid([d_mus / "final.png", d_ne / "final.png", d_hira / "final.png", d_rand / "final.png"],
              out / "02_museum_and_name_entry.png", cols=2, zoom=2)


def s_03_main_menu_and_items(rom: str, runs: Path, out: Path) -> None:
    d_root = cap_warp(rom, runs, "menu_root", "menu_root", 2550)
    d_items = cap_warp(rom, runs, "menu_items", "menu_items", 2750)
    d_stat = cap_warp(rom, runs, "menu_status", "menu_status", 2750)
    d_spec = cap_warp(rom, runs, "menu_spec", "menu_spec", 2950, ["--var", "PRESET_MODEL=1"])
    make_grid([d_root / "final.png", d_items / "final.png", d_stat / "final.png", d_spec / "final.png"],
              out / "03_main_menu_and_items.png", cols=2, zoom=2)


def s_04_news_and_calendar(rom: str, runs: Path, out: Path) -> None:
    d_news = cap_warp(rom, runs, "menu_news", "menu_news", 2850, ["--shots", "2530"])
    d_cal = cap_warp(rom, runs, "menu_calendar", "menu_calendar", 2750)
    d_cev = cap_warp(rom, runs, "menu_calendar_event", "menu_calendar_event", 2750)
    make_grid([d_news / "f002530.png", d_news / "final.png", d_cal / "final.png", d_cev / "final.png"],
              out / "04_news_and_calendar.png", cols=2, zoom=2)


def s_05_shops(rom: str, runs: Path, out: Path) -> None:
    d_buy = cap_warp(rom, runs, "shop_buy", "shop_buy", 2800, ["--state-out", str(runs / "shop_buy/end.sstate")])
    d_sell = cap_warp(rom, runs, "shop_sell", "shop_sell", 2800)
    d_tune = cap_warp(rom, runs, "shop_tune", "shop_tune", 2850)
    d_exit = run_emu(rom, runs / "shop_exit", ["--state-in", str(d_buy / "end.sstate"), "--route-str", "10 -;100 down;50 -"])
    make_grid([d_buy / "final.png", d_sell / "final.png", d_tune / "final.png", d_exit / "final.png"],
              out / "05_shops.png", cols=2, zoom=2)


def s_06_town_facilities(rom: str, runs: Path, out: Path) -> None:
    d_clk = cap_warp(rom, runs, "alarm_clock", "alarm_clock", 2600)
    d_rnk = cap_warp(rom, runs, "race_ranking", "race_ranking", 2800, ["--state-out", str(runs / "race_ranking/end.sstate")])
    d_rtbl = cap_warp(rom, runs, "race_table", "race_table", 2850)
    d_talk = cap_warp(rom, runs, "talk_list", "talk_list", 2800)
    make_grid([d_clk / "final.png", d_rnk / "final.png", d_rtbl / "final.png", d_talk / "final.png"],
              out / "06_town_facilities.png", cols=2, zoom=2)


def s_07_save_and_bounty(rom: str, runs: Path, out: Path) -> None:
    d_save = cap_warp(rom, runs, "save_screen", "save_screen", 3200, ["--script", "tools/debug/cardprobe.lua"])
    d_over = cap_warp(rom, runs, "save_overwrite", "save_screen", 3200,
                      ["--sav", "work/saves/base.mcd", "--script", "tools/debug/cardprobe.lua"])
    d_bty = cap_warp(rom, runs, "bounty_info", "bounty_info", 2550)
    confirm = d_over / "confirm.png" if (d_over / "confirm.png").exists() else d_over / "slots.png"
    make_grid([d_save / "slots.png", confirm, d_save / "saved.png", d_bty / "final.png"],
              out / "07_save_and_bounty.png", cols=2, zoom=2)


def _town_group(rom: str, runs: Path, out: Path, sheet_name: str, ids: list[int]) -> None:
    shots = []
    for t in ids:
        name = f"town_{t:02d}"
        d = cap_warp(rom, runs, name, name, 2750)
        shots.append(d / "final.png")
    make_grid(shots, out / f"{sheet_name}.png", cols=2, zoom=2)


def s_08_towns_00_03(rom: str, runs: Path, out: Path) -> None:
    _town_group(rom, runs, out, "08_towns_00_03", [0, 1, 2, 3])


def s_09_towns_04_07(rom: str, runs: Path, out: Path) -> None:
    _town_group(rom, runs, out, "09_towns_04_07", [4, 5, 6, 7])


def s_10_towns_08_11(rom: str, runs: Path, out: Path) -> None:
    _town_group(rom, runs, out, "10_towns_08_11", [8, 9, 10, 11])


def s_11_towns_12_15(rom: str, runs: Path, out: Path) -> None:
    _town_group(rom, runs, out, "11_towns_12_15", [12, 13, 14, 15])


def s_12_world_maps_g24_g26(rom: str, runs: Path, out: Path) -> None:
    d24 = cap_warp(rom, runs, "world_map_g24", "world_map_g24", 2850)
    d25 = cap_warp(rom, runs, "world_map_g25", "world_map_g25", 2850)
    d26 = cap_warp(rom, runs, "world_map_g26", "world_map_g26", 2850)
    ddk = cap_warp(rom, runs, "dock", "dock", 2700)
    make_grid([d24 / "final.png", d25 / "final.png", d26 / "final.png", ddk / "final.png"],
              out / "12_world_maps_g24_g26.png", cols=2, zoom=2)


def s_13_world_maps_g27_g29(rom: str, runs: Path, out: Path) -> None:
    d27 = cap_warp(rom, runs, "world_map_g27", "world_map_g27", 2850)
    d28 = cap_warp(rom, runs, "world_map_g28", "world_map_g28", 2850)
    d29 = cap_warp(rom, runs, "world_map_g29", "world_map_g29", 2850)
    dch = cap_warp(rom, runs, "dialogue_choice", "dialogue_choice", 2600)
    make_grid([d27 / "final.png", d28 / "final.png", d29 / "final.png", dch / "final.png"],
              out / "13_world_maps_g27_g29.png", cols=2, zoom=2)


def s_14_sky_and_battle(rom: str, runs: Path, out: Path) -> None:
    ds0 = cap_warp(rom, runs, "sky_0", "sky_0", 3400)
    ds2 = cap_warp(rom, runs, "sky_2", "sky_2", 3400)
    ds6 = cap_warp(rom, runs, "sky_6", "sky_6", 3400)
    db = cap_warp(rom, runs, "battle_normal", "battle_normal", 3600, ["--state-out", str(runs / "battle_normal/end.sstate")])
    make_grid([ds0 / "final.png", ds2 / "final.png", ds6 / "final.png", db / "final.png"],
              out / "14_sky_and_battle.png", cols=2, zoom=2)


def s_15_battle_panels_1(rom: str, runs: Path, out: Path) -> None:
    bst = runs / "battle_normal/end.sstate"
    if not bst.exists():
        cap_warp(rom, runs, "battle_normal", "battle_normal", 3600, ["--state-out", str(bst)])
    da = cap_panel(rom, runs, "panel_attacks", bst, "35 -", "attacks", "15")
    ds = cap_panel(rom, runs, "panel_bskills", bst, "35 -", "battle_skills", "30")
    dr = cap_panel(rom, runs, "panel_rewards", bst, "35 -", "rewards", "15")
    dl = cap_panel(rom, runs, "panel_levelup", bst, "35 -", "level_up", "15")
    make_grid([da / "f000015.png", ds / "f000030.png", dr / "f000015.png", dl / "f000015.png"],
              out / "15_battle_panels_1.png", cols=2, zoom=2)


def s_16_battle_panels_2(rom: str, runs: Path, out: Path) -> None:
    bst = runs / "battle_normal/end.sstate"
    if not bst.exists():
        cap_warp(rom, runs, "battle_normal", "battle_normal", 3600, ["--state-out", str(bst)])
    rst = runs / "race_ranking/end.sstate"
    if not rst.exists():
        cap_warp(rom, runs, "race_ranking", "race_ranking", 2800, ["--state-out", str(rst)])
    di = cap_panel(rom, runs, "panel_invfull", bst, "35 -", "inventory_full", "15")
    drt = cap_panel(rom, runs, "panel_retire", rst, "40 -", "retire", "15")
    dg7 = cap_panel(rom, runs, "panel_hud_g7", bst, "25 -", "hud_g7", "15")
    dtn = cap_warp(rom, runs, "test_names", "talk_list", 2800, ["--var", "TEST_NAMES=1"])
    make_grid([di / "f000015.png", drt / "f000015.png", dg7 / "f000015.png", dtn / "final.png"],
              out / "16_battle_panels_2.png", cols=2, zoom=2)


def s_17_movie_loop(rom: str, runs: Path, out: Path) -> None:
    # LOOP.STR plays automatically during boot (~360..1920); capture clean logo + 3 captioned frames
    d = run_emu(rom, runs / "movie_loop", ["--route-str", "1950 -", "--shots", "720,960,1260,1620"])
    make_grid([d / f"f{f:06d}.png" for f in (720, 960, 1260, 1620)], out / "17_movie_loop.png", cols=2, zoom=2)


def s_18_movie_s1(rom: str, runs: Path, out: Path) -> None:
    # S1.STR plays on New Game: subtitles (~2950, ~3630, ~6000) and moving logo without エアーズ (~5550)
    d = run_emu(rom, runs / "movie_s1", ["--route-str", "2100 -;6 up;60 -;6 circle;4000 -",
                                         "--shots", "2950,3630,5550,6050"])
    make_grid([d / f"f{f:06d}.png" for f in (2950, 3630, 5550, 6050)], out / "18_movie_s1.png", cols=2, zoom=2)


def s_19_movie_s3_s4(rom: str, runs: Path, out: Path) -> None:
    d3 = cap_warp(rom, runs, "movie_s3", "movie_s3", 3600, ["--shots", "2700,3120"])
    d4 = cap_warp(rom, runs, "movie_s4", "movie_s4", 3600, ["--shots", "3120,3420"])
    make_grid([d3 / "f002700.png", d3 / "f003120.png", d4 / "f003120.png", d4 / "f003420.png"],
              out / "19_movie_s3_s4.png", cols=2, zoom=2)


def s_20_movie_s6_and_role(rom: str, runs: Path, out: Path) -> None:
    d61 = cap_warp(rom, runs, "movie_s6_1", "movie_s6_1", 3900, ["--shots", "3480,3840"])
    d62 = cap_warp(rom, runs, "movie_s6_2", "movie_s6_2", 4200, ["--shots", "3600,4080"])
    make_grid([d61 / "f003480.png", d61 / "f003840.png", d62 / "f003600.png", d62 / "f004080.png"],
              out / "20_movie_s6_and_role.png", cols=2, zoom=2)


def _run_stress_wide(rom: str, runs: Path) -> Path:
    d = runs / "stress_wide"
    if (d / "f004260.png").exists():
        return d
    # Cold boot with stress_wide.mcd:
    # 2030: title -> Load (cursor down -> circle? Wait: on occupied card, title opens on Load!)
    # 2030 + 6 circle -> Load menu (~2750 shows WWWWWW slot!); 2836 + 6 circle -> loads town dock (~3600)
    # 3680 + 6 triangle -> Main Menu (~3740); 6 circle -> Items (~3810, shows Flute of Happiness qty 99!)
    # 6 cross -> back (~3870); 3x down + circle -> Status (~4020, shows WWWWWW/MMMMMM Lv 99 Air 999999 Fame 99!)
    # 3x circle -> Spec (~4220, shows Sparrow Beak F+/R+!)
    route = (
        "2030 -;6 circle;780 -;"              # f~2810: Load slot screen (WWWWWW)
        "6 circle;850 -;"                     # f~3666: Town dock loaded
        "6 triangle;60 -;"                    # f~3732: Main Menu root
        "6 circle;60 -;"                      # f~3798: Items (widest names + qty 99)
        "6 cross;50 -;"                       # f~3854: back to Main Menu
        "6 down;15 -;6 down;15 -;6 down;15 -;"
        "6 circle;60 -;"                      # f~3983: Status (WWWWWW/MMMMMM, Lv 99, Air 999999, Angry Double Shot)
        "6 circle;30 -;6 circle;30 -;6 circle;60 -"  # f~4121: Total Spec (Sparrow Beak F+/R+)
    )
    return run_emu(rom, d, ["--sav", "work/saves/stress_wide.mcd", "--route-str", route,
                            "--shots", "2780,3790,3975,4115,4260"])


def s_21_stress_wide_menus(rom: str, runs: Path, out: Path) -> None:
    d = _run_stress_wide(rom, runs)
    make_grid([d / "f002780.png", d / "f003790.png", d / "f003975.png", d / "f004115.png"],
              out / "21_stress_wide_menus.png", cols=2, zoom=2)


def s_22_stress_wide_crops(rom: str, runs: Path, out: Path) -> None:
    """Zoomed 2x crops of every name/number field on stress_wide (Load, Items, Status, Spec)."""
    d = _run_stress_wide(rom, runs)
    crops = [
        (d / "f002780.png", (0, 24, 320, 120)),   # Load screen slot bar (WWWWWW + date)
        (d / "f003790.png", (152, 24, 168, 176)), # Items list widest names + qty 99
        (d / "f003975.png", (0, 24, 320, 176)),   # Status WWWWWW/MMMMMM + Lv99 + Air 999999 + God Skills
        (d / "f004115.png", (144, 16, 176, 176)), # Spec equipped widest part names
    ]
    tiles = []
    for p, box in crops:
        im = Image.open(p).convert("RGB").crop((box[0], box[1], box[0] + box[2], box[1] + box[3]))
        im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        tiles.append(im)
    tw = max(t.width for t in tiles)
    th = max(t.height for t in tiles)
    pad = 6
    canvas = Image.new("RGB", (2 * tw + pad, 2 * th + pad), (48, 0, 48))
    for i, t in enumerate(tiles):
        r, c = divmod(i, 2)
        canvas.paste(t, (c * (tw + pad), r * (th + pad)))
    canvas.save(out / "22_stress_wide_crops.png")


def s_23_stress_short_and_late(rom: str, runs: Path, out: Path) -> None:
    route_short = (
        "2030 -;6 circle;780 -;"              # f~2780: Load slot screen (A)
        "6 circle;850 -;"                     # Town dock
        "6 triangle;60 -;"                    # Main menu
        "6 circle;60 -;"                      # f~3790: Items (qty 1)
        "6 cross;50 -;"
        "6 down;15 -;6 down;15 -;6 down;15 -;"
        "6 circle;60 -"                       # f~3975: Status (A/I/W/M Lv 1 Air 0 Fame 0)
    )
    ds = run_emu(rom, runs / "stress_short", ["--sav", "work/saves/stress_short.mcd", "--route-str", route_short,
                                              "--shots", "2780,3790,3975"])
    route_late = "2030 -;6 circle;780 -;6 circle;850 -;6 triangle;60 -"
    dl = run_emu(rom, runs / "stress_late", ["--sav", "work/saves/stress_late.mcd", "--route-str", route_late])
    make_grid([ds / "f002780.png", ds / "f003790.png", ds / "f003975.png", dl / "final.png"],
              out / "23_stress_short_and_late.png", cols=2, zoom=2)


def _dlg_crop_sheet(rom: str, runs: Path, out: Path, sheet_name: str, town: int, script_ids: str,
                    extra: list[str] | None = None, limit: int = 6) -> None:
    args = [
        "--script", "tools/debug/strview.lua",
        "--var", f"TOWN={town}", "--var", f"SCRIPT_IDS='{script_ids}'",
        "--frames", "6500",
    ]
    if extra:
        args.extend(extra)
    d = run_emu(rom, runs / sheet_name, args)
    shots = sorted(d.glob("scr_*.png"))[:limit]
    if not shots:
        raise RuntimeError(f"{sheet_name}: no scr_*.png captured in {d}")
    # Dialogue text box crop (0, 152, 320, 88) at --zoom 2, 2 cols -> 1280 px wide!
    make_grid(shots, out / f"{sheet_name}.png", cols=2, zoom=2, crop=(0, 152, 320, 88))


def s_24_dlg_crop_intro(rom: str, runs: Path, out: Path) -> None:
    _dlg_crop_sheet(rom, runs, out, "24_dlg_crop_intro", 0, "100,101,102", limit=6)


def s_25_dlg_crop_names_choices(rom: str, runs: Path, out: Path) -> None:
    _dlg_crop_sheet(rom, runs, out, "25_dlg_crop_names_choices", 0, "128,131,219",
                    extra=["--var", "MARKER_NAMES=1"], limit=6)


def s_26_dlg_crop_mid_late(rom: str, runs: Path, out: Path) -> None:
    _dlg_crop_sheet(rom, runs, out, "26_dlg_crop_mid_late", 5, "107,108,178", limit=6)


SHEETS = {
    "01_title_and_options": s_01_title_and_options,
    "02_museum_and_name_entry": s_02_museum_and_name_entry,
    "03_main_menu_and_items": s_03_main_menu_and_items,
    "04_news_and_calendar": s_04_news_and_calendar,
    "05_shops": s_05_shops,
    "06_town_facilities": s_06_town_facilities,
    "07_save_and_bounty": s_07_save_and_bounty,
    "08_towns_00_03": s_08_towns_00_03,
    "09_towns_04_07": s_09_towns_04_07,
    "10_towns_08_11": s_10_towns_08_11,
    "11_towns_12_15": s_11_towns_12_15,
    "12_world_maps_g24_g26": s_12_world_maps_g24_g26,
    "13_world_maps_g27_g29": s_13_world_maps_g27_g29,
    "14_sky_and_battle": s_14_sky_and_battle,
    "15_battle_panels_1": s_15_battle_panels_1,
    "16_battle_panels_2": s_16_battle_panels_2,
    "17_movie_loop": s_17_movie_loop,
    "18_movie_s1": s_18_movie_s1,
    "19_movie_s3_s4": s_19_movie_s3_s4,
    "20_movie_s6_and_role": s_20_movie_s6_and_role,
    "21_stress_wide_menus": s_21_stress_wide_menus,
    "22_stress_wide_crops": s_22_stress_wide_crops,
    "23_stress_short_and_late": s_23_stress_short_and_late,
    "24_dlg_crop_intro": s_24_dlg_crop_intro,
    "25_dlg_crop_names_choices": s_25_dlg_crop_names_choices,
    "26_dlg_crop_mid_late": s_26_dlg_crop_mid_late,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=DEFAULT_ROM)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--resume", action="store_true", help="skip sheets newer than the ROM")
    ap.add_argument("sheets", nargs="*", help="subset of sheet IDs to run (default: all 26)")
    args = ap.parse_args(argv)

    out = (ROOT / args.out).resolve()
    runs = out / "_runs"
    out.mkdir(parents=True, exist_ok=True)
    rom_bin = Path(args.rom)
    if not rom_bin.is_absolute():
        rom_bin = ROOT / rom_bin
    if rom_bin.suffix.lower() == ".cue":
        bin_path = rom_bin.with_suffix(".bin")
        rom_mtime = bin_path.stat().st_mtime if bin_path.exists() else rom_bin.stat().st_mtime
    else:
        rom_mtime = rom_bin.stat().st_mtime

    todo = args.sheets or list(SHEETS)
    for name in todo:
        if name not in SHEETS:
            sys.exit(f"unknown sheet {name!r}; choices: {', '.join(SHEETS)}")

    if args.resume:
        filtered = []
        for name in todo:
            png = out / f"{name}.png"
            if png.exists() and png.stat().st_mtime > rom_mtime:
                print(f"skip {name} (newer than ROM)", flush=True)
            else:
                filtered.append(name)
        todo = filtered

    if not todo:
        print("tour: all requested sheets are up to date")
        return 0

    # Ensure prerequisite states (battle_normal, race_ranking) run first if panels are requested
    first_wave = [n for n in ("06_town_facilities", "14_sky_and_battle") if n in todo]
    rest = [n for n in todo if n not in first_wave]
    # Also ensure 21 runs before 22 so they share _runs/stress_wide cleanly
    if "21_stress_wide_menus" in rest and "22_stress_wide_crops" in rest:
        first_wave.append("21_stress_wide_menus")
        rest.remove("21_stress_wide_menus")

    failed = []

    def run_one(name: str) -> tuple[str, str | None]:
        try:
            SHEETS[name](args.rom, runs, out)
            return name, None
        except Exception as exc:
            return name, str(exc)

    for wave in (first_wave, rest):
        if not wave:
            continue
        with ThreadPoolExecutor(min(args.jobs, len(wave))) as pool:
            for name, err in pool.map(run_one, wave):
                if err:
                    print(f"FAIL {name}: {err}", flush=True)
                    failed.append((name, err))
                else:
                    print(f"ok   {name}", flush=True)

    if failed:
        print(f"\ntour: {len(failed)}/{len(todo)} failed", file=sys.stderr)
        return 1
    print(f"\ntour: {len(todo)}/{len(todo)} ok -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
