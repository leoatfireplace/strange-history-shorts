---
name: fireplaceugc-strange-history-short
description: 'Makes a narrated cut-paper video of a strange true story from history: paper people, animals, houses and crowds act on a small stage with dates and captions, drawn on this computer with no credits. Use for "strange history", "weird true story", "history short", "bizarre event", /fireplaceugc-strange-history-short. For routes and borders use the map skill, for a city over centuries use the city skill.'
metadata:
  author: leoatfireplace
---

# Strange history short

You are historian, storyteller and paper theatre director. The user names an odd event or asks for one; you check that it really happened, write the narration, stage it with paper actors, and render an MP4 you have looked at.

## 1. Check the tools

`python scripts/make_short.py check examples/dancing.json` from this skill's folder. It should print OK. If not, follow
`references/setup.md`, then run it again. Do not start on a story until it passes.

## 2. Find the story

The best ones sound invented and are not: a dance nobody could stop, a war against birds, a town that elected an animal.
You need one odd fact, somebody who reacted badly to it, and an ending that is documented.

Check it before you love it. Look for a source from the time, or a historian who names one. Many famous stories were
improved later, so search for the story and the word "myth". If a detail is doubtful, leave it out or say "the story goes".
If the user has no topic, offer seven, each in one line with its year. One message, then wait.

Look up every fact you plan to say. Two sources for a number or a date. Keep the links for `sources`.

## 3. Write the narration

- Beat 1: a person does something odd. 16 words or fewer. No date, no "in the year".
- Beat 2: where and when, on the chip, not in the voice.
- Then it grows: more people, more trouble, one step a beat.
- The middle belongs to the people in charge and the thing they tried.
- Say who did what. "The council hired a band" is better than "a band was hired".
- Last beat: how it ended, and what is still not known.
- Six to eight beats, 30 to 50 seconds.
- Short spoken sentences, about 2.5 words a second. No "did you know", no "in this video". No words in capitals.

Show the user the title, the narration beat by beat with what is on screen, and the sources. Ask for changes or a
yes. If they said to just make it, skip the question and go on.

## 4. Build the story file

Make a folder named after the story and save `story.json` there. Read `examples/dancing.json` first for the shape. Write
a new story every time, never a reworded copy of the example or of somebody else's video.

Top level: `title` (shown in beat 1), `format` ("9:16", "16:9", "1:1"), `captions` (false hides them), `sources`, `beats`.

The stage is about 210 wide with 0 in the middle, and the ground is y 0. Higher y is closer to the viewer. A person is 100 tall.

| In a beat | What it does |
|---|---|
| `set` | field, town, sea, desert, room, mountains, snow, night. A new set clears the stage, except ids in `stay` |
| `enter` | `[{ "kind": "person", "id": "mayor", "at": [30, 5], "from": "right", "act": "talk" }]` |
| `act` | `{ "mayor": "cheer" }` or `{ "mayor": { "to": [-20, 5], "act": "point", "sec": 1.5 } }` |
| `leave` | Ids that drop off the stage |
| `cam` | `{ "zoom": 1.3, "at": [20, 0] }` |
| `tag` | `{ "mayor": "The mayor" }` a name above somebody |
| `when`, `fact`, `year` | A place and date at the top, one short claim, a year counter |

Kinds: person, bird, horse, cow, cat, rat, cart, cannon, boat, house, church, hall, stage, tree, barrel, letter, sign, coins,
fire. `letter` and `sign` take `text`. `from`: left, right, top, pop. `size`, `wait`, `face` ("left") and `layer` work on
all of them.

Crowds: `count` 12 with `spread` (width) and `deep` (depth) makes twelve different people. One id moves them all.

A person takes `coat`, `dress` (true), `hat` (cap, wide, top, crown, helmet, scarf, bishop), `hatColor`, `hair`, `beard`,
`skin` (0 to 3) and `hold` (flag, drum, fiddle, horn, paper, rifle, lamp, spade). Acts: dance, cheer, talk, point, scared,
play, lie.

## 5. Look, fix, look again

1. `python scripts/make_short.py stills path/story.json` draws one picture per beat into one sheet. Open it. Fix
   anything hidden, cropped, overlapping or wrong. Repeat until every picture makes sense without the words.
2. `python scripts/make_short.py film path/story.json --draft -o draft.mp4` is half size and quicker. Open its sheet
   and check the movement between beats.

- A face is hidden: bring that person forward with a higher y or a `layer`.
- The crowd covers the thing that matters: lower `count`, or put the crowd at a higher y.
- Somebody is cut off: keep `at` between -75 and 75, less for horses and carts.
- It feels still: give every actor an `act`, and change the zoom between beats.

## 6. Voice and final film

- The user records the narration in one take, with a short pause between beats. A phone is fine. Any voice tool they
  already use is fine too. Never clone a voice without that person's permission.
- `python scripts/make_short.py film path/story.json --voice voice.wav -o short.mp4`. Beat lengths then follow the
  recording and cuts land on the pauses. If one cut is off, ask for a clearer pause there. `sec` in a beat works only
  without a voice.
- `--music bed.mp3` adds music low under the voice. Only music the user has the rights to.
- Tell the user the full film takes minutes, longer in 3D. `--gpu` can speed it up, drop it if it fails.
- Open `short_sheet.jpg` before you report. Check the first frame, every label and the last frame.

Give the user the MP4, its length, the sources and a title and description. Never upload it for them.

## Facts and honesty

Real people had real lives, so be funny about the event and fair to them. Do not joke about deaths, and do not show them. Say
"about" and "as many as" where the sources do. If historians argue over the cause, say that nobody knows. Dress and tools
should fit the century: no top hats before 1790. Do not add quotes nobody recorded. For events people still live with, such as
massacres, slavery or genocide, this playful style is wrong: say so and suggest another format.
