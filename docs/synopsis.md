# Synopsis - The Airs

Read this page, then the section on your files in `docs/synopsis/` (named after the files it covers). `glossary.md` wins on
every spelling. File order below is story order. `python tools/batches.py chapters` reads the `scripts:` lines.

## The world

Floatia is a sky world of floating continents, held up by the ore gravite and a magnetic field that the sky fish make.
Its people are animals (dogs, bulls, tigers, pandas, hyenas...). Four layers: Low Sky, Mid Sky, High Sky and, below the
clouds, the Danger Sky. Every ten years the Panther Company runs the Sky Cannonball, a race of about two months from
Lafran round five checkpoints to Haiso Hills. A team must hand in a sky fish at each checkpoint.

## Who is who
- **{hero}** (default Tigaro), m, just 13, silent except for choices. Mechanic and pilot from Welcand, son of Azathos Lovect.
- **{girl}** (default Airan), f, 13, orphan, his childhood friend and navigator. Loud, bossy, warm; half in love with him.
- **{pet}** (default Picky), their flying squirrel. Only squeaks. **{ship}** (default Tapler Jr), the skycraft.
- **Sawaran**, his mother. **Raoul**, old mechanic; **Edge**, his boy apprentice. **Director Amur** runs the orphanage; toddler
  **Kanro** lives there. **Dripolly-sensei**, teacher.
- **Gou, Shiki, Sen (f), Juu, Sui**: rival gang from the same orphanage. Juu and Sui are brothers.
- **Dorozov P. McIntyre**, 113th chairman of the Panther Company, a hyena; **Apode**, his hippo henchman; **Leopold**, his old
  retainer. Checkers and Panther staff are all of the Hyena Clan, look alike and are named something + "-mit".
- **Quasar**, ten-year champion, flies for Panther. **Raines Matthew** (f), 113th head of the Matthews on Fortress Island, chief
  of the Hastron Air Corps, called a sky pirate by Panther. **Leila**, her daughter.
- Racers: **Wild Boy** (wrestler, sister **Jennifer**), **Cantar** (bull, camp matador), **Muhada** (elephant, taxi pilot),
  **Paroparo** (parrot, comedian), **Fei** (panda child), **Karen** and **Ceylon**, **Machumachu** and **Pupepupe** (newlyweds),
  **Kararakira** and **Rompaltan** (failed magic students), **Gen, Masa, Tetsu** (mouse brothers), **Boltz** (Starsian bear),
  **Hayate** (lone patriot). **Alfred** commentates. **Malbert** sells star photos.
- **Lowei**, boss of the Tiger Mafia of Yapunya. **Zaji**, guardian of Clausia. **Trula**, a giant sky fish. **Angel Sasra**,
  queen of the sky fish, born every ten years.

## Reveals: never earlier or clearer than the Japanese
- Quasar is Azathos's younger brother, so {hero}'s uncle (letters in town03_170 and town11_103).
- Quasar is all but certainly {girl}'s father; his dead wife was Airin (town08_120, town11, town14_180). Never stated.
- Leila is probably Azathos's child (town13). Never stated.
- The Panther Company put {hero} in the race on purpose (Apode and Leopold let it slip).
- Azathos died ten years ago in Kadath Gate, protecting Angel Sasra (town09_107).
- The Trinity: the Lovects (Keymasters), the McIntyres and the Guuya; the Matthews are the fourth family.
- The bear cub Misha hands you a bomb (town12, sky6_160).

## Rules for every file
- **Speaker labels marked `?` are inherited** from the text before a branch and are often wrong. Go by content.
  {pet} only says "piki" noises, so ordinary speech under {pet} is someone else's.
- **One scene, two tones.** Many scripts hold a friendly and a hostile version of one line, chosen by the team's reputation.
  Near-identical pairs are not duplicates: keep the difference audible.
- **System lines** (GET, EXP, info) may sit under any speaker. Use the templates in `glossary.md`.
- **Puzzle facts are exact:** numbers, dates, times, directions, item names, colours, and anything a quiz or quiz answer
  repeats word for word (town07_146-155, town15_222-230, town00_149, 259, 260).

# Chapters

## 01 Welcand, the holidays begin
scripts: town00.json

## 02 Haiso Hills
scripts: town01.json

## 03 Flying before the race
scripts: sky0.json

## 04 Shanchen
scripts: town02.json

## 05 Welcand, before departure
scripts: town15.json

## 06 Lafran, the start
scripts: town03.json

## 07 Leg 1 to South Island
scripts: sky1.json

## 08 South Island
scripts: town05.json

## 09 Leg 2 to Biara
scripts: sky2.json

## 10 Biara
scripts: town06.json

## 11 Leg 3 to Yapunya
scripts: sky3.json

## 12 Yapunya
scripts: town07.json

## 13 Leg 4 to Roppand
scripts: sky4.json

## 14 Roppand
scripts: town10.json

## 15 Leg 5 to Welcand
scripts: sky5.json

## 16 Annasend
scripts: town08.json

## 17 Clausia
scripts: town09.json

## 18 Ashepka
scripts: town04.json

## 19 The upside-down house
scripts: town11.json

## 20 Fortress Island
scripts: town13.json

## 21 Welcand after the collapse
scripts: town14.json

## 22 The last leg
scripts: sky6.json

## 23 Starsia
scripts: town12.json

## 24 Museum
scripts: museum.json

## 25 System text and menus
scripts: res.json news.json menu.json item_descs.json battle.json calendar_events.json categories.json characters.json defaults.json models.json npc.json random_names.json retire.json save_msgs.json save_slots.json teams.json title_load.json town_descs.json keyboard.json
