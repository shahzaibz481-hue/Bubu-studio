# Bubu Toons character bible: Munna & Mama

The official look is `docs/cast/reference_official.png` (supplied by the owner, 9 Dec 2026).
These are the only two main characters. Never change their face, hair, skin tone, height or signature outfit.

| | Munna | Mama |
| --- | --- | --- |
| Who | Girl, about 6-7 | Boy, about 9, Munna's best friend (she shares everything with him) |
| Height | Same as Mama (1.15 units in Blender) | Same as Munna |
| Skin | Very fair (`#FDE8DE`) | Fair Asian, a little less fair than Munna (`#F3CDB2`), never dark |
| Eyes | Large, brown, lashes | Large, brown |
| Hair | Long dark brown, soft fringe, pink headband with a big bow on the left | Dark brown, thick and tousled with a fringe |
| Outfit | Pink floral dress with white lace hem and cuffs, pink leggings, pink shoes | Blue hoodie (white striped cuffs and hem, open zip), white T-shirt, jeans, blue-white sneakers |

## How consistency is kept

* **3D videos (Blender):** `studio/cast3d/build_cast.py` builds both characters in code from the numbers above
  (one smooth body mesh, a skeleton, face parts on the head bone). The same code builds the same characters every time.
* **AI Shorts (planned, free Kaggle GPU):** every clip starts from a picture of the characters made from the official reference,
  so the faces stay close. No AI video model can guarantee a 100% identical face; each Short is checked before approval.

## Status (9 Dec 2026)

Draft 1 of the 3D models: `docs/cast/munna_mama_draft1.png`, `docs/cast/turnaround_draft1.jpg`.
Known gaps: face lines near the eyelids, pale colours, the dress shape. Not yet used by the daily videos.

## Stories, calendar and thumbnails (9 Dec 2026)

* `bot/munna.py`: hand-written Munna & Mama stories, the daily plan, titles, descriptions, tags.
* `bot/munna_gen.py`: story patterns (lost thing, sharing, counting, sorry, magic, stuck in a tree, surprise gift,
  hungry animal; long: lost animal, treasure hunt, three wishes, the race) x things x animals x places.
* `data/munna_calendar.json`: 7 months of days (made by `tools/make_munna_calendar.py`), one long story + 2 Shorts a day.
  Run the tool again any time to extend it.
* Thumbnail: always the official picture `docs/cast/reference_official.png` with the story's title on it (owner's choice).

## Daily improvements (9 Dec 2026, branch munna-improve)

* Scan characters (the daily videos): skin moved to the bible's fair tones on load, clothes a little more colourful,
  bigger brown irises set into the face (no googly look), lash line, two shines; an open mouth with tongue follows
  the voice (lip sync) over the painted smile.
* Outdoor places like the official picture: blue gradient sky, textured grass, wooden picket fences, flower beds,
  real flowers, a cottage with a terracotta roof in the garden; warmer sunlight.
* Free AI tools checked are listed in `data/ai_tools_checked.json` (nothing is added without the owner's OK).

## Picture actors (9 Dec 2026, owner: "need best videos")

* The daily videos now use `studio/cast3d/card_actor.py`: the owner's own pictures (`docs/cast/munna_pose.jpg`,
  `mama_pose.jpg`), cut out by `tools/make_cards.py` into `assets/card_<key>.png`, stand in the 3D sets and always
  face the camera. They look exactly like the owner's art.
