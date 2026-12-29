# Tools and setup

Best on a Mac with Apple silicon, 16 GB of memory and 30 GB free. The basics also run on Linux, but reading on-screen text in a study and cutting a person out of the
background need a Mac.

## Once, about 15 minutes

```bash
xcode-select --install
```
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```
```bash
brew install ffmpeg node uv git
```

Then in the folder of this repo:

```bash
./install.sh
```

Then see that it all works:

```bash
~/.claude/skills/video-editing-starter/tools/edit doctor
```

## What each tool does

| Tool | What it is for | Where it comes from |
|---|---|---|
| Claude Code | does the editing with you | [claude.com/claude-code](https://claude.com/claude-code) |
| Xcode command line tools | git, and Apple Vision: cuts people out, finds faces, reads text | `xcode-select --install` |
| Homebrew | installs the rest | [brew.sh](https://brew.sh) |
| ffmpeg | cuts, crops, cleans sound, makes the final file | `brew install ffmpeg` |
| Node 22 or newer | runs the renderer | `brew install node` |
| HyperFrames 0.10.41 | turns HTML into video, frame by frame | `install.sh`, or `npx hyperframes@0.10.41` |
| GSAP | the movement in the HTML | loads by itself in each project |
| uv | makes the Python folder | `brew install uv` |
| faster-whisper | writes down every word with its time | `install.sh`. The first run downloads a speech model, about 500 MB |
| mediapipe, OpenCV, numpy, scipy, Pillow | finds the face, measures, makes picture sheets | `install.sh` |
| yt-dlp | gets a video from a link to study | `install.sh` |

Python lives in `~/.cache/reels-edit/venv`, away from everything else on the computer.

## Nice to have

| Tool | When |
|---|---|
| [Blender](https://www.blender.org) | 3D objects and landscapes (`dreamy-landscape-explainer` uses it) |
| A Gemini or OpenAI key | making pictures. Costs money on your own account. See `resources.md` |
| [OBS](https://obsproject.com) | recording your screen |
| [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) | a very noisy room. Try `"denoise": true` in `edit.json` first |
| A real editor (DaVinci Resolve is free) | long hand-made timelines. The finished file and `.srt` open in any of them |

## Filming so the edit is easy

- 4K, 24 or 30 frames a second. Film wide (16:9) and you can crop to vertical later. Leave space above the head and beside it.
- Lock focus, exposure and white balance. Put a light in front and to one side.
- The microphone matters more than the camera: a clip-on or a boom within an arm's length. Record ten seconds, listen, then start.
- Made a mistake? Stop, breathe, say the whole sentence again. The last try is the one that gets kept.
- Copy the card to the computer before editing, and keep the originals.

## When something breaks

| It says | Do this |
|---|---|
| something is `MISSING` in doctor | run the command next to it, then doctor again |
| `could not get that link` | the site wants a login or blocks downloads. Save or screen-record the video and study the file. Or run `./install.sh` again for a newer yt-dlp |
| iPhone colours look a little different | iPhones film HDR by default and it is turned into normal colour for you. To film normal colour from the start: Settings > Camera > Record Video, HDR Video off |
| `is silent` | the microphone went to another device. Find that recording and join it to the clip first |
| `'...' is not said in this cut` | the word is spelled another way in `words.txt`. Copy it from there |
| the renderer finds a problem | it names the part and the time. Fix that part in `scenes.html` or `scenes.js` and build again |
| the disk fills up | the renderer keeps a cache in the temp folder. Restart the computer to clear it |
