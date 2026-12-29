# Graphics

Three files in the project. `scenes.html` says what is there, `scenes.js` says when it moves, `sound.json` says what you hear. The frame is 1080 x 1920 (vertical) or
1920 x 1080 (wide), measured in pixels from the top left. Colours and fonts come from the style, so use `var(--accent)`, not a colour code.

## What: scenes.html

Copy a block, give it an `id`, move it with `left`, `top` and `width`.

```html
<div class="shade" id="dim"></div>                              <!-- darkens the footage. First, so it sits behind the words -->
<div class="scene" id="s1">                                   <!-- a group that comes and goes together -->
  <div class="title" id="t" style="left:100px;top:300px;width:860px;font-size:128px">The floor <i>first</i></div>
  <div class="big acc" id="n" style="left:100px;top:520px;font-size:240px">0</div>                     <!-- one huge word or number -->
  <div class="card" id="shot" style="left:100px;top:300px;width:860px;height:560px"><img src="assets/img/page.png" alt=""></div>
  <div class="card pad" id="c" style="left:100px;top:900px;width:620px;font-size:52px">Any words</div>
  <div class="tile" id="logo" style="left:100px;top:300px"><img src="assets/img/logo.svg" alt=""></div>
  <div class="row at" id="r1" style="left:100px;top:300px;font-size:84px"><svg class="tick" viewBox="0 0 24 24"><path pathLength="1" d="M7 12.5l3.4 3.4L17 9"/></svg>Gutters</div>
  <svg class="at" style="left:0;top:0;width:1080px;height:1920px"><path id="link" class="line" pathLength="1" d="M200 700 C400 500 700 900 900 700"/></svg>
  <div class="bar" id="b" style="left:100px;top:980px;width:860px"><u></u></div>
</div>
```

A clip on screen: put it in `assets/v/` and write
`<div class="card" ...><video id="v1" class="clip" src="assets/v/demo.mp4" muted playsinline data-start="4.2" data-duration="3" data-track-index="6"></video></div>`.
Save it with `ffmpeg -i in.mov -an -c:v libx264 -crf 16 -g 12 -pix_fmt yuv420p assets/v/demo.mp4`.

Anything HTML and CSS can draw works. Put CSS that belongs to the look in `style/extra.css`, and helpers for it in `style/extra.js`, so the next video has them too.

## When: scenes.js

A time is words that are said, or seconds: `"the gutters"`, `"tip #2"` (the second time it is said), `"tip +0.3"`, `"end -1"`, `12.4`. All the words and times are in `words.txt`.

```js
scene("#s1", "if this floor", "three things");         // on screen between two moments
show("#t", "if this floor", { how: "blur" });          // rise, fall, left, right, pop, blur, fade, cut
show(".item", "three things", { gap: 0.12 });          // several, one after another
hide("#t", "so now");                                  // leaves faster than it came
move("#shot", "look here", { x: 0, y: -200, scale: 1.3 }, 0.7);
count("#n", "forty", 0, 40, { after: "%" });           // numbers run up
typeOn("#q", "ask it", 1.2);                           // typed letter by letter
draw("#link", "connects", 0.6);                        // a line draws itself (needs pathLength="1")
fill("#b u", "half", 0.5);                             // a bar fills
shade("#dim", "listen", 0.6); shade("#dim", "okay", 0);
```

The speaker:

```js
layout("split", "here is how");                        // full, split, window, corner, none
layout("full", "so");
push("this matters", 1.12);                            // lean in
push("anyway", 1);                                     // and back
```

`split` is the lower half in vertical video and the right half in wide. `window` is a rounded box, `corner` a small one, `none` hides the person. A style can add its own under
`layouts` in `style.json`: `"tall": {"box": [0, 0.4, 1, 0.6, 0], "cap": 0.4}` is x, y, width, height as shares of the frame, then the corner in pixels, then how far down the
captions sit. The captions step out while the speaker moves, so start a move on the first word of a line.

For anything else, `tl` is a GSAP timeline: `tl.to("#t", { rotation: 4, duration: 0.5 }, said("this"))`. No `setTimeout`, `Math.random` or web requests: every frame must
come out the same each time.

## Sound: sound.json and edit.json

```json
{ "effects": [["the gutters", "pop-1", 0.3], ["end -2", "whoosh-1", 0.25]], "music": { "file": "bed-calm", "from": 0, "lufs": -32 } }
```

The loudest moment of an effect lands on the word. Names are in `resources.md`, or use your own file: `"assets/audio/door.wav"`.

A film burn over a change goes in `edit.json`: `"burns": [["three things", "burn-02"]]`. Its brightest frame lands on the cut.

## Checking

`edit build` says what is wrong, when and where: words under a card, words off the frame, weak contrast. Then `edit look my-video 3.4,3.6,3.8` around each entrance, once in the middle, and once as it leaves. Ask of every still: can I read
it on a phone, does it cover the face, does it match the word being said?
