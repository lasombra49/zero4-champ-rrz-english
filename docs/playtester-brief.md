# Playtester brief - Zero4 Champ RR-Z (SNES, 1995)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal: "from the title, play until the first battle ends",
  "open every menu tab", "talk to everyone in town 1". Optional: `--sav` (an in-game save; title > Continue) or
  `--state` to start near the scene. A savestate from an older build can show garbled or stale text that the current
  build doesn't have; when the first screens of a `--state` start look wrong, say so instead of filing them.
- Turn budget (default 80 calls; a long prologue alone can eat 60, so goals deep in the game start from `--state`). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 $SKILL/scripts/play.py SESSION --rom ROM --wait 900          # once: cold boot, step 0000 (PS1: + --bios FILE)
python -X utf8 $SKILL/scripts/play.py SESSION a                             # press A, wait 60 frames
python -X utf8 $SKILL/scripts/play.py SESSION down down a --gap 15 --wait 90
python -X utf8 $SKILL/scripts/play.py SESSION "right*45"                    # hold right 45 frames (walk)
python -X utf8 $SKILL/scripts/play.py SESSION --wait 300                   # no presses, just wait
python -X utf8 $SKILL/scripts/play.py SESSION a a a --gap 200 --every 60    # cutscene: several pages, sheets
python -X utf8 $SKILL/scripts/play.py SESSION --back 2                      # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it.
- Buttons, combined with `+`: GBA a b l r start select up down left right; SNES adds x y; NDS as SNES plus
  `t128,96` (touch); PS1 cross circle square triangle l1 r1 l2 r2 start select + d-pad; PSP as PS1 but triggers are
  ltrigger rtrigger. Japanese PS1/PSP games usually confirm with circle, not cross. Find the confirm and the
  menu button on the first screens. NDS shots stack top over bottom at x2 (512x768): a point at image (X, Y) on the
  bottom half is `t<X/2>,<(Y-384)/2>`; touch is a press like any other (`"t128,96"`, `"t40,170*30"` to hold). Find the
  menu button (SNES RPGs often open the field menu with X or Y) and write them in Notes.
- One to four presses per call. Batch presses only on a screen you understand (the 3rd item in a known menu); on a
  new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types often completes
  the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch A presses with a `--gap` long enough for a page to type out, plus `--every`
  so no page goes unread (sheets of 12 frames each; read all of them). Size the batch to end inside the scene:
  extra presses run on into the next menu and pick its default. Every page must be read in some shot; when one
  fell between shots, `--back 1` and replay with a smaller `--every`.
- Some games mix pages that advance on their own with pages that wait for A; there a batch of A presses skips the
  auto pages. Press once and wait first to learn which kind a scene uses; when batching, keep `--every` at most
  a quarter of `--gap`.
- Walking: hold a direction with `*FRAMES` and measure the speed on the first walk (pixels moved per frame), then
  size later walks from it.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Calls that fail (bad arguments, emulator error) leave the session unchanged but count against the budget.
- Stuck (same screen 3 calls in a row after different inputs): try B, start, then `--back` and take another path.
  Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes
- **RPG / adventure:** A confirms and advances text, B cancels or backs out. Read every dialogue page; at a choice
  (Yes/No, shop, party), pick the option the goal needs, and once per new menu open each entry and back out.
  Talk to NPCs by facing them and pressing A. In battle, choose Attack (or the first command) unless the goal says
  otherwise; skip nothing on the first visit of a screen.
- **Tactics / strategy:** cursor with the d-pad, A selects a unit, A again on a target; end the turn from the
  menu (often start or select). Read unit names, skill and item descriptions once each.
- **Action / platformer:** hold directions with `*FRAMES`; jump is usually A. Text is in menus, cutscenes and
  pause screens: check those and don't spend the budget on beating hard sections. Use `--back` after a death.
- **Touch-driven (many NDS games):** A may do nothing; try A and a tap on the first text box. Every extra tap
  after the last page is a walk or a menu tap, so batch exactly as many taps as there are pages, or tap the hero.
  Tap-to-walk: short legs (a far tap past an obstacle does nothing), tap an NPC twice (walk there, then talk),
  rooms can scroll past the screen edge, and exits are often marked with arrows.
- **Puzzle / board:** read rules and help screens fully; one move per call until the controls are clear.
- Many Japanese games confirm with A and cancel with B, but some swap them; find out on the first menu.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.

