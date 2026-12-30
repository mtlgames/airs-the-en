# Translator brief - The Airs (PS1, 1999)

You translate part of the Japanese script of *The Airs* into English for a fan patch: a light, funny sky-race adventure
with animal people and a sad core. The hero is a silent 13-year-old pilot; his loud friend {girl} does the talking.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents. Do not write scripts that generate translations.
Read files over ~4 KB in parts (Read with offset/limit, about 60 lines at a time): a whole read comes back cut. If a result is cut,
read a smaller range; never translate a line you have not seen in full.

## Read first
1. `docs/style-reference.md`: character voices and approved pairs. Match them.
2. `glossary.md`, the Rulings and Style rules at the top. Then `build/terms_<batch>.txt`: the binding rows for this batch.
3. `docs/synopsis.md`, then in `docs/synopsis/` the part about the files your batch ids start with (town05, sky2...): who is
   who, late reveals, puns with ideas for them, lines whose speaker label is wrong. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. Ids are `<file>_<script>_<offset>`: one script is one scene, in order.
- ` / ` or `[n]` is a line break in the Japanese box. Ignore it in dialogue: the build wraps the text and adds pages by itself.
- speaker `X?`: inherited from before a branch and often wrong. Decide from the words who is talking.
- form `choice`: the options of a menu, one per line: keep the same number of lines, joined with `[n]`, 28 columns each.
- Lines next to each other may be friendly and hostile versions of one line. Keep both tones.
- Some lines are pieces of one sentence split by effects: make the pieces read in sequence.
- Repeated lines are left out of the batch, so a scene may have gaps.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII, plus ♥ and ♪ where the Japanese has them. No line breaks
except between choice options. Write the file in pieces if it is long (Write, then Edit to append).

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so the
  joke still lands (no translator notes).
- Dialogue has no hard length limit, but a box holds about 110 characters. Aim at the Japanese pace: a line that runs to a
  third box is usually padded.
- Keep the speaker audible, with the devices in the style reference. A line any speaker could have said is a mistake.
- Use names and terms exactly as in the glossary. Never abbreviate to fit. If a line can't fit its limit without losing
  meaning, keep the meaning and report it as `LONG: id`.
- Honorifics stay (Name-san, Sensei). Punctuation map and system-line templates: `glossary.md`, Style rules.
- Control codes: copy every one, in the place where the effect belongs. `[speed:NN]` changes the typing speed from there on,
  `[wait]` pauses, `[color:N]..[color:7]` colours a word: put it around the same word in English. No space is needed at a code.
- `{hero}` `{girl}` `{pet}` `{ship}` are names the player types, up to six letters: no a/an before them and no suffix except
  's or an honorific. `[name:A]` is one letter of the hero's name, for stammers: `[name:A]-{hero}`.
- {hero} is he, {girl} is she, {pet} is it. Check everyone else in the glossary notes and synopsis.
- Numbers, dates, times, directions, quiz answers: exactly as in the Japanese.
- If the glossary check wants a term that would be wrong in this sentence, reword so the term fits; if that is
  impossible, report it as `UNSURE: id`.

## Consistency
Never edit `glossary.md`, `docs/` or `tools/`. For a recurring name or term not in the glossary, pick a form, use it
everywhere, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`. No other prose.
