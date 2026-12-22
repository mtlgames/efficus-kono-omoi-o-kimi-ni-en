# Synopsis B: event scripts 22-27 and date scripts 30-37

Read in full: scena_22..27. Read only the first ~150 lines: scena_30..37 (the rest is place-by-place small talk).
Romance-route events run September-December 1998 (1 Nov is a Sunday, s24.1374); every ending is on 24 December.
"Guess" marks what the text suggests but does not prove.

## 0. Things to know first
- **Choices**: the replies after a choice block follow in option order, each a separate branch (e.g. s22.12D0/12D4/12D8 -> 1310 / 1450 / 15F4). Neighbouring boxes that say nearly the same thing are alternatives, not a repeat; keep shared wording identical.
- **`<name>`** is drawn by a per-character routine (checked in the bytecode, all scripts). Forms, first = under a condition, last = fallback:

| Speaker | Forms | Speaker | Forms |
|---|---|---|---|
| Shuko | {first}クン / {last}クン | Izumi | {full} / {last}君 / {first}君 |
| Akemi | {first}くん / {full} / {first} (bare) | Haruka | {first}さん (after s24.0DF4) / 先輩 |
| Tomoe, Natsuki | {last}君 | Emi | お兄ちゃん / {last}さん / 先輩 |
| Megumi | {first}君 / {last}君 | Maria, Etsuko | {last}君 |

- **`{full}` is the player's NICKNAME**, not the full name (default げんきくん; defaults are 堂田 / 元気 / げんきくん). Never add an honorific to it. It already may contain "-kun".
- So `<name>` already carries its honorific: never write `<name>-kun`. The one line with an extra くん is s27.0440 (Akemi); drop it. Lines must read well with "Dota-kun", "Senpai", "Onii-chan" and a bare name, so do not make `<name>` possessive-heavy or the start of a pun.
- The strings at the end of each file ({first}クン, {last}君, 先輩...) are these name forms; the speaker label shown beside them in the dump is a leftover and means nothing.
- Literal names to keep as written: s24.0DF4 {first}; s24.4CC0, 4CFC {last}さん; s24.2F08 先輩; s23.* Nakamura says bare {last}.
- Source slips (translate the intent): s24.1698 恵美 = Emi; s26.0E88 is the hero's thought though labelled Maria; s37.11E4 is Emi's line though labelled {first}; s24.1984 has no label, is Haruka; s22.218C, s31.07DC, s34.0D78 "主人公" = the hero; s23.0508 no label, is Izumi; s25.2164 breaks off before the name; s30.085C 持たせた = 待たせた; s24.24D0 is a question; s26.253C Shuko says あたしたち instead of ボク.

## 1. Events, file by file

### scena_22 - Megumi
- Small talk: she and Izumi go to tennis (0074-02F8); the hero visits the circle and is worn out (0328-0520).
- Dinner with the two: a table of food is "just the starters" (05E8), then more, then dessert (06CC). **Running joke: Megumi and Izumi are bottomless eaters** (07BC, 089C; back in s30.110C).
- **Running joke: lost contact lenses** (eyesight 0.2, 0A00). Without them she asks the hero who he is (09B0) or takes him for Izumi (0A6C). Later she knows him by how he moves (0B88). Shuko forgot the spare pair (0BF4). Quiz answer in s27.0CE4; pool scene s34.0CB8.
- Modelling offer, refused by her strict father (0C6C-0D50). Megumi envies Izumi's freedom (0E0C). Hero: "I'd admire you" (0F04).
- **Fukami Confectionery factory** (choice 0F84). Megumi's experimental manju: Haruka warns it is "deadly poison" (116C) and flees. Three branches: Shuko tastes (1310; Akemi secretly ate too and sees her dead grandpa, 1428), Akemi tastes (1450), hero tastes (15F4, praises it while turning green). Recipe: mackerel sashimi, bean paste, vinegar, mirin (13D4).
- **Magazine**: the photo from the date (s34.0DE0) appears in Weekly UPA! Shuko, Akemi, Tomoe tease him (17C8-18E4). In the cafe Megumi is happy: a small dream came true (1B5C-1B90).
- **Father comes by car** (1C3C-2228): what is she to you, do you know she is the heir, do you love her, "how much to make you go away?" (1F28). Then punch him (2044) or keep arguing (20F8, "you only display her like a doll"). Fallout from Izumi (2268), Haruka (2334, "Did you win?"), Shuko (2424).
- **Ending**: Christmas party at the Fukami house (252C). Father's verdict matches the branch: "first person ever to punch me" (26FC) / "...to shout at me" (2718). They are accepted; epilogue: Haruka and Shuko cram him to be a worthy heir, evenings Mon-Fri, Saturdays free for dates (2834-28C4).