* Alive: blinking eyelids, a talking mouth made from the picture itself (closed smile with the open mouth painted out by
  inpainting, the picture's own open mouth stretched wider on loud syllables), breathing, bouncy walk, jumps with
  squash and stretch, dance sway, a card flip for "spin", leaning toward the speaker, soft contact shadow.
* Limits: seen from the front only; arms and legs do not bend. `BUBU_CARD=0` goes back to the scanned 3D models.
* Names on screen and in the voices: Churail (the girl) and Kharoos (the boy), from `config.json` `cast_names`.

## Daily improvements (10 Dec 2026, branch munna-improve)

* Cards cleaned (`python tools/make_cards.py`): no white outline around the hair and body (backdrop specks between
  strands removed, edge colours taken from just inside), the shoes traced by hand below the ankles (`FEET` in the tool).
* Blinking: eyelids made from the picture (`card_<key>_lid0/1.png`, `card_lids.json`): the cheek's own shading is
  fitted across the eye, soft rim, smiling lash curve. The old flat ovals showed as discs.
* Sets: leafy tree crowns (many soft leaf clumps), a patterned lawn, a glowing horizon-to-top blue sky (no blotches),
  stones along paths; rooms got a striped rug and framed pictures.
* Sound: every video mastered to -14 LUFS (YouTube level; was about -19) with a true-peak limiter; tiny fades on every
  sound in the mix so nothing clicks.

## Daily improvements (13 Dec 2026, branch munna-improve)

* Rooms: the black oval on the living-room rug is gone (an old plain rug lay in the same plane as the striped one);
  every room floor is wooden planks with seams and grain.
* Paths: sunny earth with lighter and darker patches and small pebbles (the texture used to be smeared flat).
* Meadow: a band of flower mounds, flowers and flowering bushes behind the kids (vertical Shorts showed an empty lawn).
* Sound: music dips smoothly under the voices (no pumping between words), a small soft room on the voices,
  stereo that stays full on a phone speaker, no wrap-around clicks from samples over full scale.
* Stories: two new Short patterns, `thanks` (Shukriya) and `healthy` (Taqat Wala); calendar rebuilt from 14 Dec.
* Render time: about +5% per frame (local benchmark, 8 frames of a main story).

## Daily improvements (14 Dec 2026, branch munna-improve)

* Outdoor depth like the official picture: two loose rows of distant trees behind the meadow, park and garden
  (mixed greens, sunny lime and pink blossom trees), so the background is a leafy garden instead of bare hills.
  Tree crowns are built from more, smaller leaf clumps; some near trees are blossom (pink flowers) or lime green.
* A wooden name board ("Bubu Toons", pink and blue letters, hearts, a vine of flowers) in the garden and the park,
  like the board in the official picture. The sun is yellow again (it burnt out to a pale disc).
* Rooms: windows show a garden (sky over green treetops) instead of a flat pale light; flower pots on the window
  sill and the bookshelf; the bedroom is lilac (the pale blue looked grey in the warm light); kitchen and bedroom
  floors are honey wood; the kitchen worktop is cream stone (was grey).
* Music: the bells-only intro of the song plays once; it used to come back every 18 bars (about every 35 s) and,
  with the voices ducking the music, sounded like the music dropping out. Every other chorus has a second tune.
* Render time: small glows (leaves, roof tiles, clouds, pictures, the board) are no longer sampled as lights and
  the distant trees are unlit, so the richer sets cost about +5% per frame (local benchmark, 5 places).
* Animation: Munna & Mama ease into a new action or mood over about 0.3 s (the sad slump, the end of a nod and
  the surprise stretch used to pop on one frame); the jump's stretch in the air is eased (it snapped at take-off
  and landing). Checked frame by frame on a whole Short: the only remaining jumps are camera cuts and fast landings.

## Daily improvements (15 Dec 2026, branch munna-improve)

* Colour: Blender's "Khronos PBR Neutral" view instead of AgX. The children now have exactly the colours of the owner's
  pictures (fair skin, white T-shirt, pure pink and blue); whites are white. The ffmpeg grade is only a touch (`GRADE`).
* Black flashes fixed: in the 14 Dec test two of the 20 machines lost the lawn's or the sky's material (every 20th frame
  black there). Every place now starts with a fresh render engine, each picture is checked (`black_hole`) and made again,
  and the finish job checks once more.
* Movement: forearms swing at the elbow (`python tools/make_arms.py` cuts them out; run it after `make_cards.py`), the head
  tilts, nods and turns to the speaker on its own, the girl's hair and skirt follow. Upper arms and legs still do not bend.
* Sets: trees of real leaves and five-petalled blossoms, blades of grass, wavy garden paths, tiled roof, puffy clouds,
  a round ringed rug, a real birthday cake on a table with a cloth.
* Sound: every place has its own quiet bed (birds and a breeze, crickets, rain, waves: all synthesized); softer clap, fanfare
  and hearts (the old hearts sound began with a hard click).
* Render time: about -12% per long-video frame (local benchmark, 8 frames), places are built 5x faster.
* Things: real 3D models (`studio/props3d.py`, 24 of them: ball, balloon, gift, fruit, cake, car, train ...) instead of flat drawings, also on
  the thumbnails; what still is a drawn card (butterfly, bubble) is no longer cut in half.

