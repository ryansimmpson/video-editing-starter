# Fonts, sounds, music, pictures

## Already here, free to use in any video, also paid work

| What | Names | Where |
|---|---|---|
| Fonts | `edit fonts` lists them: Inter Tight, Inter, Archivo, Geist, Poppins, Anton, Bebas Neue, League Gothic, Fraunces, Playfair Display, Lora, Caveat, JetBrains Mono and more | each style's `assets/fonts`, open licences |
| Sound effects | `boom` `chime` `ding-1` `ding-2` `impact-1` `impact-2` `marker-1` `marker-2` `pop-1` `pop-2` `pop-3` `riser-1` `riser-2` `rustle` `scribble-1` `scribble-2` `shutter` `swish-1` `swish-2` `thump` `tick-1` `tick-2` `tick-3` `whoosh-1` `whoosh-2` `whoosh_soft` | `reels-shared/kit/sfx` |
| Music beds | `bed-calm` `bed-steady` `bed-upbeat` `bed-warm-pulse` | `reels-shared/kit/music` |
| Film burns | `burn-02` `burn-20` `burn-33` `burn-37` `burn-40` `burn-43` `burn-44`, vertical and wide | `reels-shared/kit/burns` |

The sounds, music and burns were made in code, so there is nothing to credit and nothing to clear.

## Tools for special jobs (in `~/.claude/skills/reels-shared/tools`)

| Tool | What it does |
|---|---|
| `phoneview.py` | shows a vertical video the way a phone shows it, with the app's buttons on top |
| `cleanmatte.py` | cuts a person out of the background, so words can go behind the head (Mac) |
| `cutout.py` | cuts out one still picture (Mac) |
| `picture.py` | makes pictures with your own Gemini or OpenAI key |

Each prints its own help. Run them with `~/.cache/reels-edit/venv/bin/python`.

## Good places for more

Check the licence on the page of the exact thing you take, and keep a note of it in the project.

| Need | Place | Know this |
|---|---|---|
| Fonts | [fonts.google.com](https://fonts.google.com), [fontshare.com](https://www.fontshare.com) | free for videos |
| Video clips | [pexels.com/videos](https://www.pexels.com/videos), [pixabay.com/videos](https://pixabay.com/videos), [mixkit.co](https://mixkit.co) | free. Do not make people in them seem to back a product |
| Photos | [unsplash.com](https://unsplash.com), [pexels.com](https://www.pexels.com) | free |
| Old films and photos | [archive.org](https://archive.org), [loc.gov](https://www.loc.gov), [images.nasa.gov](https://images.nasa.gov) | often free, check each one |
| Music | [YouTube Audio Library](https://studio.youtube.com), [Epidemic Sound](https://www.epidemicsound.com), [Artlist](https://artlist.io) | the last two need your own subscription. Their files are for your videos only, never for a repo or a friend |
| Sounds | [freesound.org](https://freesound.org), [pixabay.com/sound-effects](https://pixabay.com/sound-effects) | on Freesound pick CC0, or credit the maker |
| Logos | the company's own press or brand page, [simpleicons.org](https://simpleicons.org), [svgl.app](https://svgl.app) | use them to name the tool you talk about, unchanged |
| Icons | [lucide.dev](https://lucide.dev), [phosphoricons.com](https://phosphoricons.com) | free |
| Ideas for movement | [gsap.com/docs](https://gsap.com/docs/v3/), [easings.net](https://easings.net) | |

A song that is popular in the app is not free for a business account or an ad. Add it inside the app when you post, if the app allows it for your account.

## Your own screens

- **A web page:** Claude can open it and save a picture at double size. Save it in `assets/img/`.
- **A phone or an app:** screenshot or screen recording. Hide names, addresses, messages, prices and keys first.
- **Best of all:** film your own hands, desk, tools and place for ten minutes once a month. Nobody else has that b-roll.

## Making pictures with AI

Only when nothing real exists: a mood, an object, a texture. It costs money on your own account, so Claude shows the list and asks first. Put one line in
`~/.config/reels-edit/.env` yourself, never in the chat:

```
GEMINI_API_KEY=...
```

More in `~/.claude/skills/reels-shared/docs/pictures.md`. Never make a fake picture of a real person, a fake review or a fake result.