### scena_23 - Izumi
- Introduced through Megumi: "call me by my first name" (00D4-014C).
- First night at an izakaya (choice 01C8): he drinks soft drinks, she calls five beers "only five" (03D0). Nakamura is jealous (063C).
- Her part-time job: he delivers a pizza (0898) and finds her in a race queen costume (0920-0A6C).
- **Running joke: Izumi cannot sing**; friends nearly faint (0BA4). If he keeps heading for karaoke she grows colder (0C04, 0C44, 0C8C). Even Megumi never goes with her (0D00).
- **Tennis circle training camp** (invited in person 0D84 or by phone 0EC8). Club president is Nakamura. Izumi pretends the hero is her boyfriend to shake Nakamura off (124C), then "I half mean it" (12F8). Nakamura: 10 rejections in a row (1320). Branch 1720: overhear Megumi refusing Nakamura; as heir she expects an arranged marriage (1844); she wishes for a brother like him (18C4).
- Izumi gets blind drunk, mumbles his name; he and Megumi carry her home (1B88-1CE8). Next day three replies (1D9C); after "you went on a rampage" she returns angry (1EE0). Megumi's joke: "She said she loves you in her sleep" (1F88).
- **Stalker** (20A4-2720): walk her home; scream; Nakamura is knocked out at once and forgotten (2754). 2410 vs 24D4 = pervert has / has not met the hero before.
- Shrine: she trips and falls on him (2850-28DC); lucky charms (choice 29A8: traffic safety / love / safe childbirth).
- **Ending**, Christmas Eve, their izakaya: tipsy confession, "The answer?" (2E24-2E9C), kiss as a Christmas present, "grow up soon and drink with me here" (2F04, 2F20). Epilogue two years later: he is at university, she is an office worker, they live together; she wakes him up (2F50-3008).

### scena_24 - Haruka (with Emi)
- **First quarrel**: sent to the LL Room by Maria (00FC), he trips over the power cord and wipes Haruka's program (0220-02C4). A chain of "still angry" meetings (032C-07A8), then forgiven (07E0).
- "Am I grown-up?" checks: 08EC, 09F8. **Running theme: do not treat Haruka as a kid** (0894, 0A50, 14C0), paid off in s24.5030.
- She switches from 先輩 to his first name (0DF4). Birthday 5 December (0D3C). Sports festival: bad at sports, compared with Shuko (0EEC; choice 0F30).
- **Flower bed**: two versions, hero already knows Emi (10F4-) or meets her here (1554-). Same day: invitation to the amusement park, 1 November, 10:00 (choice 1384).
- **Amusement park**: coaster (1C10) or haunted house (1E18); shooting gallery, Haruka computes trajectories (1FA8). Then Mirror House, Haruka sprains her ankle and is carried piggyback (20B4-2404) or the Ferris wheel, two to a gondola (25CC-). Asked what they look like (2738: couple / siblings / parent and child), the "siblings" answer lets Emi call him **お兄ちゃん** (287C).
- Haruka, jealous, turns up at his home (2BBC) or phones: "sworn siblings" (2C58), "siblings cannot marry, but Haruka can" (2CFC-2D28), "so Emi will be Haruka's little sister" (2D44).
- She installs a "utility" on his PC (3190-3374); nothing seems to happen. **Callback**: it pops up with a birthday reminder (3B8C) and the Christmas Eve invitation (48FC).
- Birthday present: with Emi (3760-3B20; memory / plush / energy drink) or alone or none; party in a formal dress (3CA8, polite speech), or he misses it (4034).
- **Efficus Bridge** (4404): couples hold hands and watch the sunset; confession (4530), choice 4554: love / reject (4594, later friends 4824-48A0).
- **Ending**, Christmas Eve: Emi is attacked on the way (49A4; pervert versions 1st / 2nd / 3rd meeting 4A3C / 4AB0 / 4B34); Emi confesses and gives him up (versions 4CC0, 4D90, 4E50). He is late; the choice is "she's angry" three times (4EE8). Haruka waited, "Haruka is already grown-up", kiss (5030-5070). Epilogue: she skipped grades and is in his university year (50A0-515C).