## Jointed puppets (15 Dec 2026, evening; owner: "animations are not realistic yet, colours and models are fine")

* `studio/cast3d/puppet.py` + `tools/make_rig.py` (after `make_cards.py` and `make_arms.py`): the owner's pictures cut into body,
  arms (shoulder, elbow) and legs (hip, knee, ankle). Walks follow the ground covered (no sliding feet), faces turn and look
  up and down, jumps crouch and land softly, hands really clap, wave and talk along. `BUBU_PUPPET=0` goes back to the cards.
* Limits: still seen from the front; a child walking sideways turns the face, not the whole body.

## Solid 3D children (15 Dec 2026, night; from the owner's model sheet, `docs/cast/sheet/`)

* `solid.py` builds real 3D figures in our own code: the outlines of the front, side and back pictures give the shape, the
  pictures are laid on the surface. `solid_actor.py` gives them bones (elbows and knees worked out from where hands and feet
  go), `faces3d.py` the expressions (smile, sad, surprised, cross, laughing, blinking). No AI model, no paid tool.
* They turn toward where they walk, steps follow the ground, hands reach, clap, go to the cheeks; the head looks at the speaker.
* `BUBU_SOLID=0`: the jointed pictures (`puppet.py`); `BUBU_PUPPET=0`: the flat cards.
* Needs: tools/make_cards.py, make_arms.py, make_rig.py, sheet_views.py, apose.py (only when the pictures change).
* Talking (same night): `lipsync.py` (from the Devanagari words and the loudness of the voice) picks one of the eight mouths of the
  model sheet (`faces3d.Face`); eyes look aside, brows move. A held thing is really in the hand (`hand_world`). Softer light on the
  children, shallower focus. `tools/talk_sample.py`: a story in which the two speak themselves.

## Daily improvements (16 Dec 2026, branch munna-improve; includes the solid children of branch cast3d-real)

* Hair (`hair.py`): real tapered, curling locks over the round head. Mama: thick and tousled; Munna: long soft waves from under a
  real 3D headband to past the shoulders (they follow the head and swing). No second bow or smeared hair at the side any more.
* Faces: open mouths keep the whole upper lip (the dark inside read as a moustache); clean skin under the chin; arms hang
  naturally; plain denim under the T-shirt.
* Animals: one melted skin each (`render3d.fused`) with big heads and eyes, pale bellies, muzzles and paws; tabby stripes work again.
* Places: the street has gabled houses, arched doors, flower boxes, awnings and flags; rain is a green garden with a rainbow and
  falling drops; night is a moonlit garden with lit windows; the school has a board with A B C 1 2 3.
* Shorts: an animal mostly outside a close shot of a child is left out (it showed as a strip at the edge).
* Sound: soft footsteps on grass, earth or floor exactly when a shoe lands; voices less boxy and clearer on a phone speaker.
* Checked: hands, head and body frame by frame on two Shorts and 150 s of a long story: jumps only at camera cuts.
* Render time (local, per long-video frame, against main): the children cost +8%, the new street / rain / night sets more; a faster
  denoiser pre-pass takes a quarter off every frame (same picture), so the day should end up a little faster than before.

## Daily improvements (17 Dec 2026, branch munna-improve)

* Faces: the cheek runs on to the ear in the face's own skin (`solid.cheeks`; a pale box showed from the side), a small closed
  frown when sad, laughing closed eyes as on the model sheet, whole eyelids, no smudge beside the mouth, less "lipstick".
  In low and high shots the children look toward the camera (only the chin was seen from below).
* Hair: Munna: big soft waves that run together, smooth over the crown, strands at the temples; Mama: curling clumps and a
  round, full top. Munna's flower earrings. Round shoulders (spikes before), a bell skirt in the side view (it bulged).
* Hands: the wrist bends and turns, so open hands with fingers are seen instead of fists (`SolidActor._wrist`).
* Places: living room (turquoise sofa, teddy, toy train), kitchen (painted doors, tiles, enamel pots, fruit), bedroom (daisy
  blanket, toy box, stars), bunting on the walls; the beach is a real seaside; the park has a slide and swings.
* Stories: `seaside` (long), `castle` and `slide` (Shorts); the calendar lets the kinds of Shorts take turns.
* Sound: the instruments stand at their own places (real stereo, safe on one speaker); under a voice only the part of the
  music where words live steps back. The narrator's voice is unchanged.
