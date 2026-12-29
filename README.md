# Video editing starter

Edit videos with Claude Code, in your own style. You talk to Claude in plain words, and it does the cutting, captions, graphics and sound.

What is inside:

- **The basics of editing**, and a tool that does them: pick the good takes, cut out pauses and retakes, frame the face, clean the voice, add captions and graphics, export, check.
- **Everything to install**, with one command that sets it up and one that tells you what is missing.
- **A starter project** and a **style file** that is yours: your fonts, colours, pace and rules. It gets better with every video.
- **Copy a style from a link.** Paste a reel or video you love. It gets taken apart, then rebuilt with your footage and your words.
- **32 ready-made styles** to use or learn from, for vertical video, podcasts, faceless videos and YouTube.
- **Free fonts, sounds, music and film burns**, cleared for any use.

## Install

You need a Mac with Apple silicon (Linux runs the basics) and [Claude Code](https://claude.com/claude-code). It takes about 15 minutes, mostly downloads.

```bash
xcode-select --install
```
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```
```bash
brew install git ffmpeg node uv
```
```bash
git clone https://github.com/ryansimmpson/video-editing-starter.git ~/video-editing-starter
```
```bash
~/video-editing-starter/install.sh
```

At the end it prints a list of what is ready. Anything marked `MISSING` says how to fix it.

## Use it

Open Claude Code and say what you want:

> Edit ~/Movies/clip.mp4 as a vertical video.

> Help me make my own editing style. I like calm videos with big type.

> Here is a reel I love: LINK. Edit my clip in that style.

> Edit ~/Movies/clip.mp4 in the glowing-keywords style.

Your videos, styles and studies are in `~/reels`. Your original clips are only read, never changed.

## Your first day

1. Film 30 seconds. Say one useful thing. Say a sentence again if you trip.
2. "Edit this as a vertical video." Watch the plain cut first.
3. Ask for one graphic, on the one word that needs it.
4. Paste a link to a video you love and ask how it was made.
5. "Make my own style from what I liked today, and save it."

## The guides

| Guide | About |
|---|---|
| [Basics](skills/video-editing-starter/docs/basics.md) | story, cuts, framing, captions, graphics, movement, sound, sizes |
| [Tools](skills/video-editing-starter/docs/tools.md) | what each tool does, filming tips, fixes |
| [Your own style](skills/video-editing-starter/docs/your-style.md) | the style file, step by step |
| [Copy a style from a link](skills/video-editing-starter/docs/copy-a-style.md) | study, brief, build, compare |
| [Graphics](skills/video-editing-starter/docs/graphics.md) | cards, titles, numbers, lines, sound, burns |
| [Ready-made styles](skills/video-editing-starter/docs/styles.md) | all 32, and which to pick |
| [Resources](skills/video-editing-starter/docs/resources.md) | fonts, sounds, music, clips, logos, pictures |

## Good to know

- It runs on your computer. Clips are not uploaded. Claude sees the words and the still pictures it looks at.
- Learn from other people's videos, do not take from them: no footage, faces, logos, music, voices or words. Public links only.
- To update everything: `git -C ~/video-editing-starter pull`, then run `install.sh` again.

MIT licence. Fonts and other parts: [NOTICE.md](NOTICE.md).