### scena_25 - Emi
- Meets a shy girl who talks to bulbs (0064-0180); choice 02A4 on flowers. Tropical fish at the pet shop (05B4-0650); choice 0728 / 098C (same talk, before / after she is at ease).
- **Downpour**: choice 0BAC decides whether he thinks of Emi. She drags a heavy cover over the bulbs, in tears; they save them (0D78-0E90), then dry off by the stove in the janitor's room (1000-11D4). Haruka thanks him (121C).
- Her room full of fish tanks (1298-1454), second visit (15F0-1724), dream: a tropical fish shop.
- She comes to him crying, unable to name her feelings (178C-18AC): "You're in love" (1930); she thinks he is Haruka's boyfriend (1974). Choice 19A0 / 1BC0. Rejected: runs off, absent from school (1C6C-1DE0).
- **Ending**, Christmas Eve: phone call, attack (same scene as s24.49A4, keep the wording identical), then the flower bed where they met: long confession (2268-236C), final line in two forms (23CC / 2400 with お兄ちゃん). Haruka accepts: "best friends forever" (2460). Epilogue in two forms (24B0 polite / 2540 お兄ちゃん, casual): both work part-time at a flower shop, dream of their own; he plans a big tank and a silver arowana for her birthday, 12 March (25FC, s24.4098).

### scena_26 - Maria (Kurata-sensei)
- Friends' opinions of her: Akemi (00BC), Tomoe (01D0), Shuko (02A0); each has three answers.
- In class she catches him dreaming (03F8; choice 0430; "Once upon a time" may be marked wrong or, by luck, right).
- Akemi dumps the OHP errand on him (0594); in the LL Room he meets Maria **without glasses**: she does not need them, they make her look strict; secret (06A4-081C).
- She sees a gift for languages, proposes the English department and a recommendation (08F8-0B04), and gives him the travel book that sent her abroad: 55 volumes, every state (0C0C).
- Lessons at her flat: good-progress set (0D10-14C8) and poor-progress set (10F4-1438). Joke: the sentence she translates, "your scent is so fresh", is his thought (0E68-0EA8). His dream: see the world (14D8).
- **Omiai rumour** (15DC-1838): she turns cold and ends the lessons (18A8-1A90). Rooftop (1BA4): "I'm a poor teacher."
- **Test as a love letter** (1CA4-1E04): the exam is in English conversation; only he understands her message and finds her at the place they first talked (1E84). She refused the match but is leaving teaching for America (1EF4-1F9C).
- **Ending**: flight at one o'clock (2094), airport lounge toast, "keep chasing your dream" (22AC). Years later Etsuko flies him out (23B0-2404) and he joins her journey (2460).
- Loose comic scenes: Shuko and Akemi cut the make-up lesson and are caught (24B0-270C); stairs collision and a scolding (2758-2880); corridor patrol in the girls' building (28A8-29EC).

