# Visual-QA reviewer brief - Zero 4 Champ RR (SNES, 1994)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- The original ROM's sheets: `work/qa/tour_jp/<same id>` (same case names; frame timing differs because the
  English text is longer, so compare by content, not tile position). `glossary.md` for names.

## How to look
- Read each sheet whole first. Where text is small, zoom into it with
  `python3 -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratchpad>.png` and read that
  ($SKILL = output of `python3 tools/skill.py`; write scratch files only under your scratchpad, never in the repo).
- When something looks wrong, open the matching sheet from `tour_jp/`. If the original shows the same thing, it is
  the game's own behaviour: `ok`, with a note.

## Judge
An `issue` is any of:
- Japanese still visible (kana/kanji in a text box, menu, sign, logo, HUD);
- text overflowing a box, clipped by a frame, or running off screen;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- a name that differs from `glossary.md`.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp; a black frame between scenes;
- anything identical in the original's sheet;
- scenes are warped from the hero's room with its story state (April 10, no car, unranked), so the room picture,
  date and money stay as in the room, and a scene may branch differently from a real playthrough;
- translucent windows (tune list, menus) show the background art through them: lines or shapes behind letters
  that continue outside the window are the picture, not a glyph fault;
- prices are "¥150000" (¥ in front, no comma) by design; the HUD uses "YRS", "NO.", "YEN" labels by design;
- the story shop icon shows BUY in every Pro Street shop in this tour (the tour forces the shop type);
- the VS race: the player car stays in neutral (scripted input; the original does the same), the COM car wins;
- the staff credits: some names scroll under a different role than their neighbours (original order);
- the Tank Battle and Roach Panic minigames use all-capital 8x8 lettering by design; their bomb / power-up icons
  are separate sprites placed over gaps left in the text;
- sponsor logos (HONDA, TOYOTA, MAZDA, NISSAN, MMC, MEDIA RINGS) are real brand marks, not text to translate;
- the Chinatown street art (old lady's shop scene: 中華街 gate, shop signs) keeps its Chinese signage (D20);
- scene_family_mechanic and scene_opening stay in the room (they need other story state; the original's warp does
  the same; the opening is covered by name_entry_opening);
- a one-word last line is an issue only when the line above has three or more words and the pair would fit
  (the wrapper balances those since D20); "Hi." / a lone name on its own line can be the JP's own break;
- "disco feever" is the old lady's mispronunciation (00D412), on purpose.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
