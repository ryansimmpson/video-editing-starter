# Your own style

A style is a folder in `~/reels/styles/NAME`:

| File | What it holds |
|---|---|
| `STYLE.md` | your rules in plain words: the feeling, what you like, what you never want. Claude reads it before every edit |
| `style.json` | the numbers: colours, fonts, captions, camera, movement, pauses |
| `extra.css`, `extra.js` | only if you need them: textures, special parts, your own movements |
| `fonts/` | your own font files |

## Make one

```bash
~/.claude/skills/video-editing-starter/tools/edit style new my-look
```

Or start from a video you studied: `edit style new my-look --from STUDY`. Then work through these with Claude, one at a time, on a real clip:

1. **Three words** for how it should feel, and three it should never feel. Put them in `STYLE.md`.
2. **Two or three videos you love.** Paste the links and study them (`copy-a-style.md`). Say what you like in each: the captions of one, the pace of another.
3. **Type.** One strong font for everything and, if you like, one soft one for a word here and there. `edit fonts` lists the free ones.
4. **Colour.** One accent. The rest is white, near black and one paper colour.
5. **Captions.** Look at the same three seconds with one word at a time, a line at a time, and with the spoken word lit up.
6. **Pace.** How long a pause may be, how hard the punch-ins are.
7. **One thing nobody else does.** A paper texture, a hand-drawn arrow, a way of showing numbers. That is what people will remember.

Make one 15 to 20 second video with it, look at it on a phone, change what bothers you, then save it:

```bash
~/.claude/skills/video-editing-starter/tools/edit style save my-video my-look --replace
```

Next time: `edit new next-video CLIP --style my-look`. Write one line at the end of `STYLE.md` after every video: what worked, what to change. After five videos the style knows you.

## What is in style.json

| Part | Choices |
|---|---|
| `colors` | `ink` (words), `accent`, `ground` (behind everything), `paper` and `paperink` (cards) |
| `fonts` | `main` and `second`: file names from `edit fonts` or your `fonts/` folder |
| `captions.show` | `word` (each word arrives when said), `group` (the line at once), `spoken` (the line is up, the word being said is lit), `off` |
| `captions.words`, `size`, `weight` | most words in a line, height in pixels, 100 to 900 |
| `captions.y`, `y_wide` | how far down, 0 to 1. `y` for vertical, `y_wide` for wide and square |
| `captions.case`, `box`, `motion` | `said` or `upper`. A colour such as `"#000000"` or `null`. `none`, `pop` or `rise` |
| `captions.font`, `css` | `main` or `second`, and any extra CSS for the line |
| `camera.punch`, `punch_time`, `drift`, `move` | size of the punch-in at each cut (1.1 = 10 %), 0 for a hard one or seconds for a glide, slow push, seconds for a layout change |
| `motion.in`, `time`, `easeIn`, `easeOut`, `ease` | how graphics arrive when `scenes.js` does not say |
| `cuts.pause` | the longest pause that stays, in seconds |
| `sound.music` | a bed to use every time, or `null` |
| `layouts` | your own places for the speaker (see `graphics.md`) |

## Turn it into a skill of its own

When a style is settled, ask Claude: "Save my-look as a skill". It makes `~/.claude/skills/my-look/SKILL.md` that says when to use it, points to the style folder and this starter,
and lists the rules. Then "edit this in my-look" is all you need to say.
