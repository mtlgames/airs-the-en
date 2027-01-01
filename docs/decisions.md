# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers in the harness prompt, not from a question about this game.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-30 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-30 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-30 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-30 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first, abbreviate only as a flagged last resort (the owner wasn't asked) |
| D5 | 2026-12-30 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the Japanese logo stays only if it has no official English version |
| D6 | 2026-12-30 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint |
| D7 | 2026-12-30 | Existing saves or savestates | user supplies, none | None: build the debug tool |
| D8 | 2026-12-30 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py`; replaced by D13 |
| D10 | 2026-12-30 | Remarks on the 13-year-olds' bodies, groping gags | literal, tone down | Toned down so the joke still works (agent's default, the owner wasn't asked); listed in `glossary.md` Rulings |
| D11 | 2026-12-30 | Japanese text inside the movies | redraw in place, caption in the black bar, leave | Burned-in subtitles replaced in place; the opening's title cards and flashing words stay as art and get English captions in the black bar (agent's default, the owner wasn't asked): `docs/re/movies.md`. The logo's `エアーズ`: see D12 |
| D12 | 2026-12-31 | Two leftovers against D5 in the movies: one flashing word in the opening (frames 722-734); `エアーズ` in the moving logo | leave both, owner supplies a reading, redraw the logo | No exception left, D5 holds: the word was read (繁殖, "Breeding") and has its caption; `エアーズ` is painted out of the moving logo as on the title screen |
| D9 | 2026-12-30 | Publishing | agent publishes, owner publishes | The run ends at a built, verified release zip: no `gh release create`, no change to the repo's visibility |
| D13 | 2026-12-31 | Review agent (phase 7 onward) | keep D8 (codex), use harness setting (`claude:claude-sonnet-5-6`) | `claude:claude-sonnet-5-6`, through the skill's `review_agent.py` — set by the harness prompt, which explicitly overrides `docs/decisions.md` D8 (replaces D8) |
| D14 | 2026-12-31 | Name Entry starting tab | Hiragana (JP default), ABC tab (page 2) | Open on the ABC tab (`0x34668`/`0x34718`), keeping L1 access to Hiragana and Katakana (agent's default per Phase 7 review Minor 4; the owner wasn't asked) |
| D15 | 2026-12-31 | Update passed Phase 2 `check` in `docs/status.json` (`--sav-route`) | keep `340 -;6 circle` (fails on EN due to 1-frame boot-read shift `f=1173->1174` against Load's memory-card polling window), update to `800 -;6 circle` (passes 3/3 on both JP and EN discs) | Approved for the owner by MTL Bot (2026-12-31): `docs/status.json` Phase 2 `check` and `AGENTS.md` both use `--sav-route "2030 -;6 circle;800 -;6 circle;850 -"` |
| D18 | 2027-01-01 | Ship v1.0 after the font fix | full visual re-tour, skip it | Owner: skip the re-tour, publish v1.0, then clean up (replaces D9 for this release) |
| D17 | 2027-01-01 | Dialogue font stroke weight | n/a (user report) | One consistent weight: every letter stem in `tools/latin.py` is 1 px |
| D16 | 2026-12-31 | Raise `MAX_CARRY_MB` in `tools/release.py` (`patchaudit.py`) for subtitled STR movies | keep `16 MB` (requires dropping burned-in STR movie subtitles or building a runtime PS1 MDEC subtitle overlay), raise `MAX_CARRY_MB` to `96` | **`96`, approved by the owner on 2027-01-01 for this game only** — `patchaudit.py` on `TheAirs_EN_v1.0.xdelta` (65.1 MB) reports `0.0 MB` original data verbatim and `85.5 MB` (`89,649,297 B`) carried: `39.8 MB /ALLMOV.STR`, `10.1 MB /S6_2.STR`, `9.5 MB /S777.STR`, `9.5 MB /S6_1.STR`, `7.6 MB /S1.STR`, `4.3 MB /LOOP.STR`, `2.2 MB /CDIMG.BIN`, `1.5 MB /S3.STR`, `~1.0 MB /S4.STR`. All movie changes come from `tools/movies.py` (D11/D12, 118,151 sectors across built-in duplicate disc copies: `31.5 MB` Mode 2 Form 1 EDC/ECC parity alone + `~52 MB` re-encoded English subtitle/logo macroblocks; untouched video macroblocks keep their original bits) |