### scena_27 - Etsuko
- He keeps catching her spying: binoculars (0034), dressed as an electrician (0210), ear to the door at the staff meeting (03C4; warns Akemi of a surprise test 0464), in the fountain (0508; skippable), buying a report from a mystery man (0644).
- She wants to wreck Maria's omiai (0754) and sets a **quiz** (086C-0DD4): easy, medium, hard round. Pass (0E40): what really hurts her is that Maria hid the study trip (0E8C). Fail (0FA4): she has calmed down anyway.
- She vanishes: answering machine (1024), lifting a 200 kg barbell (1084).
- **Twist**: a slim beauty rings, it is Etsuko after a diet (11A0-1214). 24 December, 18:00, one hour late (1378).
- **Ending**: she shows him to Maria as her "boyfriend" to win a bet; Maria must drop her study abroad (146C-14A8). He declines the kiss (1554). (Contradicts the Maria route: separate route.)

## 2. How the date scripts (30-37) are built
All eight share one skeleton; use the same English frame, only the voice changes.
1. `# 7` "So, where should we go for our date?" + her "Let's go" (s3x.009C/00B0).
2. **He stood her up**: first time / again. Shuko headlocks and lariats him (s30.0648-0780), Izumi makes him sit and be lectured (s35.07F4-0890), Natsuki says she is not angry (s33.0820), Emi "I was lonely" (s37.0A04).
3. **Meeting**: on time / he is a little late / he is very late / she is late / she was early. Five to six alternatives in changing order.
4. **Going home**: by mood, good to poor; several versions, with "I'll walk you home" and a doorstep good night. Shuko races him home (s30.09E4); Akemi never lets him see her home (s32.0980, 0B28 - hint of a secret); Fukami curfew (s34.0B28, s36.0974, father "I'll half kill him!" s36.0994); Tomoe plays princess (s31.0B24-0B80); Emi writes it in her diary (s37.0CE0).
5. **Indoor pool** (s31.0BC0, s32.0B68, s33.1410, s34.0C94, s35.0D54, s36.0D6C, s37.0D44): the swimsuit scene, one gag each.
6. **Forgotten date**: doorbell, "Oh no, I forgot!" (same three boxes everywhere: s30.0C38, s31.0E70, s32.1040, s33.1708, s34.0F30, s35.0E4C, s36.16DC, s37.1188).
7. **Reminder on the day**, at school: always a pair, 11:00 (Sunday) / 4:00 (weekday), at **Konan Station** (s30.0CEC/0D04 and so on).
8. Name forms, then dozens of **small talks**: her opener, a three-way choice, three replies (s30.1050-). Self-contained; the reply must fit its own choice only.

Specials: Natsuki has park scenes (sun-bathing s33.0E1C, bench nap 0FF0, favourite spot 11A0, animal-ear hat 1250). Megumi is photographed for Weekly UPA! (s34.0DE0, sets up s22.17C8). Emi has an aquarium scene (s37.0F30). Haruka asks about breast size at the end of the pool visit (s36.1098-1698): comic, childish worry, translate plainly and innocently.

## 3. Voices

**The hero ({first})** - 2nd year high school (2-C), transfer student. 俺, easy-going, dry asides in （ ）. Polite です to Megumi, Izumi, Maria, Etsuko; plain to the rest. Calls them 恵さん, 泉さん, 遥ちゃん, 絵美ちゃん, 夏樹ちゃん, まりあ先生, 悦子さん, 中村さん; bare 柊子, 朱美, 智恵. Late in the endings bare 遥, 絵美, 泉; まりあさん in 26.2460 (the change matters, keep it).

**Megumi Fukami** - 21-ish, 3rd year at university, eldest sister and heiress. Calm, elegant, slightly airy; terrible cook, huge eater. 私; わ, のよ, かしら, ～なさい; trademark あら and ふふ.
- 「あら、私に何か用？」 「普通の量だと思うけど。」 「それじゃ、またね。」
- English: "Oh my", "I suppose", "Would you mind", full sentences, soft irony, never slang. Calls: 泉, 柊子, 遥, お父様 (Father), 部長さん.

**Izumi Sakai** - Megumi's best friend, same year. Big-sister flirt, drinks, teases, brave until frightened. 私; ～じゃない, ～わよ, playful ～ぞ / ～だぞ, なんてね, 冗談よ, stretched ～ and syllable dots (見・た・い).
- 「遅刻するんじゃないぞ{heart}」 「冗談よ、冗談。」 「あら、まだ５杯目よ？」
- English: contractions, "Just kidding!", "mister", "Now, now", mock-stern orders; 「～ぞ」 as "you hear?" or "young man". Calls: 恵 / 恵ちゃん, 柊子ちゃん, 部長さん.

