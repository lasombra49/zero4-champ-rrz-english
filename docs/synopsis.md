# Synopsis - Zero4 Champ RR-Z (SFC, Media Rings, 25 Nov 1995)

Read before translating any batch (skill: references/translation.md, step 5). Built 2026-11-05 from a full read of
the extracted script (address order, `work/read/clean.txt`, not in git) and the sources at the end. The script outranks
the sources; where they disagree it is noted. Ids are segment ids (`script/*.json`).

## Shape of the game
- **Story** (本編): no calendar and no time limit, no game over. Home menu: Go out / Look at car / Zero-Yon race /
  Map / Items / Save-Load (0EE8CE), plus redecorating the new flat (0ED31D ff.). Map destinations (0EEABC ff.):
  Dealer, Nerima Auto, Automax, Reiko's office, game center, Daisanji, pachinko parlor, Fujiharu & Co., Circuit,
  street races, wet practice, ice practice.
- Three course types: **dry** (ドライ), **wet** (ウエット/ウェット: watered asphalt), **ice** (アイス: a frozen track
  at 5°C). Each needs its own tires (slicks / rain tires / studless) and setup.
- Side content inside the story: game-center job, mahjong parlor (10万点 total wins a silver cup, 0EAC38 ff.),
  pachinko (three machines: W Chance!, Luminous Road, Perfect 7), the Stealth-catching detective job (アレスト in the
  wiki), the Fujiharu jobs Factory / Borderline, and the big RPG under Daisanji.
- **Mini Story** mode: 15 short sound-novel stories, one per car, each with a Zero-Yon run that branches the ending
  (titles at 0D5611 ff.; summary below). **Minigames** mode (title menu, after clearing the story): ARREST,
  Borderline, Factory, the pachinko parlor (LIMIT TRIAL / FREE PLAY / RANKING), the mahjong Paarenchan
  ("Mahjong Legend": HALF GAME / FULL GAME / STREAK TRIAL / RANKING) and ギャンブルの鬼 = **Gambling Demon**, a
  "Famicom Theater" text adventure on its own engine (script/gamble/gamble.json): Yasu (Yasuhiko), a work-shy
  shitamachi gambler, blows his wife Mika's savings, pays off a yakuza, and when Mika collapses from overwork
  (a 15 million yen operation) sets out to make 100 million; Matsu is his gambling buddy, Maho their small
  daughter. Ending: Mika leaves a letter, Yasu quits gambling and opens a soba shop; she comes back, and the
  family (with baby Yasuta) greets the customers. VS and card-battle modes.

## Main story (chapters as in the atwiki summary, wording from the script)
1. **Opening, the fall** (0DF870-0DFA2F). Akazawa wins the title at the end of RR, lets the fame go to his head
   (girls lining up for kisses), and Mayumi walks out: "You've let me down. Goodbye." He shrugs it off. In his first
   title defence the former Champ (the PCE hero) takes the title back; the fans who mobbed him call him a
   "ヘタクソ" (lousy driver). "And then there was this... and even that...": a montage of six bad months.
2. **New flat, new town** (0DF756-0E0C2E). He moves out ("only an hour by car"; Mom cries, Aki: "Don't die on
   me!"), blames his old house's feng shui (家の方角), sells the "unlucky" car. Buys a map, a car (dealer haggling),
   asks the street-race girl for a shop. **Makoto** (a shy fan) points him to **Automax** (big stock, weak tuners)
   and praises his old tune, which shows the hero how much he owed **Mayumi**. Rumour: people racing on watered
   roads. He challenges the Champ, meets the Champ's girlfriend **Kayo** (met at the arcade where he once worked,
   over a crane-game plush), learns the Champ's time is a world record a full second faster, and loses badly.
   Daisuke: "You only won thanks to Mayumi's tune." Hero: "I'll beat him alone."
3. **Stripped of the challenge** (0E11D9-0E2626). Plan to find a girlfriend prettier than Mayumi: get a job at a
   game center (like the Champ did). The Zero-Yon Committee voids his No. 2 challenge right: win a Class A
   tournament again (64 cars, 5,000,000 yen). He wins; fan **Aiko** approaches him (the tea / meal / hotel choice
   gag). At the street-race spot, in the rain, thugs with a wet-tuned car beat him and claim Aiko; the Champ bets
   Kayo, wins, and slugs the hero: "Anyone who bets a girl on a race has no business racing." Aiko: "I hate you!"
