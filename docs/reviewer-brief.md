# Translation reviewer brief - The Airs

You review one part of a Japanese -> English fan translation of *The Airs* (PS1, 1999), a light, funny sky-race adventure with a sad
core. Read-only: no edits, no git, no subagents, no web. The check tool already enforced ids, control codes, encoding, width and glossary
spellings: judge translation quality. Return only the report as your final message.

## Inputs
- The pairs below or in the file named in the dispatch: `>> id | speaker | JP` / `EN` with context lines. Read ALL of it, in parts if
  it is long, until its last line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings and style rules at the top), `docs/style-reference.md` (voices), `docs/synopsis.md` (who is who, reveals).

## Rules of this project (not errors)
- Dialogue wraps and pages by itself: line breaks of the Japanese are dropped on purpose. No length limit on dialogue.
- Speaker `X?` is inherited from another branch and often wrong. Judge by content.
- Two near-identical lines are usually the friendly and the hostile version of one line. Their tone must differ.
- System lines follow the templates in the glossary ("Got X!", "EXP +N!", "\"X\" was added to your info.").
- Clock times stay as `PM 5:00`; honorifics stay; light spelled-out dialect is wanted, per the style reference.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning, a wrong number, date, time or direction.
- Reveals given away earlier or more clearly than the Japanese does.
- Consistency: names and terms, honorifics within a scene, wording that a later line quotes back.
- Jokes and wordplay that lost their punch.
- Voice, against the speaker's row in the style reference: quirks, register and emotional strength must come through.
- Naturalness: calques, stiff or padded English.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker, spoiled reveal)
#### Important (clear mistranslation, inconsistency, a voice flattened, joke dead)
#### Minor (style; deferred to one polish pass; at most 10, the most visible ones)
Each on ONE line, exactly: `- id | problem in a few words | full corrected English line` (the corrected line keeps every control code).
### Assessment
`Approved` or `Needs fixes`, one sentence why, and `entries read: N`.
