# The basics of editing

In the order that matters. A clean cut with good sound and plain captions beats a messy one with great graphics.

## 1. The story

- **One video, one idea.** Write it in one sentence before cutting. A line that does not help that sentence goes, even a good one.
- **The hook is the first two seconds.** Start on the most interesting true thing: the result, the mistake, the number, the question. No "hey guys", no logo.
- **Then keep the promise.** Problem, what to do, proof, ending. Something new to see or learn every 3 to 5 seconds.
- **End on the last good word.** No fade, no "yeah, so". On a short video the ending can lead back into the start.
- Good lengths: 20 to 60 s for a reel or short. As long as it stays useful for YouTube.

## 2. The cut

- Read the transcript like a script and choose with your ears, not your eyes. Keep the last good try of each sentence.
- Take out retakes, "um", false starts and dead air. Leave a pause that is doing a job: before a big line, after a question.
- **Cut in the silence.** Just before the first sound of a word and just after the last one ends. "S", "t" and breath at the end of a word are quiet, and they are part of it.
- Pauses over about 0.35 s come out of a short video. A YouTube video can breathe: 0.5 s or more. Set it in `style.json` under `cuts`.
- Two pieces of the same shot next to each other jump. Hide the jump with a small punch-in (8 to 15 %), a picture over it, or a real change of scene.
- Listen to every join once. If a word sounds clipped, it is.

## 3. The frame

- Eyes about a third of the way down. A little space over the head. The face looks into the empty side, not out of the frame.
- Never blow a picture up past what the camera recorded. 4K wide crops to a sharp vertical video. 1080p does not.
- Punch in on the line that matters and hold still on the rest. A slow drift of 2 % keeps a long shot alive.
- Keep the natural colour of the footage. Fix exposure and white balance if they are wrong, and stop there.

## 4. Words on screen

- Captions show each word when it is said, never late. One to four words at a time on vertical video.
- Big enough to read on a phone at arm's length: 60 to 90 px on a 1080 wide frame. Heavy weight, tight spacing.
- Two fonts at most. One accent colour, on the one word that matters.
- Never over the face. On vertical video, also stay clear of the buttons:

| Vertical safe area (1080 x 1920) | |
|---|---|
| left and right | x 100 to 980 |
| top and bottom | y 270 to 1590 |
| beside the like and share buttons (below y 1150) | left of x 890 |

- A title or card stays up long enough to read twice.

## 5. Graphics

- Ask of every sentence: what would help someone see this? Real screen or product first, then a real logo, then a simple drawing. A text card is the last choice.
- One idea on screen at a time. Show the part on the word that names it, and take it away when the talk moves on.
- Give each part its own way in. The same pop ten times in a row is what makes an edit look automatic.
- Never invent numbers, reviews or names to fill a card. Use grey bars.

## 6. Movement

- Things speed up and slow down. Nothing real moves at one speed. Coming in: fast, then settle (`power3.out`). Crossing the screen: slow, fast, slow (`power3.inOut`).
  Leaving: faster than it came (`power2.in`).
- Small things take 0.2 to 0.4 s. Big moves take 0.5 to 0.8 s. A little overshoot on a pop is plenty.
- Move the whole scene one way at a time. Text that moves while you read it is hard to read.
- Change scenes with something that fits: a hard cut on a beat, a push, a zoom, a film burn. One or two kinds in a video, and three or four burns at most.

## 7. Sound

- People forgive a bad picture and leave on bad sound. The voice comes first, always.
- The tool takes out rumble, softens harsh "s" sounds, evens the level, and finishes at -14 LUFS with the peak under -1 dB. That is what phones and YouTube expect.
- A sound effect belongs to something that moves, lands with it, and sits well under the voice (volume 0.15 to 0.4). Two to six in a short video.
- Music is optional. When it is there, keep it about 17 dB under the voice (`"lufs": -32`), with no singing under talking.
- Only use music and sounds you have the right to use. See `resources.md`.

## 8. The last look

`edit verify` checks the size, length, loudness, black gaps and that every word survived. Then a person checks what a tool cannot:

1. Watch it once on a phone with sound, without stopping. Write down each moment you drift off.
2. Watch it once with the sound off. Does it still make sense?
3. Look at `qa/cuts.jpg` for flashes and jumps, and `qa/phone.jpg` for words under buttons.
4. Read every word on screen for spelling, names and numbers.
5. Is anything private readable: an address, a client, a key, a message?

## Sizes for posting

| Where | Shape | Size |
|---|---|---|
| Reels, TikTok, Shorts, Stories | 9:16 | 1080 x 1920 |
| YouTube, websites, talks | 16:9 | 1920 x 1080 |
| Feed post | 4:5 or 1:1 | 1080 x 1350, 1080 x 1080 |

MP4, H.264, the frame rate you filmed in. Upload the full file from a computer or by AirDrop: chat apps squash video. Give YouTube the `.srt` too.