4. **Wet course, Gan-san** (0E267F-0E4437). Daisuke reveals his father's secret plan: a giant circuit with dry,
   wet and ice courses; the hero becomes test driver on the new wet course. Daisuke (retired, but still itching)
   beats him and explains rain tires and smooth power. At the party (which the hero skips) the Champ's wet demo
   run cuts 3 seconds off the hero's best; the Champ was US No. 1 on all three surfaces. The hero finds **Nerima
   Auto** and its old owner **Gan-san**, who refuses him ("I hate brats who don't know how to talk!"), knocks
   him down twice, then suddenly agrees. The hero thinks Gan-san heard he is an ex-Champ.
5. **Reiko** (0E44A7-0E7A73). A beautiful woman leaves a phone number at the game center. Daydreams, the
   Street Fighter "Shoryuken!" outburst, a café date at KIKI, Chinatown. Aki spots her: **Reiko Takagi**, Aki's
   university senior, who quizzed Aki about her brother's 400 m time. Confronted, Reiko tells a long, tearful
   story (sculptor father, rich Sendai family, a loan shark **Kaneda** who took the statue of her pregnant mother
   and blinded him) to get him to crash a bonded wharf gate: 400 m in 10 s in her Mitsuoka **Viewt** with an RX-7
   rotary inside. The story is a lie: she is a private eye, the "statue" hides drugs, and the target is a corrupt
   detective, **Yamada**, caught on her tape. "Thanks for the kiss" is a blown kiss. She pays him 1,000,000 yen,
   opens the **Takagi Detective Agency** (Grace Mansion, room 206) and hires him (the Stealth-thief job, halves
   on the take). He wins the wet tournament (and flirts with the trophy girl until Daisuke: "Hands off my staff",
   0F44E3). After the win that clears him to challenge the Champ (0E7896, probably ice), the trophy girl turns
   him down for Daisuke (178 cm, top of his class at Keio, filthy rich).