**Haruka Fukami** - 13, turns 14 on 5 December; middle school 2-A; programming genius, small, bad at sports, wants to be a grown-up. Always 遥 for "I"; です/ですか/ですね glued to plain verbs; はいです; むぅ, えへへ.
- 「それでは、遥は行くですね。」 「遥は、怒ってるです。」 「はいです{heart}」
- **English device (use everywhere)**: (1) she calls herself **"Haruka", never "I / me / my"**; (2) **no contractions**: "Haruka is angry!", "Haruka did not know."; (3) grammar otherwise correct and sentences short: no baby talk, no lisp, no "desu"; (4) はいです = **"Yes, indeed!"**, えへへ = "Ehehe", 行くですね = "Haruka is going now." Do not add a tag to every line.
- Break the device where Japanese does: when she drops です she is hurt or with Emi, so use contractions and fragments, still "Haruka" (0E9C もうヤダ "I've had enough..." may be simply "No more..."; 0A50 中学生だもん "Haruka's in middle school..."; s36.1548; 11C8 to Emi). At the party (s24.3CA8, 3D24, 3E68) she recites perfect formal phrases: use stiff hostess English.
- Calls: 恵お姉ちゃん, 柊子お姉ちゃん, 朱美お姉ちゃん, 絵美ちゃん, お父さん. 恵お姉ちゃん needs one ruling, e.g. "Megumi-onee-chan" (Onii-chan is already fixed).

**Emi Mizuki** - 13, Haruka's classmate and best friend, 12 March birthday, only child. Shy, gentle, loves flowers and fish (お魚さん). 私; correct ですます, あの………, は、はい; casual only to Haruka and in the お兄ちゃん ending.
- 「あ、あの………、こんにちは。」 「お花が好きな人は、やさしい人です。」 「………失礼します。」
- English: soft, polite, short; "Um...", "U-um", trailing dots; contractions allowed (that sets her apart from Haruka). Thin out the stammer as she warms up.

**Maria Kurata** - English teacher, homeroom 2-C, late twenties (guess). Two registers. In class: ～なさい, ～ですよ, だまらっしゃい, わたくし once (s26.2868); calls herself 先生. In private: ～わ, ～のよ, ふふ.
- 「なにを、ボケっとしているんですか！」 「それが理由になりますか！」 「夢を追い続けなさい。」
- English: class = clipped, no contractions, "That is no excuse!"; private = warm, contractions. 先生は = "I", or "your teacher" when she hides behind the role. Calls Etsuko 悦子.

**Etsuko Ichii** - school janitor, Maria's childhood friend, stout, knows everything. わたしゃ / 私しゃ / あたしゃ, ～さね, ～さ, ～だい, あんた, そいじゃあね.
- 「気にするほどのもんじゃないよ。」 「なんでもないさね。」 「さあ、とっとと行った行った。」
- English: brisk working-class auntie: "Don't you worry 'bout it", "Off with you", "hon"; a few dropped g's, no heavy dialect. After the diet the same voice must come out of a beauty (joke). Calls: まりあ (the hero's teacher!), 青木ちゃん.

**Shuko Fukami** - 2-C, middle sister, sports and pro-wrestling fan. ボク, ～だよ, ～じゃないか, ～♪; calls 恵姉さん, 遥, 朱美, 智恵.
- 「問答無用だよ。」 「ボクの勝ち～♪」 「あ～あ、また、まりあ先生に怒られちゃったよ」
- English: tomboy, short, bouncy, "Heya", wrestling words; no attempt to render ボク in words.

**Akemi Aoki** - 2-C, loud, cheeky, short of money, hides her home. あたし, ～じゃん, ～よね, アンタ, ヤッホー, 冗談よ♪; 「やっ、もしかして、今、暇人？」 「あたしって、罪な女よねぇ♪」 「でも、遅いー。」 English: slangy, teasing, "Yoo-hoo", "C'mon". Calls 柊子, 智恵, まりあ先生, 恵さん.

