# Graphics text survey (Phase 1)

Complete static sweep of all 108 `CDIMG.BIN` entries (`op0`/`op3` VRAM textures = **58 unique textures** after SHA-1
deduplication), all `entry[97]` screens (7), all `entry[50]` portraits (32), all `entry[52]` backgrounds/maps (64),
EXE LZSS graphics blocks, and all `*.STR` movies, verified with `ocr_jp.py` + direct visual inspection.

Per decision **D5**, all Japanese graphics text is in scope for English redraws in Phase 6 (and re-import in Phase 7).

## 1. Global / Menu / Title / HUD Textures (9 unique textures)

| # | Screen / Role | Source (RAM / CDIMG) | Copies | Format & Size | Japanese text present | Notes |
|---|---|---|---|---|---|---|
| G1 | Title screen | `CDIMG` `entry[97]` `sub[0]` (sec `2082` + `0x80`, LZSS) | 1 | 320×240 8bpp + 512 B CLUT | `エアーズ` subtitle over `"THE AIRS"` logo | Menu options (`New Game`, `Load`, `Option`) are already English. Per D5, remove/adjust `エアーズ` or check if official logo keeps it. |
| G2 | Global HUD / Status / Spec / Race / Save labels | `CDIMG` `entry[1]+57` (sec `2219`, LZSS -> VRAM `832,0`) | 1 | 512×256 4bpp | `情報 重量 硬度 運 抵抗 属性 以上 俊敏度 攻撃 入手 旋回能力 整理 熟練度 覚醒度 最高速 機動性 店情報 表面積 馬力 直感 精神力 武器性能 右左T 操縦性能 破壊力 動け 装填速度 攻撃属性 修理 修得 着陸 情報交換 ゴッドスキル ない！ つかう ステータス トータルスペック フロントパーツ リヤパーツ キャノピー 経験値 特殊武器 装填補助 想い出す エンジン 第 チェックポイント 区間順位 アイテム 総合 浮空機 名前 日時分位 ストック ごうけい いまのじかん おきるじかん すすめる もどる セット いまのレベル エクイップ 装着しますか はい いいえ 曜日月...` | Also contains both custom bitmap fonts (top-left 248 glyphs + bottom-right 8×8 font) — do NOT overwrite font regions! |
| G3 | Global Town Action Menu labels | `CDIMG` `entry[1]+69` (sec `2231`, LZSS -> VRAM `960,192`) | 1 | 256×256 4bpp (top 64 px used) | `売る 買う 浮空 改造 話す 出る 寝る 戻る 新聞 チューン パーツ スロット 交換 景品 セーブ 土屋 からだ屋 暗黒屋 掲示板 レース速報 天空日記 浮空戦記 情報一覧` | Clean white-on-black 4bpp sprites. |
| G4 | Status / Calendar / Garage / God Skill labels | EXE `0x800AC378` (file `0x09CB78`, LZSS) | 1 | 256×136 4bpp | `カレンダー コンフィグ ステータス イベント そのままランク別に 過去の内容を分ける 次のLVまで スタート時刻 ゴール時刻 フロントパーツ 装着武器 リヤパーツ エンジン キャノピー つぎのLVまで にんき ゴッドスキルコマンド 内容を見る 空 浮空機種類 店情報 数 名前 その他 GP つかう` | Decompressed to `0x80160000` at `0x80022108`. |
| G5 | Town Cannonball / Race Result labels | `CDIMG` `entry[2]+0` (LZSS -> VRAM `448,256`) | **16 copies** (`e2,e4,...,e32` `+0`) | 512×256 4bpp | `第 パイロット 総浮空時間 通過タイム 通過CP 浮空機` (below English `SEE YOU NEXT CANNONBALL`) | Must patch all 16 identical copies across town entries! |
| G6 | Town Alarm Clock UI | `CDIMG` `entry[2]+130` (LZSS -> VRAM `384,0`) | **16 copies** (`e2..e32` last op0) | 256×256 4bpp | `いまのじかん ▶すすめる ◀もどす / おきるじかん ○セット ×もどる / AM PM 目覚し時計` | Must patch all 16 identical copies across town entries! |
| G7 | Sky / Flight / Battle HUD status & altitude | `CDIMG` `entry[34]+80` (LZSS -> VRAM `832,256`) | **7 copies** (`e34,e36,e38,e40,e42,e44,e46` `+80`) | 512×256 4bpp | `機銃暴走!`, `睡魔 熟睡 頭痛 吐き気 麻痺 近視 忘却 しびれ 暴走 気絶 寒気 悪寒 しもやけ 冷凍 凍傷`, `2時間経過…`, `俊敏 熟練 精神 運 覚醒`, `危低 天高 低空 中空 高空`, `オフィシャルの修理完了!!`, `航行不能` | Must patch all 7 identical copies across sky entries! |
| G8 | Option Key Config popup & Museum controls overlay | `CDIMG` `entry[97]` `sub[5]` (LZSS) | 1 | 256×248 4bpp | `メニュー 上昇 下降 キャンセル/減速 決定/加速` | **Verified** live on Option -> Key Config (`work/qa/recon_option/final.png`). Bottom bars (`TURN`, `STOP`, `WINDOW ON/OFF`) are already English. |
| G9 | Tapler Museum screen | `CDIMG` `entry[97]` `sub[6]` (LZSS) | 1 | 320×240 8bpp + 512 B CLUT | `展示浮空機`, `機`, `準備中`, `鑑賞No.` | `MUSEUM`, `SELECT`, `CONTINUE`, `TITLE RETURN` are already English. |

