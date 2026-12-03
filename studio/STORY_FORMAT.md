# Dudi Dam Dam: story format (for the Director)

A story is one JSON file. The same file renders as the 16:9 main video (`--format long`, which adds a 3 s brand intro and a 3.5 s goodbye outro automatically) and as 9:16 Shorts (`--format short --scenes A-B`, with no intro or outro).

```json
{
  "title": "Dudi & Dam Dam: Pop Pop Balloons!",
  "music": "happy",            // happy | playful | sleepy | adventure | silly | party
  "seed": 11,                  // change it every day for a new melody and new flower layout
  "intro": true, "outro": true,
  "scenes": [ SCENE, SCENE, ... ]
}
```

## Scene
```json
{
  "duration": 5.5,                         // seconds (3 to 8 works best)
  "background": "meadow",                  // meadow | park | night | beach | rain | snow | room | bedroom | party | bathroom
  "transition": "iris",                    // iris (default) | none
  "camera": {"zoom": [1.0, 1.2], "focus": [0.5, 0.6], "shake": false},
  "characters": {
    "dudi":   {"x": [[0, 0.3], [2, 0.6]], "actions": [[0, "walk"], [2, "jump"], [3, "dance"]],
               "facing": 1, "size": 1.0, "y": 0, "mood": [[0, "happy"]], "enter": 0, "exit": 99},
    "damdam": {"x": 0.7, "facing": -1, "actions": [[0, "wave"]]}
  },
  "props": [
    {"type": "balloon", "color": "red", "x": 0.8, "y": 0.35, "size": 0.15, "start": 1, "end": 5,
     "motion": "float", "pop_at": 4.2, "held_by": "dudi", "hand": 1, "behind": false, "pop_in": true}
  ],
  "effects": [[1.5, "confetti", 0.5, 0.3]],          // [time, kind, x, y]: confetti | sparkles | stars | hearts | splash | pop
  "say": [[0.5, "dudi", "dudi dudi!"], [2, "damdam", "dam dam?"]],
  "sfx": [[2.5, "boing"]],                            // pop boing whoosh twinkle splash ding clap slide drop kiss snore tada
  "text": [{"value": "RED", "start": 1, "end": 3, "color": "red", "y": 0.2, "size": 0.14}]
}
```

### Values
- **x** is horizontal position, 0 = left edge, 1 = right edge. Use values below 0 or above 1 to enter or leave the screen. A value can be one number, `[from, to]` (eased across the whole scene) or keyframes `[[t, x], [t, x], ...]`.
- **y** for characters is height above the ground, in screen units (0.3 = a small leap). For props, `y` is the fraction of screen height from the top. Leave `y` out to put a prop on the ground.
- **size** for props is in screen units, roughly 0.1 to 0.2. For characters it is a multiplier (default 1).
- **actions:** idle, walk, hop, jump, dance, spin, wave, clap, sleep, laugh, surprised, sad, roll, nod, shake, float, shiver, eat. jump, spin, clap and sleep add their own sound effects.
- **mood** (optional, otherwise it follows the action): happy, surprised, laugh, sleep, sad.
- **facing:** 1 means looking right, -1 means looking left.
- **props:** ball, balloon, star, heart, apple, banana, carrot, watermelon, flower, butterfly, bubble, gift, cake, umbrella, snowman, duck, car, rainbow (use `reveal_time`), cloud, music_note, sun_face, block (use `label`, e.g. "A"), bed, tub, zzz.
  - **colors:** red, orange, yellow, green, blue, purple, pink, white, brown, black, mint, lavender, teal, sky, or any "#RRGGBB" hex value.
  - **motion:** bounce, float, spin, fall.
  - `held_by` makes a character hold the prop. `pop_at` pops it with particles and a pop sound.
- **say:** baby talk only, never real words. Examples: "dudi dudi!", "dam dam?", "bam!", "bim bom", "lalala", "hihihihi", "hahaha", "wooo!", "yay!", "oooh!", "uh oh", "mmm", "bye bye!". Ending with `!` sounds excited and ending with `?` sounds curious. Keep each line 1 to 4 words, and leave at least 0.8 s between lines from the same character.
- **text:** optional, for one-word captions only (colours, numbers, ABC). Use it sparingly, because the channel is meant to work without language.

## Rules for good videos
- The first 2 seconds must hook the viewer: something pops, flies in or surprises a character, often with a camera zoom.
- Tell one simple, visual story: a problem, then fun, then a happy ending (confetti or a rainbow). No scary, violent or gross content, and nothing dangerous for a child to copy.
- Main video: 10 to 20 scenes, 60 to 150 s. Shorts: 4 to 7 scenes, 20 to 45 s, either cut from the main story with `--scenes` or written as their own story file.
- Keep characters roughly between x 0.25 and 0.75 when both are on screen, so they also fit the vertical Shorts frame.
- The two roles are called `dudi` and `damdam`. A story may carry `"cast": {"dudi": LOOK, "damdam": LOOK}` to draw them as any of the Bubu Toons friends (see bot/cast.py and studio/draw_cast.py); without it the original Dudi and Dam Dam are drawn. Never imitate another show's characters or songs.

## Commands
```bash
python3 make.py sheet  story.json --format long  --out review.png        # one frame per scene, for the Director to look at
python3 make.py render story.json --format long  --out main.mp4
python3 make.py render story.json --format short --scenes 3-6 --out short1.mp4
python3 make.py render short2.json --format short --out short2.mp4
python3 make.py thumb  story.json --t 12.5 --title "POP POP!" --out thumb.jpg
```
Rendering is fast: about 1 second of compute for 1.5 seconds of video.