* Render time (local, 20 frames, nothing else running): +2% (long) to +4% (Shorts) per frame; the children and their
  faces are now worked out once per machine instead of once per video, which wins back about as much.

## Daily improvements (20 Dec 2026, branch munna-improve; the 17 Dec work is merged into main)

* Munna: white lace cuffs and a lace hem as real frills (`solid.frill`, `solid.hem`), an even round bell skirt, the big bow of the official
  picture, the whole headband down to the ear (the hair stays behind it), long hair in one fall instead of two bunches.
* Mama: the real front of his jeans (`solid.jeans_front`; a plain patch stood out like shorts), the hoodie's hem clean all round.
* Both: clean forearms and fingertips (`solid.arm_picture`), clean temples (a grey smudge / a straight hair edge), whole eyebrows;
  a blink in surprise is a plain blink (it showed laughing eyes).
* Places: butterflies that fly, seagulls, hot-air balloons, drifting clouds (`Sets.life`, `Sets.move`: pure functions of the time), high clouds and
  a brighter blue in low Shorts; the cottage with an arched pink door, climbing roses, shutters, window boxes, dormer and chimney; a colourful classroom.
* Colour: the 4K copy no longer gets a vignette (6% darker, and only in videos that fitted the upload limit); long stories get a bit rate
  that fits the limit, so they are 4K too.
* Sound: `narrate.soften_s` holds back the hiss of "s", "sh", "ch" (it was nearly as loud as the vowels, every two seconds).
* Stories: Shorts `echo` (kind words come back) and `hide` (Bobo's funny way to hide); calendar from 21 Dec planned again.
* Not done / next: voices by the owner's choice (Libra-TTS, ZONOS3-Mini), gestures from the voice (OpenANI-1).
* Mama from the side: his trousers' own side picture (cargo pocket), the back of the hoodie in the same blue as the front.
* Fixed on the way: a spinning thing sank into the ground half of the time (it turns like a top now); children side by side walk in two lanes
  (`Stage3D.lane`; they went through each other in the race); no brown smudge (the smile's dimple) on sad and surprised cheeks.

## Daily improvements (21 Dec 2026, branch munna-improve; the 20 Dec work is merged into main)

* Mama's hair closer to the official picture: tousled on top but close to the head and neat over the ears (the loose ends stood off all
  round like a nest), a warmer dark brown with a sheen (it read as a black helmet in close shots).
* Munna's hair: longer, rounder waves (the short ones looked like tight ringlets beside the picture's soft waves).
* Seaside: warmer sand, a deeper turquoise sea that is less of a mirror, a bluer horizon, greener islands (the beach close-ups were the
  palest frames of the day).
* Bathroom: aqua tiled walls with a row of coloured tiles, a sink with a round pink mirror, two toothbrushes in a cup, a tub with foam
  and rubber ducks, striped towels, a flower pot (it was a pale room with one white box).
* Stories: Shorts `brush` (bedtime tooth-brushing, in the new bathroom) and `shapes` (round, square, star: a guessing game); both are
  learning Shorts (Mon/Wed/Fri). Calendar from 22 Dec planned again; they first come on 23 Dec.
* Sound of yesterday's test video measured: -14 LUFS, true peak -2.3 dB, no clicks found; nothing changed there today.
* Render time (local, 8 frames each, measured twice because of noise): long video and Shorts the same as before.

## Daily improvements (22 Dec 2026, branch munna-improve; the 21 Dec work is on main)

* Colours like the official picture: the dress's pink and the hoodie's blue are deeper (`solid.richer`: only strongly pink / blue
  pixels; skin, lips, white lace and hair stay as painted). Measured: pink 246/140/178 -> about the picture's 252/121/175.
* No grey band under Munna's chin when she looks up: surfaces that face the ground keep their own warm colour (`UNDER` in
  `solid_actor.py`; the scene's light there was only the green-grey bounce).