## 2. Town Location Banner Sheets (14 unique textures, 256×48 4bpp -> VRAM `832,208`)

Every town loads a `256×48` 4bpp sheet of location names (**verified** via `work/gfx_town_banners_sheet.png`):

| # | CDIMG source | Copies | Japanese location names |
|---|---|---|---|
| G10 | `e2+s114` (also `e30+s109`, `e32+s114`) | 3 | `ドック`, `ショッピングモール`, `ミルクハウス`, `土屋`, `大会施設`, `自分の家`, `エッジの工房`, `中央広場`, `アムル孤児院`, `学校`, `自分の部屋` |
| G11 | `e4+s111` | 1 | `ドック`, `ショッピングモール`, `ミルクハウス`, `土屋`, `パンサーカンパニー`, `マッキンパーク`, `イベントホール`, `カジノ` |
| G12 | `e6+s108` | 1 | `ドック`, `迷いの林`, `ミルクハウス`, `長老の家` |
| G13 | `e8+s106` | 1 | `ドック`, `ショッピングモール`, `ミルクハウス`, `土屋`, `大会施設`, `パーティールーム`, `ナイトラベル`, `VIPルーム` |
| G14 | `e10+s110` | 1 | `ドック`, `ボロボロの神殿`, `怪しげな建物`, `朽ちた宮殿` |
| G15 | `e12+s107` | 1 | `ドック`, `ショッピングモール`, `ジェニファーカフェ`, `土屋`, `大会施設`, `楽器屋`, `カラカラの畑`, `ワイルドボウの家` |
| G16 | `e14+s109` | 1 | `ドック`, `ショッピングモール`, `ミルクハウス`, `土屋`, `大会施設`, `見世物小屋` |
| G17 | `e16+s108` | 1 | `ドック`, `ショッピングモール`, `ミルクハウス`, `土屋`, `大会施設`, `占い屋`, `ゲンの家`, `ローウェイの屋敷`, `ミニカジノ`, `飛交易公司` |
| G18 | `e18+s107` | 1 | `ドック`, `ショッピングモール`, `ミルクハウス`, `土屋`, `魔法学校`, `占い屋`, `地主の家` |
| G19 | `e20+s105` | 1 | `ドック`, `ツタのはえた家`, `楽園の池` |
| G20 | `e22+s107` | 1 | `ドック`, `ショッピングモール`, `ミルクハウス`, `土屋`, `大会施設`, `占い屋`, `スパルタン城`, `闘牛場`, `隠し部屋`, `リーラ城` |
| G21 | `e24+s92` | 1 | `ドック`, `静かな小屋` |
| G22 | `e26+s108` | 1 | `ドック`, `ショッピングモール`, `ミルクハウス`, `土屋`, `空軍本部`, `国営監獄`, `茶の広場` |
| G23 | `e28+s109` | 1 | `ドック`, `マーケット`, `ライネスの部屋`, `土屋`, `占い屋` (×2) |