**Tomoe Okada** - 2-C, bookish, writes novels, horror films, serious. 私, ですます sliding into plain; 「朱美、下品{sweat}」 「そうでないと困ります！」 「くるしゅうない、下がってよろしい♪」 English: neat full sentences, primly cross, rarely playful. Swims absurdly (s31.0C58-0CC4).

**Natsuki Ioroi** - 2-C, new transfer, fragile, tires fast, fears goodbyes (s33.0C50), loves the sun. 私, plain ～の / ～ね / ～よ; 「きっと草や木も、毎日こんなに気持ちがいいんだろうな。」 「また明日会おうね{heart}」 「ごめんね{sigh}」 English: simple, soft, wistful words, present moment, no jokes. **Keep every sun / tree / plant image (s33.0E54-0F6C), looks like foreshadowing (guess).**

**Minor**: Akiyoshi Nakamura - senior at the pizza job and tennis club president, 俺 / お前 / ～ぜ, hopeless womaniser, bluff "buddy" tone, calls the hero {last} (bare). "変態" the pervert - fake-tough Kansai: ワイ, ～や, なんやねん; give him one steady rough voice ("Whaddya want?!"), not a real-world accent. Fukami father - 私 / 君 -> 貴様, cold tycoon, then rage. Circle girls 部員A-D: chatty, all talk at once.

## 4. Terms and names
| JP | Where | Proposed English |
|---|---|---|
| エフィカス学園 / 銀座 / ブリッジ | s27.0A44; s23.1AD0; s24.4404 | Efficus Academy; Efficus Ginza (shopping street); Efficus Bridge |
| 港南駅 | s23.0E18, all dates | Konan Station |
| 男子部 / 高等部 / 中等部 / 大学部 | s26.295C; -; s24.0E80; s22.1A3C | boys' division; high school; middle school; university |
| ＬＬ教室 | s24.00FC, s26.0594 | Language Lab (LL Room if the room sign says LL) |
| 用務員室 / 職員室 | s25.0EF8; s26.08F8 | Janitor's Room; staff room |
| ＯＨＰシート | s26.0594 | OHP sheets (hero carries the heavy projector: "the OHP") |
| 運動公園 / テニスサークル | s22.0158, 0144 | Sports Park; tennis circle (university club) |
| 合宿 | s23.0DA0 | training camp |
| 深見製菓 / 深見グループ | s22.0FAC; 1DE0 | Fukami Confectionery; Fukami Group |
| 週刊ＵＰＡ！ | s22.1824, s34.0DF0 | Weekly UPA! |
| 街で見かけたあの娘 | s34.0DFC | "Girls About Town" (column) |
| ピザール | s23.0898 | Pizzale (pizza shop where he works) |
| ＴＡＣのパフォームー | s24.3190 | TAC Performoo |
| イコマズン | s27.0D34 (story s19.2520) | Ikomazun (zombie film Tomoe loves; keep the spelling everywhere) |
| 体育祭 | s24.0E80 | Sports Festival |
| 温水プール | s24.0B00 | indoor pool |
| ミラーハウス / 観覧車 / お化け屋敷 / 射的 | s24.20B4; 25CC; 1BE8; 1F40 | Mirror House; Ferris wheel; haunted house; shooting gallery |
| お守り: 交通安全 / 恋愛成就 / 安産 | s23.29A8-29B0 | charm for road safety / love / safe childbirth |
| お見合い | s26.17B4, s27.0754 | arranged meeting (first use), then "the match" |
| シルバーアロワナ / ピラルク / アネモネ | s25.25FC, s37.0F74; s37.0FAC; s25.00F0 | silver arowana; pirarucu; anemone |
| 居酒屋 / 喫茶店 | s23.02FC; s22.1A88 | izakaya; cafe |
| 英文科 / 推薦 / 補習 | s26.0980; 0A00; 259C | English department; recommendation; make-up class |
| エフィスカ / カステラ学園 | s27.0A40, 0A48 | Effiscus Academy; Castella Academy (wrong answers) |
| 柊子ラリアットォォー / チョークスリーパー | s30.070C; 0844 | Shuko LARIAT!!!; chokehold |
| レースクイーン / ＯＬ | s23.0920; 2FD0 | race queen (grid girl); office worker |
| お兄ちゃん / お姉ちゃん / 義兄弟 | s24.287C; 0F00; 2C58 | Onii-chan (glossary; plot word); お姉ちゃん has no ruling yet, "Onee-chan" would match; "sworn siblings" |