* Munna's long hair now reaches her hips as in the official picture (it ended at the waist), with darker roots and a warmer band
  of shine (the picture's hair is glossy; ours was flat); checked from the front, side and back.
* New pose `proud`: arms folded over the chest, chin up, a big smile (the official picture's pose). The moral at the end of every
  long story is said with it (held for the whole line); the friend claps.
* Stories: Shorts `brave` (Bahadur Munna: the big slide, one, two, three, "I did it!") and `please` (Jadoo Ka Lafz: please and
  thank you); both use the folded arms. Calendar from 23 Dec planned again (they come in the Sunday friendship mix).
* Render time (local, 4 frames, measured twice): the same as before (within 1-3%, the noise of the machine).

## Daily improvements (24 Dec 2026, branch munna-improve; the 23 Dec work is merged into main)

* Munna's long hair is one full curtain as in the official picture: more locks (23/25/21 in the three layers) and wider below
  the shoulders (about 11% wider at the elbows). From the front it read as two narrow bunches beside the arms, with the
  garden showing between the locks.
* New long story `birthday` (Mama Ki Salgirah): Munna seems to forget Mama's birthday but is secretly making him a gift
  with her own hands (bedroom), decorates a cake and counts the nine candles (kitchen), a surprise party with balloons;
  moral: a gift made with love is the most precious. Seven gifts (kite, crown, flower, star, car, boat, plane). On the dashboard.
* New long story `rainy` (Kaghaz Ki Kashti): rain spoils the game outside, Mama folds paper boats (count the folds), Munna's
  comes out crooked but floats too, the boats sail in a puddle under the rainbow; moral: every weather is fun with a little idea.
  The rainy garden got a bigger puddle in the middle for the boats (they sat on the grass).
* Calendar re-planned from 25 Dec (the weekly rule: past days kept); the new stories first come on 15 Jan and 7 Mar.
* Mama's hair: more and a little narrower clumps whose tips flick out more, so the outline is tousled pieces like the
  official picture (it read as one smooth helmet in close shots). Render time the same (2 runs of 4 frames).
* Street: a warm brick-paved lane (honey and terracotta bricks, cream joints, soft patches) instead of one pale beige road
  with white markings; it filled the lower half of the picture and gave the palest frames of the 23 Dec test video.
* Render time (local, samples 5): hair the same as before (4 frames of a long story: 54 s old, 48 s new, machine noise);
  street frames about +7% (2 runs of 4 frames); the street is only a few scenes of some stories, so the day stays the same.
* Free AI check: three more tools looked at, none proposed (see `data/ai_tools_checked.json`).

## Daily improvements (25 Dec 2026, branch munna-improve; the 24 Dec work is merged into main)

* Voices act along (`saga.MOOD_VOICE`, filled in `bot/munna.py`): a line acted with a jump, surprise, laugh, clap or dance is said a
  little quicker, higher and louder; a sad or sleepy line slower, lower and softer (a few % and Hz, about 1-2 LU; the narrator half
  as much). Same voices as before, so Munna and Mama always sound like themselves. Not heard yet on this machine (the voice service
  is not reachable from here); the GitHub test run makes the real voices.
* Kitchen: sunny yellow walls with an orange lower wall and aqua and pink tiles (pale mint and pastel tiles were the least colourful
  room of the 24 Dec test video).
* Seaside: every island has a sandy shore, leafy bumps in several greens and two or three palms (each was one flat lime blob);
  the beach umbrella in deeper colours with a little glow (its shaded underside was grey and olive).
* Party room: gifts in both corners, two balloon bunches tied to the floor, paper confetti (the wide shots showed a big bare floor).
* New Shorts: `colours` (Rang Birange: red, yellow, green, blue, pink balloons / stars / flowers, then her pink dress and his blue
  hoodie; learning, Mon/Wed/Fri) and `shadow` (Kaun Hai Peeche?: Munna is followed by... her own shadow; funny mystery, Thursdays).
  Calendar re-planned from 26 Dec (past days kept); they first come on 28 and 31 Dec.
* Render time (local, samples 5, single frames): beach, kitchen and party frames the same as before within machine noise
  (beach 9.5 s for 2 frames before and after; party 6-7 s a frame).
* Free AI check: three more looked at, none proposed (`data/ai_tools_checked.json`).

## Daily improvements (26 Dec 2026, branch munna-improve; the 25 Dec work is merged into main)

* Mama's hood (`solid.hood`, `solid.hood_picture`): a soft blue roll lying round his neck, on the shoulders and standing up a
  little behind, open in front where the zip and the white shirt are, in the hoodie's own blue (darker inside the roll). The
  official picture shows the fallen-back hood framing his neck; ours had only the thin front edge, so the neck stood bare like a
  stalk in close shots. Checked from the front, the side and in a head shake (60 frames: no popping, nothing pokes through).
* Living room: fresh leaf-green striped walls and a coral lower wall (it was peach and orange, like the yellow kitchen: one warm
  orange room after another); the turquoise sofa stays (green + turquoise + pink dress looked the most colourful of 5 tries).
* Munna's long locks a little wider below the ears (up to 26%), so they overlap into one fuller mass beside her cheeks
  (close shots showed thin strands with the room between them). Same number of locks, same render time.
* Bathroom: a deeper aqua wall and deeper pink floor tiles (a survey of all 14 sets: it was the palest one in use, colour
  0.32; now 0.38).
* New Short `road` (Ruko, Dekho, Chalo!): Mama's ball rolls to the street, Munna stops him, a car goes by (vroom), look left,
  right, left, and cross only holding Ammi's hand; moral: stop, look, then go, always with a grown-up. Learning (Mon/Wed/Fri).
  Calendar re-planned from 27 Dec (past days kept); it first comes on 28 Dec.
* Tests: yesterday's test (`test_mood_voices_and_colour_shorts`) was written after the list of tests was made, so it never ran;
  the list is now made at the end (29 tests, all pass). New test for the hood, the living room and the road Short.
* Sound of the 25 Dec test video measured: -14.2 LUFS, true peak -2.1 dB, no clicks; nothing changed there today.
* Render time (local, 8 frames at the daily size): long story 135.2 s before, 134.9 / 137.3 s after (machine noise);
  a Short 111.5 s before, 111.8 s after.
* Free AI check: three more looked at, none proposed (`data/ai_tools_checked.json`).

## Daily improvements (27 Dec 2026, branch munna-improve; the 26 Dec work is merged into main)

* Mama's skin (`solid.skin_glow`, used for all his pictures, faces too): in the renders his face, ears and neck were a dull
  grey-beige (cheek about 224/165/135) against the official picture's warm peach (253/192/163). Skin tones only (orange hues,
  not too strong, not dark) get their shaded tones lifted and a little more warmth; his hair, the white T-shirt and the blue
  hoodie stay as painted (checked pixel by pixel), and Munna (who already matched) is not touched.
* Party room: a confetti-dot wallpaper (`Sets.dots_wallpaper`: round dots in white, yellow, blue, green, lilac and coral on the
  pink wall; Voronoi cells, one dot each). It was pink stripes on pink, so close shots showed one bare pink wall (the palest
  frames of the 26 Dec test video, colour 0.35). A first try with small dense dots was too busy behind the faces; now about one
  dot per 1.6 m, on a little deeper pink. Colour of a party close shot 0.499 before, 0.504 now; the wall part 0.405 -> 0.413.
* New long story `picnic` (Picnic Ki Tokri): count five fruits for the basket (kitchen), a ball game in the meadow, a hungry
  little goat eats from the basket, Mama is cross, Munna says it is hungry: one for him, one for us; the peels go in the bin.
  Moral: share, and keep the park clean. Things: apple, banana, watermelon, orange. On the dashboard. Note: a scene shows
  only one model of each kind, so counting is told with the number on screen, not five copies.
* Goat (`ANIMAL_LOOK["goat"]`, used in the picnic, the lost-animal story and the animal Shorts): white with a pink muzzle and
  nose, long side ears with honey insides, a longer snout, little horn buds even on a kid, a small beard on a grown goat. The
  tan goat with a black nose read as a puppy next to the children.
* New Short `tap` (Nalka Band Karo!): Mama brushes with the tap running and running, Munna: close it, water is precious;
  tap shut while brushing, open to rinse, every drop saved earns a shiny star. Learning (Mon/Wed/Fri), bathroom. The `road`
  Short (26 Dec) also got its own teaser line ("Mama ki gend sadak ki taraf! Ab kya hoga?"; it had the general one) and its dashboard card.
* Calendar re-planned from 28 Dec (past days kept).
* New test `test_mama_warm_skin_party_dots_and_picnic_story` (30 tests).
* Render time (local, 8 frames of the birthday story at the daily size, incl. party frames, two runs each): 84.5 / 83.2 s
  before, 83.0 / 82.6 s after: the same.
* Free AI check: four more looked at (three small Urdu models without licence or voice details, Sarvam Bulbul: no Urdu,
  paid), none proposed (`data/ai_tools_checked.json`).