## 3. World Map / Air Layer Explanation Slides (`entry[52]`, 6 unique textures)

Stored uncompressed in `CDIMG.BIN` dynamic slot 52 (`256×216` 8bpp + 512 B CLUT at `+0xD800`, packing a 320×160 view
where columns `256..319` wrap into the bottom-left strips):

| # | CDIMG source | Sector | Japanese labels |
|---|---|---|---|
| G24 | `entry[52]` `#47` | `1540` | `中空層`, `ラフラン`, `サウスアイランド` |
| G25 | `entry[52]` `#48` | `1568` | `中空層`, `サウスアイランド`, `ビアラ` |
| G26 | `entry[52]` `#49` | `1596` | `高空層`, `中空層`, `ヤプンヤ`, `ビアラ` |
| G27 | `entry[52]` `#50` | `1624` | `高空層`, `ヤプンヤ`, `ロッパンド` |
| G28 | `entry[52]` `#51` | `1652` | `高空層`, `低空層`, `ウエルカンド`, `ロッパンド` |
| G29 | `entry[52]` `#52` | `1680` | `高空層`, `低空層`, `ハイソヒルズ`, `ウエルカンド` |

### Redraws (phase 6)

All 29 are redrawn: one table per sheet in `gfx/<name>.tsv`, drawn by `tools/gfx.py render` with `tools/pixelfont.py`. The
two 320x240 screens (G1, G9) keep their 512 B CLUT after the pixels, not before. The two status cells left
unread at first are 次 "next" at 72,128 (now `>>`, the only thing that fits 8 px; no captured screen draws it) and a
multiplication sign at 104,128, which is no text and stays.

`python -X utf8 tools/gfx.py render` also runs the skill's `rectcover.py` rule: strokes that leave a box must land in another
redrawn box. The two places listed in `NEIGHBOURS` run into art that stays (the `LV` beside 次の, the frame beside 分).

`render` and `tests/test_gfx.py` also hold every label to `glossary.md`, so a term changed in the script fails here until its sign
follows (`大会施設` said Race Facilities on six banners after the script had moved to "race center"). Names too long for one line
of a 16 px box stand in two small lines: Edge's Workshop, Amur's Orphanage, Panther Company, Fei Trading Company, Earth Shop,
Dark Shop.

The status sheet also holds the menu font. Six marks the English never uses are redrawn as letter pairs for the default
names (`tools/names.py`, `font.md`).

Abbreviated because the game's cut-out rectangle is too narrow; per D4 phase 7 widened four descriptors in `0x800A3758`
(file `0x093F58`, stride 8):
- Sprite `244` (`0x0F4`): `Hard` -> **`Hardness`** (`status` `216,128 39×16`, `tp=0x0D`; `216+39=255` avoids 8-bit `u` wrap).
- Sprite `252` (`0x0FC`): `Luk` -> **`Luck`** (`status` `480,16 24×16`, `tp=0x0E u=224,v=16`).
- Sprite `360` (`0x168`): `Qty` -> **`Count`** (`status` `208,160 28×16`, `tp=0x0D`; old `garage` `200,96 16×16` cleared).
- Sprite `625` (`0x271`): `CPs` -> **`Checkpoints`** (`race` `192,184 52×14`, `tp=0x17 w=52`).
Remaining abbreviations (`F.Under`, `R/L/U`, `d/h/m`, `mo.`, `W/E/A/L`, `S/G/Sh`, `No.`) are genuinely constrained by
adjacent brackets, icons, or numeric columns on screen. Boxes without a captured rectangle (race labels, the 32x32 battle
words, `OFFICIAL REPAIR DONE!!`) must be checked in the emulator in Phase 8.