Fixed quiz facts, keep in step with the profiles: birthdays Haruka 5 Dec, Emi 12 Mar; Megumi's eyesight 0.2. Other quiz answers (s27.095C-0DEC) are not marked in the dump; translate all options neutrally, do not hint.

## 5. Puns and culture-bound jokes
- s22.2370 一撃で星になった (cartoon blow into the sky): "One punch, and he went twinkling into the night sky."
- s22.2488 拳で語り合う: "Guess we talked it out with our fists."
- s22.1620-1650 forced praise with gulps: "raw garb-- naturally raw texture", "a harmony of... urgh... ingredients". Keep the slip.
- s22.2508, s26.204C "Nakamura-san again?" phone gag: same wording twice.
- s23.1408 "from age 3 to 60": crude Nakamura joke about having no standards; suggest "Anyone with a pulse. My strike zone's huge."
- s23.28F0 "Felt great... I mean, I'm fine!": keep the slip.
- s23.2A8C-2AE8 safe-childbirth charm: Izumi draws the wrong conclusion, "a man takes responsibility"; hero: "My cousin's dog is having puppies!"
- s24.1EA4 うらめしや～ (ghost's stock line): "Boooo..." / "...Yeah, we're done here."
- s24.3190 / 31B0 TAC Performoo = Mac Performa parody; keep a near-miss of the brand.
- s23.0898 Pizzale = Pizza-La parody. s22.1824 UPA! = Weekly SPA! parody. s27.0A48 Castella = sponge cake, sounds like Efficus only in kana; still funny as cake.
- s24.4EE8 three identical choices "She's angry": must stay identical.
- s26.0E7C "Your scent is so fresh": translation sentence answers his thought; both lines must share the word "fresh".
- s26.1D58-1DE8 the exam: in English the game's "English sentence" is ordinary text; keep the 「」 as quotes and let the hero say "The test is all in English conversation".
- s26.26A8 だまらっしゃい！！！！: "SILENCE!!!!"
- s27.0768 １００万年と３日早い: "a million years and three days too soon". s27.077C "So it'll take you that long to get married?"
- s27.152C ひゅーほほほほほ: "Ohohohoho!"
- s30.110C 替え玉がただの店 (free noodle refills): Shuko suspects Megumi ate the ramen shop into closing. "a place with free noodle refills".
- s31.0B24-0B80 samurai / court talk: "Shall we be off, Princess Tomoe?" / "You have pleased us. You may withdraw."
- s31.0D5C 人類の英知: "beyond the reach of human wisdom".
- s32.0AE0 スエゼン食わぬは (a man who refuses a meal set before him...): "Never turn down a free meal, as they say!"
- s32.0EC0-0ED4 amphibian ancestors: "Go back 280 million years, maybe."
- s33.0E9C 光合成か！？: "Photosynthesis?!" (Natsuki agrees happily; do not soften).
- s37.0DC4 / 0DCC floating like まんぼう (sunfish) / 土左衛門 (drowned body, a sumo wrestler's name): Emi thinks it is a fish. "Like a floater?" -> "Is that a kind of fish?" -> "No, it means a drowned body."
- s37.0D08 diary for three days (三日坊主): "I kept a diary once in grade school. For three days."
- s35.0FB0 "I'm underage": keep; the drinking joke runs through Izumi's route to s23.2FD0.
- s36.0994 ハンゴロシにする: "I'll half kill him!", echoed in 09E0.
