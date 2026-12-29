# Copy a style from a link

Paste a link and say "edit my clip like this". The aim is to learn how it is made and rebuild that with your own footage, words, fonts and pictures. A style is free to learn from.
The video itself belongs to someone: never use its footage, people, logos, music, voice or words, and do not present the result as theirs.

## 1. Get it and measure it

```bash
~/.claude/skills/video-editing-starter/tools/edit study "LINK" --name NAME
```

- Instagram, TikTok, YouTube, X and most other sites work when the post is public. A long video needs a part: `--from 0 --to 60`.
- **Blocked or behind a login:** stop there. Ask for the file or a screen recording, then study that. No cookies, no accounts, no tricks.
- **A before and after video:** study only the After. `--crop 0.4,0.2,0.55,0.6` keeps that part of the picture (x, y, width, height as shares), `--from` and `--to` that part of the time.

It writes `report.md`, `frames.jpg` (one a second), `sheet.jpg` (one for each layout), `moves.jpg` (every cut and move, frame by frame) and `brief.md`.

## 2. Look, then look again

Open all three pictures. The numbers are a first guess and miss things: small captions, thin lines, textures. Then look closer at whatever is still unclear:

```bash
cd ~/reels/studies/NAME && ffmpeg -ss 3.2 -t 1 -i ref.mp4 -vf "fps=24,scale=270:-2,tile=8x3" -frames:v 1 close.jpg
```

To measure one move (how long, how far, which curve), when it happens on a plain background:

```bash
npx hyperframes@0.10.41 measure curve ref.mp4 --start 3.2 --end 4 --roi 240,280,600,540
```

## 3. Write down every part

Fill in `brief.md`. This is the step that decides how close it gets. One row for each thing you can see or hear, with how it moves in seconds and how it leaves. Check for:

- where the person is and how big, and what hides each cut
- captions: how many words, how they arrive, what makes a word special
- titles: which kinds of fonts, how tight, how big next to each other
- graphics: what each one pictures, how it is built up, how long it stays
- the background: flat, or paper, grain, glow, grid? Measure the colour, do not guess it
- the changes between scenes, and how often
- sound: music or none, what gets a sound effect
- the shape: what the first two seconds do, and what the ending does

Say which three things make it look like itself. Those have to be right. The rest can be simpler.

Then check `docs/styles.md`. If one of the ready-made styles is already close, start there and change it: it will be better than starting from nothing.

## 4. Make the style

```bash
~/.claude/skills/video-editing-starter/tools/edit style new my-look --from NAME
```

The measured captions, colours and pace are filled in. Correct them, choose the closest free font (`edit fonts`), and write the rules in `STYLE.md`. Textures and special parts go in
`extra.css` and `extra.js`. Real pictures often carry a look: when the original stands on photos, use your own photos or make some, not empty shapes.

Several edits shown in one video: take the parts you like, and do not try to mix them all into one style.

## 5. Build 10 to 15 seconds first

Use your own clip and your own words. Pick a stretch with the same jobs as theirs: a hook, one point, one graphic.

## 6. Put them side by side

```bash
~/.claude/skills/video-editing-starter/tools/edit compare my-video NAME --ref-at 0.5,3.2,6 --at 0.5,4,7.5
```

Pick the same kind of moment in both. Also compare a strip of a move (the `ffmpeg` line above works on `renders/draft.mp4`), because most of the difference is in the movement. List what
is off, biggest first: size and place, then type, then colour, then timing, then texture. Fix, compare again. Three rounds is normal.

## 7. Make it yours

Change at least the fonts, the colours and one signature part before you use it. Then save it (`your-style.md`), and note in `STYLE.md` where it was learned from.