## 3b. EXE Sprite-Record UI Labels (Phase 7 additions, per D5)

Not tile sheets, so `tools/gfx.py` does not draw them; they are hardcoded sprite-record arrays or instructions in
`SLPS_019.16` patched directly by `tools/insert.py`:

| # | Screen / Role | Source (EXE file / RAM) | Original Japanese | Replacement | Method |
|---|---|---|---|---|---|
| S1 | Name Entry button legend | `0x0B24A8` (`0x800C1CA8`), 37 × 6 B `0x80xx` | `○けってい ×もどる △もとに...` | `○SELECT ×DELETE △DEFAULT □RANDOM START:OK` | Native `0x8000` 8×8 font |
| S2 | Main menu (`menu_root`) vibration label | `0x09E4A8` (`0x800ADCA8`), 8 × 6 B `0xF0xx` (`flags=0x0490`) | `バイブレーション` | `Vibration` | Narrow strip (`x=0x0A` left-aligned with `R1`/`ON`) |
| S3 | Calendar left-panel header (`menu_calendar`) | `0x09A8F8`/`0x09A8FC`/`0x09AA98` (`0x800AA0F8`/`FC`/`0x800AA298`) | `水 の 月` (`0x801E` + `0xF0FB`) | `W mo.` | Reuses `sid 217` (`0x00D9` `mo.`) from `status.png`, clears `0x801E` |
| S4 | Occupied save-slot date (`save_screen`/`title_load`) | `0x013604`/`0x013614` (`0x80022E04`/`0x80022E14`) | `の月` (`0xF02E`/`0xF0FB`) | `mo.` | Narrow strip `"mo."` in the two consecutive sprite slots |
| S5 | Race results checkpoint names | `0x099F38..0x09A15F` (`0x800A9738..0x800A995F`), 5 × 8 × 6 B `0xF0xx` | `サウスアイランド`, `ビアラ`, `ヤプンヤ`, `ロッパンド`, `ウエルカンド` | `South Island`, `Biara`, `Yapunya`, `Roppand`, `Welcand` | Narrow strips |

## 4. Confirmed English / No-Text Graphics & FMVs

- **`entry[97]` `sub[1..4]`**: Aquariu Arts, Nexece, Pack-In-Soft / Victor logos, and the **OPTION** screen background
  (`Key Config`, `Sound`, `Color`, `Vibration`, `OPTION end`) — **already 100% English** (**verified** live in
  `work/qa/recon_option/final.png`; note that hovering `Key Config` overlays the Japanese button legend from **G8**
  above).
- **`entry[50]` `#0..31`** (32 character dialogue portraits): **0 Japanese text** (**verified** via OCR + render).
- **`entry[52]` `#0..46`, `#53..63`**: room/location illustrations with no Japanese UI labels (**verified** via OCR +
  sheet inspection).
- **`entry[34]` `+22`**: sky course markers (`START point`, `CP`) — already English (**verified** visually).
- **`entry[49]` `+0/+13`**: battle/effect character sprites — no text (**verified** visually).
- **`*.STR` FMVs**: `ALLMOV.STR`, `LOOP.STR`, `ROLE.STR`, `S1.STR`, `S3.STR`, `S4.STR`, `S6_1.STR`, `S6_2.STR`
  (`S777.STR` = `S6_1.STR`). All are 320×240 15 fps MDEC + 37.8 kHz stereo XA audio.
  - **Wrong in phase 1:** `S1`, `S3`, `S4`, `S6_1`, `S6_2` and `LOOP` do carry Japanese text. Found and replaced in phase 6:
    `movies.md` (with the `エアーズ` in the moving logo of `S1` and `LOOP`). `ROLE.STR` is English. No movie has speech.
  - **Follow-up:** verify whether `e1_s74` (`12,180 B` boot VRAM upload) or `e2_s105`/`e2_s115` contain any small
    unflagged labels during the Phase 5 marker tour.
