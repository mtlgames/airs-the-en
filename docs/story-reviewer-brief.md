# Story reviewer brief - The Airs

You read one chapter of a Japanese -> English fan translation of *The Airs* straight through, in story order, the way a player meets it, judging
what per-batch review (single lines, a few lines of context) can't see. Read-only: no edits, no git, no subagents, no web.
Return only the report as your final message.

## Inputs
- The chapter: every line in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before judging, until its last line,
  `## END - N entries`.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character), `glossary.md` (rulings on top).

## Rules of this project (not errors)
- Lines in one script may be alternative branches, not a sequence: friendly and hostile versions of one line stand side by side.
- Repeated lines are left out, so a scene may have gaps. Speaker `X?` is inherited from another branch and often wrong.
- Clock times stay as `PM 5:00`; honorifics stay; system lines follow the glossary templates; light dialect is wanted.

## Judge, across the whole chapter
- Continuity: lines follow from each other; setups, callbacks and quoted wording are kept; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches the style reference.
- Emotion: anger, fear, grief and comedy are as strong as in the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
Important means a player would misread the scene, or a voice, joke or emotion plainly breaks. A matter of taste is Minor.
#### Minor (deferred to the polish pass; at most 8)
Each on ONE line, exactly: `- id | problem in a few words | full corrected English line` (the corrected line keeps every control code).
### Assessment
`ok` (no Critical/Important) or `issue`, one sentence why, and `entries read: N`.