6. **Spying on the Champ** (0EDE16-0EE851, 0F0000-0F0418). Reiko's well-paid job: tail a man for a day. It is the
   Champ. He visits Nerima Auto (the hero decides Gan-san is in league with him) and a woman's house, leaves with
   a lipstick mark, then meets Kayo. Out of spite the hero files a false report: groper, underwear thief,
   cross-dresser. (atwiki: the woman is **Asami**, Mayumi's sister; not named in the script.)
   Makoto explains (0EC2B4 ff.): Gan-san is the god of Zero-Yon tuners, taught the Champ, tuned the champion
   before him, and his own **son** was Champ for nearly ten years; father and son had fallen out and the Champ
   reconciled them. Gan-san tunes for one customer in a hundred. The hero accuses Gan-san ("I trusted you") and
   storms out.
7. **Super EFI, ice course, the fix** (0ECD29-0ED305, 0EA4B8-0EAB1A, 0F47AF-0F4A29, 0EB5C2-0EC292). An
   anonymous note: "Get the Super EFI from Fujiharu & Co." The shop's owner calls his own shop "phony"
   (インチキ臭い) every line after the hero says it once. Setting memos arrive anonymously; the hero finds
   Gan-san's cap at his door and thanks him ("but his handwriting is so girly"). Ice course: Daisuke teaches
   clutch-then-throttle and intake setup for the cold. At the ice tournament the hero saves a girl from two
   thugs who claim Zero-Yon racers run betting. The final is delayed 3 hours; Makoto is caught at the hero's car:
   his sister **Sadako** was kidnapped (man with a 10 cm cheek scar) unless the hero loses. The hero refuses to
   throw a race ("Could you respect a man like that?"), calls Reiko, who frees Sadako in time. He wins, and sees
   the Champ fight off thugs who threatened to "expose him" as a groper and cross-dresser (the hero's own lie)
   unless he loses.
8. **The fixer** (0F0000-0F1E9A). Reiko is furious about the false report; the hero claims he lied on purpose.
   They deduce betting, delayed races and leaked brackets point to the organiser: the **Fujiwara
   Group**. Daisuke asks for help; the girl the hero saved is **Yayoi**, Daisuke's sister. The study
   search (the 3-sizes gag with Yayoi, an American magazine, 50+ business cards incl. "Neko-Doteria Burger",
   pencil rubbing "21:00 Kamakura", the answering machine with 勇者良一 and Tomo-chan, redial to **Dankazura** in
   Kamakura). With Reiko's bug and CCD camera they watch the scarred man blackmail **Daisaku Fujiwara** with
   threats to Yayoi; the hero holds Daisuke back. Reiko: "You've grown up." "Short-tempered, short-legged,
   single-celled" / "Since when is that praise?!" (a Kansai comedy tsukkomi, flagged as such in the text).
9. **The sting** (0F2010-0F3EC6). **Tomie the barber** (RR) makes the hero up as Daisaku; he even does Lupin III
   and Sailor Moon impressions in the disguise, plus a plug: "For details, play Zero4 Champ RR!" As "Fujiwara" he
   gives the gang his cell number, then ignores each fix (Shirai, Takada, Seki, Ito all win), bankrupting them.
   They "kidnap Yayoi", who is Reiko in disguise (padded: the flat-chest running joke); she gathers photos and
   tapes and brings the police. The hero gloats down the phone and the gang is arrested. Daisaku's board member
   was the leak. Reiko gives a 1,000,000 yen bonus.
10. **Funny car and the title** (0E9189-0E9C58, 0EADE8-0EB565, 0E8707-0E8FDF). Daisuke shows a US funny car
    (V12 on alcohol, 1500+ hp; the hero: "the thing you blow in grade school?" = harmonica) that his father
    bought (50 million yen) so Daisuke can be a Champ-level sparring partner. The hero must beat it on all three
    courses. Daisuke hints "motorsport isn't only Zero-Yon". New title-match rule: ice, wet, dry, lose once and
    it's over (the Champ's US rule). Before the match the hero is "not fired up"; Daisuke snaps him out of it.
    **Ending:** he wins all three. Gan-san came "to see the car he tuned". Reveal (script): the **Champ** asked
    Gan-san to tune for him; Super EFI is not Fujiharu's invention but **Mayumi's**, built for the hero, a
    prototype on his car when he first won; disgusted by his conceit she finished it and gave it to the Champ
    "to take him down a peg". The Champ is only 22 and will be the challenger now. Mayumi appears: "You've
    changed." ... "I lo-o-ove you!" END.
    - atwiki says Gan-san tuned because Mayumi asked; the script says the Champ asked (0E889A-0E88C0). The
      unsigned notes are implied to be Mayumi's (the "girly handwriting"). Treat both as the game states them.
    - Losing the title match: "Leave me alone" (0EB585), retry later. No bad ending found in the script.

## The RPG under Daisanji (大惨寺, Mudo's temple)
- Entry: Silver Ball Pops (now Kansai-speaking: でんな, もうかりまっか, ワイ) at the pachinko parlor says Mudo is
  looking for him (0ED599). At Daisanji, Mudo's master is the old woman **Sayuri** (さゆり, "Granny"), who keeps a
  barrier over a pit spewing **demons** (妖魔, D22). A ninja, **Sasuke**, saves the hero, who learns ordinary
  attacks can't hurt demons: Sayuri opens his **Demon Eye** (妖魔の眼), resetting him to Lv 1. Demons drop **gil**,
  bought at 1 gil = 1 yen; the jar is the **Gilgame** ("not the naughty TV show": Gilgamesh Night, 1991-98).
  Fourth-wall line: "Demons? This is a racing game, right?" (0C0B00). Party of 3 with created characters; jobs
  Warrior, Martial Artist, Priest, Sorcerer, later Samurai and Ninja (Sasuke's 免許皆伝の書).
- Dungeon story: the creature at the pit's bottom is a gentle intelligent demon who loses control; Sasuke uses his
  forbidden "Setsuna" art and vanishes, presumed dead; the creature begs to be killed (choice). Sayuri, 2 years
  older than Sasuke (she likes older men; he proposed when she was 20 and he 18), grieves and goes to B16.
- **Other world** (B17 → the Gate of Time): towns **Farmia** (farming; dialect だ/だべ), **Religion**
  (レリジオン, priests), **Ancia** (ancient, the resistance), **Unibus** (sorcery city, school of sorcery); the
  **Tower of the Absolute** (絶対者の塔) at the centre; the **Three Sages** (north, west, south). A merchant and
  the gem dealer (秘石商, 64 gems → "Stone Master") speak Kansai. Currency gil only. Time runs faster there
  (3 years below = 1 month above: the Urashima Taro joke).
- Plot: the **Absolute** (第21代絶対者 ライデン・リーダー) seems to have turned evil: statues everywhere, strong
  demons released. The resistance (leader **Roman**) sends the hero to the Tower. The **Five Dark Generals** (闇の五将)
  turn out to be the heroes who went to persuade him: Randolph the samurai, Brian the sorcerer, the High Priest
  (Hai Seiko), a gimmick run by Ancia's Grand Elder, and Roman himself ("Oguri Roman"). Running gag: only three of
  the "five" ever show up ("Are there really five?" "That's... a secret!"). The Absolute is playing villain on
  purpose: the statues seal the miasma of **Ahriman, God of Destruction**, sealed in the **Rift in Time**
  (時空の狭間), whose miasma drove the demon **Bakuzan** mad (the creature the hero killed). Bakuzan's brother
  **Bakuji** sacrifices himself to break Ahriman's barrier. After Ahriman: the mysterious **Sak** (サック) of
  Ancia is Sasuke, alive and three years older; back home Sasuke is now older than Sayuri ("Woo-hoo, hot stuff,
  you two!").
- **The cast are Japanese racehorses** (the dev team's joke; keep them recognisable): Randolph ← Symboli Rudolf,
  his brother Ayrton ← Ayrton Symboli, Brian ← Narita Brian, priests Ryan ← Mejiro Ryan and Bourbon ← Mihono
  Bourbon, Professors Rice ← Rice Shower and Creek ← Super Creek, High Priest Hai Seiko ← Haiseiko, Oguri Roman
  ← Oguri Cap, enemies 三冠馬 / 七冠馬 (Triple Crown / Seven-Crown Horse). Most Absolute-world gear is Hindu-myth
  named (Indra, Shiva, Vishnu, Krishna, Brahma; enemies Ravana, Vritra, Meghanada, Ahriman).

## Mini stories (one per car; titles 0D5611 ff.)
| Title | Car (from the text) | Gist |
|---|---|---|
| 激走トモちゃん | Celica GT-Four ("Seri-bo") | airhead high-school girl Tomo-chan, fresh licence, drives her brother's car to school; 400 m dashes to the train, school, the toilet |
| 楽南島物語 | | the old mayor of tiny Rakunan Island and American Randy race to put the island on the map |
| コーナリングの魔術師 | (Wangan, 4 stages) | street racer from Owari plates, Makuhari / Yokosuka / Heiwajima / Kawasaki: "fastest on the Wangan" |
| アリバイ | | a police inspector who must run 400 m in under 17 s to test a suspect's alibi (victim Kaneda Nario) |
| 世界でいちばん君が好き!! | | Akira, an orphanage girl Shizuka, the Japan Championship |
| いろいろな人生 | FTO | Yoshida-kun, his monkey Mon-kichi, Professor Koshiba, "faster than Se○ (Senna)", top-grade sushi |
| 走れ!アッシー君 | Lancer Evolution III | a student "Asshi-kun" (chauffeur boyfriend) to the awful Lisa; disco Harlem, a left-hand-drive Eclipse |
| 最高のスタント | | a stuntman's first big job |
| ドキドキお料理大作戦 | | gal-speech newlywed Miyoko Toyoda (系, みたいな, ちょー) cooking for Takao |
| 黒猫 | (280 hp) | rainy-night horror: a black cat chasing his car; it was a Kuroneko (Yamato) delivery truck |
| Back to the 2295 | NSX-R | time-machine assistant from 2295 |
| ボクサー | | ex-biker gang leader Ryota (狼怒雷蛇), now a boxer, tries Zero-Yon |
| リアシートの花子さん | | a ghost girl in the back seat on the Izu roads (Funabara Tunnel, Shuzenji) |
| 赤いロードスター | ZERO1 (Mitsuoka) | a student chases "the Lady" of Hakone in a red Zero1; marries her |
| SPY | (ice course) | retired special-forces man Joe Imanaka, one last mission in South America |
Plus the F1 driver Tamotsu Hayami story (199X F1 debut, 0DA914) and the Yoshida/Koshiba computer quiz
(0DE764). Map each title to its car in phase 2 (the mode's menu shows it).

## Sources
Script read in full (main story, RPG, mini stories). w.atwiki.jp/storytellermirror/pages/986.html (10-chapter story
summary); ja.wikipedia.org ゼロヨンチャンプ (RR-Z section); w.atwiki.jp/zero4/pages/11.html (modes, minigames);
ameblo.jp/tkoshi/entry-11225449593.html (Daisanji job, party jobs); en.wikipedia.org/wiki/Zero4_Champ_RR-Z.
Not reachable this session: zero4champ.com/kou/rrz/suto.html (redirect loop), w.atwiki.jp/sfcall/pages/880.html.
Corrections to the sources: Japanese Wikipedia gives "age 22 at the ending" for the hero; in the script it is the
Champ who is 22 (0E8E3C).
