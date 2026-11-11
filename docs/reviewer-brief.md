# Translation reviewer brief - Zero4 Champ RR-Z (SNES, 1995)

You review one batch of a Japanese -> English fan translation. Read-only: no edits, no git, no subagents.
Mechanical validity (ids, control codes, encodable characters, box width, required names) is already enforced by the
check tool - judge translation quality. Return the report as your final message: subagents cannot write files, so
the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file `work/review/<batch>.pairs.txt`: each entry to review is `>> id | JP` then the English on the next
  line; lines without `>>` are neighbouring context (script order), not yours to review. Read ALL of it.
- `docs/style-reference.md` (binding: era, voice table per speaker, approved pilot register, names and address),
  `glossary.md` (names and terms; rulings at the top), `docs/synopsis.md` (plot by chapter: who is in each scene),
  `docs/decisions.md` (D1-D26). Read the style reference's RR-Z section and the synopsis before the pairs.

## Reading the text
- Speakers are not marked: infer them from context and the synopsis, as a player would from the portraits. The hero
  is Aki Akazawa (`{hero}` = the player's name; others call him "Akazawa"). Flag a wrong speaker/addressee only when
  the JP makes it clear.
- Codes: `{br}` = line break the translator chose (the build re-wraps each paragraph to the box, so do not judge
  line lengths), `{next}` / `{page}` / `{p}` = new page, `{end}` = end of message, `{hero}` `{num}` `{num32}` `{sub58}`
  = spliced name or number, `{x:N}` = menu label at a fixed pixel position, `{ball}` = a pachinko-ball mark,
  `{nowait}` `{col24}` `{clear}` `{clear16}` = display control. Dash codes `{dashL}{dashM}{dashR}` in the JP are a
  drawn-out long vowel (〜); the English spells the stretch instead ("Hmmm", "Reikooo").
- Menu labels have hard width limits (about 12 characters in side menus, less in price lists): a short label is not
  an abbreviation problem unless it misleads.
- The font has no `; * + # @ [ ] < > _ { }` and no accented letters: never suggest them.

## Rulings you must not flag as errors
- 1995 English, no later slang (D8); measurement as in the JP (km/h, yen); "Zero-Yon" for ゼロヨン racing, "drag" also
  allowed; Gan-san keeps "-san" (D21), Tomo-chan too; no other honorifics; 妖魔 = demon(s).
- Real pop-culture references are kept (D25: Lupin III, Sailor Moon, the "play Zero4 Champ RR" plug).
- Friendly Kansai speakers get salesman patter, not a written dialect (D26).
- The villains' sexual innuendo toward Yayoi is kept as in the Japanese (user ruling 2026-11-05).
- Reiko's flat chest is a running gag; the hero's lechery and crude jokes are in character.

## RPG batches (rpg01-rpg16)
- The RPG (the dungeon under Daisanji, then the other world) is in `docs/synopsis.md` "The RPG under Daisanji".
  Field dialogue box 236 px x 3 lines; `{hero}:{br}` starts the hero's lines; `{page}` / `{page7}` / `{wait}`
  are page breaks / waits; `{p}` is a page break the translator added to fit the box.
- Names, items, equipment, arts and labels are short on purpose (menus about 50-100 px): stat abbreviations
  follow RR (STR STA AGI ATK DEF, plus SPD EQP CRT SOR FTH); equipment lines are `ATK n DEF n SPD n /
  Special: Yes|None / Equip: Hr Wr Pr So Fi Sa Ni` (class initials). Don't flag these as abbreviations.
- Voices: Farmia farm folk speak country English (ain't, reckon, -in'); the merchant and the gem dealer use
  Kansai salesman patter (pal, ya, D26); Ahriman speaks in broken capitals with "..."; Sayuri and the Sages
  are old-timers; Mudo and Sasuke archaic-lite. Hindu / yokai / racehorse names are deliberate.

## Mini-story batches (mini01-mini04)
- Short standalone stories, one per car (list in `docs/synopsis.md`), each with its own narrator and cast
  (names in glossary.md, RR-Z people). Prose box 224 px x 8 lines; `{br24}` is a line break, `{clear15}` clears it.
  Several stories branch on races or numbered choices: `{nowait}{col24}{x:N}1{x:N}2...` / `{x:N}Yes{x:N}No` rows.
- Censored real names in the JP (セOの魂, ターOネーター2, 内田有O) stay censored ("Se...a", "Ter...nator 2").
- Puns are reworked rather than footnoted; judge whether the English joke lands, not whether it is literal.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names and terms exactly (a one-letter slip is what players notice); forms of address stable
  within a scene; the same JP menu or system line translated the same way.
- Things players caught that reviewers missed: jokes and wordplay losing their punch; ordinals after a number
  ("1th"); awkward stock phrases.
- Voice: each speaker against their row in the style reference. Register and emotion must come through, not be
  normalised into neutral prose: Gan-san's gruff old-man speech, Sayuri and Sasuke's archaic old-timer speech
  (じゃ / ござる / 拙者), Reiko's feminine かしら / わよ teasing, Daisuke's cool rich-kid tone, Yayoi's refined
  ですわ, the hero's brash ぜ / じゃん, thugs' swagger, comic timing.
- Naturalness: would an English reader of a 1995 game stumble? Calques of Japanese phrasing, stiff textbook English.

## Report
### Issues
#### Critical (meaning reversed, wrong speaker, broken sense)
#### Important (clear mistranslation, glossary inconsistency, a character's voice flattened, joke dead)
#### Minor (style - deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Fixes
For every Critical and Important issue, one line `id<TAB>full replacement English` for the whole segment, keeping
every control code of the current English in place (same `{br}`/`{next}`/`{page}`/`{end}`/splices/`{x:N}`), about
as long as the current text.
### Assessment
Approved | Needs fixes - one sentence why.