## This game (RR-Z)
- SNES: A confirms / advances text, B cancels. The home screen is a room picture with a command menu on the
  right (Go Out, Look at Car, Drag Race, Map, Items, Save/Load...); up/down + A. "Map" is a city map with a
  hand cursor (it accelerates while held); small active spots (~25 px, an icon's top-right) turn the hand red.
- The hero is Akazawa with the player's first name (`{hero}`); Aki is his sister. Name him something else
  (e.g. KEN) on name entry so every `{hero}` spot is checkable. Names and terms: `glossary.md`. Price lists show
  the yen sign after the number ("158500¥", decided); the wallet box keeps "¥ 3500000" as the original.
- A new game's first steps (2026-11-11, from the chapter scripts $EF:0344-0476): opening, room decorating;
  chapter 2 "Look at Car" ("I need a car"), chapter 3 "Go Out" buys the map, chapter 4 the Map: scroll it
  fully down and right; the dealer is the small grey-and-red shop icon in the upper-left area (~25% across,
  18% down the map window). Street Race then plays the pier scene, which unlocks Automax under Go Out.
  Real-play saves: work/playtest/s_newgame/0094.mss (first home screen with the Map),
  work/playtest/s_newgame2/0127.mss (RX-7 bought and tuned, street races open).
- Known and not to report: the Stealth board minigame's own graphics text (banners, card names) is still
  Japanese (graphics pass pending); car spec screen maker names and 円 (graphics); mini-story 8-line pages that
  run onto the bottom art (as the original).
- Do NOT use the warp-made chapter home savestates (work/playtest/chNN.mss) for normal play: they carry
  fresh-game flags (no car, story not started), so menus misbehave and resets there are not real bugs. Start
  from the title (new game) or from a savestate a playtester reached by real play.
- Races (learned 2026-11-11): A = accelerator (revs in N), B = brake, Y = gauge style; shift = X held + a
  direction, one gate per press, like an H pattern (from centre N: X+up 3rd, X+down 4th; X+left to the left
  N, then X+up 1st, X+down 2nd). Stay in N until green (a gear before green creeps: "FLYING"; two lose the
  race). There is no result table: the winner shows "WIN" on track, then the pits dialogue gives the prize.
  Don't spend the budget on winning. To push the story on, start a session with
  `--script tools/lua/slowrival.lua` (the opponent never moves, so finishing 400 m wins; it pins
  $7E:1242, the opponent's speed). Say in the report that the session used it. It soft-locks races the
  player doesn't drive (chapter 3: the Champ vs the thug never ends): start a new session without the script
  from a state before such a race. Scripted losses (the wharf race) are still lost with it.
- Better for story progress: `--script tools/lua/winrace.lua` makes every race / minigame result the script
  tests a win (sets $7E:006A = $0E00 at event op 7A), so races run normally (no soft-lock) and rubber-band
  races (Daisuke runs 1 km/h above you) are still won. Just let the race finish (sitting in N works; the
  result comes when both timers stop, ~3000 frames after green). Say in the report that you used it.
- Story triggers found so far: chapter 3 after the arcade shift, Drag Race > Circuit > Yes starts the Class A
  tournament. Chapter 4 after Daisuke's first wet lesson: Drag Race > Wet Practice again and WIN against
  Daisuke (script $EF:3C80 sets flag $2C), then the home screen plays the phone call about the party and
  the hero's walk past Nerima Auto ($EF:0A6C; it also needs flag $05, set in Reiko's office scene,
  $EF:C932). The Stealth board never ends with winrace.lua pressing A: don't play it on a story run.
  Chapter 6 after the wet title: some story flags are set only by LOSING a practice race (Ice Practice vs
  Daisuke: a loss sets flag $34 at $EF:3E6C, which opens the next scenes via Nerima Auto ($EF:2572) and
  Reiko's tail job ($EF:2D0E)); winrace.lua always wins, so run that race in a session without --script
  and lose it, then go back to winrace.lua in a new session. It must be the FIRST Ice Practice: a win sets
  $35 and later practices are generic (MR2), so $34 can never be set after that. Rule of thumb: a first
  practice race against Daisuke is meant to be lost; play it without the script.
  Real-play state past it: work/playtest/s_story9a/0023.mss (home, tail job ready via Go Out > Reiko's).
  Then: tail job (Go Out > Reiko's), Makoto (Drag Race > Street Race > Yes), the Gan-san confrontation
  (Go Out > Nerima Auto); after that, Drag Race > Ice Practice again and WIN against Daisuke (winrace.lua is
  fine now): flag $35, and back home the chapter-12 loop ($EF:0AB8) plays the Super EFI note ($EF:9CCC).
  In tournament races the player must drive the 400 m (sitting in N leaves the race running): use the
  shift macro.
- The Automax "Buy parts" grid and the wallet box show "¥ 300000" with the sign in front at a fixed spot:
  that is the original layout (D27 covers the text price lists only); don't report it.
