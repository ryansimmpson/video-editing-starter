#!/bin/bash
# install.sh: set up video editing for Claude Code. Safe to run again: it updates what is there.
#
#   ./install.sh               this skill, the 32 ready-made styles, the free sounds and fonts, and the Python parts
#   ./install.sh --basics      the same without the ready-made styles
#   ./install.sh --skill-only  only copy this skill
#
#   CLAUDE_SKILLS_DIR   where skills go   (default ~/.claude/skills)
#   REELS_HOME          where projects go (default ~/reels)
#   REELS_EDIT          a copy of the reels-edit repo you already have (default: it is fetched from GitHub)
set -euo pipefail
cd "$(dirname "$0")"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"; CACHE="$HOME/.cache/reels-edit"; VENV="$CACHE/venv"; NAME=video-editing-starter; STAMP=.installed-by-video-editing-starter
STYLES=(); ONLY=0
for a in "$@"; do case "$a" in
  --basics) STYLES=(motion-toolkit);;
  --skill-only) ONLY=1;;
  -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0;;
  *) echo "unknown option $a (try --help)"; exit 1;;
esac; done

if [ "$ONLY" = 0 ]; then
  MISSING=()
  command -v git >/dev/null || MISSING+=(git); command -v ffmpeg >/dev/null || MISSING+=(ffmpeg)
  NODE=$(node -v 2>/dev/null | sed 's/^v\([0-9]*\).*/\1/' || true); [ "${NODE:-0}" -ge 22 ] || MISSING+=(node)
  command -v uv >/dev/null || command -v python3.12 >/dev/null || command -v python3.11 >/dev/null || command -v python3.10 >/dev/null || MISSING+=(uv)
  if [ ${#MISSING[@]} -gt 0 ]; then
    echo "First install these, then run this again:"; echo
    if [ "$(uname)" = Darwin ]; then
      command -v brew >/dev/null || echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
      echo "  brew install ${MISSING[*]}"
    else echo "  ${MISSING[*]}   (node 22 or newer), with your package manager"; fi
    exit 1
  fi
  if [ "$(uname)" = Darwin ] && ! command -v swiftc >/dev/null; then echo "Run this first, then run install.sh again:  xcode-select --install"; exit 1; fi
fi

# 1. this skill
mkdir -p "$DEST"
if [ -e "$DEST/$NAME" ] && [ ! -e "$DEST/$NAME/$STAMP" ]; then echo "$DEST/$NAME is already there and did not come from this repo. Move it away first."; exit 1; fi
rm -rf "$DEST/$NAME.new"; cp -R "skills/$NAME" "$DEST/$NAME.new"; touch "$DEST/$NAME.new/$STAMP"
rm -rf "${DEST:?}/$NAME"; mv "$DEST/$NAME.new" "$DEST/$NAME"; echo "installed $NAME"
[ "$ONLY" = 0 ] || exit 0

# 2. the ready-made styles, sounds, music, burns, cutout and the Python parts, from the public reels-edit repo
SRC="${REELS_EDIT:-$CACHE/reels-edit}"
if [ -z "${REELS_EDIT:-}" ]; then
  mkdir -p "$CACHE"
  if [ -d "$SRC/.git" ]; then echo "updating the styles"; git -C "$SRC" pull -q --ff-only || echo "could not update the styles, using the copy from last time"
  else echo "getting the styles (about 200 MB, once)"; git clone -q --depth 1 https://github.com/ryansimmpson/reels-edit.git "$SRC"; fi
fi
"$SRC/install.sh" ${STYLES[@]+"${STYLES[@]}"} | grep -v '^ *"Edit \|^Ready. Start' || true

# 3. yt-dlp, kept new because sites change often
if [ -x "$VENV/bin/python" ]; then
  echo "getting the newest yt-dlp"
  if command -v uv >/dev/null; then uv pip install -q --python "$VENV/bin/python" -U "yt-dlp[default]"; else "$VENV/bin/python" -m pip install -q -U "yt-dlp[default]"; fi || echo "yt-dlp did not install. Studying a link will not work, studying a file will"
fi

echo; "$DEST/$NAME/tools/edit" doctor || true
echo; echo 'Start Claude Code and say, for example:'
echo '  "Edit ~/Movies/clip.mp4 as a vertical video"'
echo '  "Help me make my own editing style"'
echo '  "Here is a reel I love: LINK. Edit my clip in that style"'
