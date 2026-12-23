# Setup, one time

1. Unzip the folder into the `skills` folder inside your `.claude` folder. Make `skills` if it is not there. It should
   end up at `.claude/skills/fireplaceugc-strange-history-short/SKILL.md`.
2. Install Python 3.9 or newer (python.org) and FFmpeg (ffmpeg.org). `ffmpeg -version` should print a version.
3. In a terminal, one at a time:

```
pip install playwright
playwright install chromium
```

4. Restart Claude Code and ask: "Check that the strange history short skill is ready to use".

Everything is drawn on your computer. No account, no key, no credits. The film maker reads your story file, your sound
and this folder, writes the video and a sheet of frames, and never goes online. Only the install steps download things.

Films are drawn frame by frame, so a 30 second short takes a minute or more. Use `--draft` while you work. `--gpu` draws on the
graphics card and may be faster. It is not tested on every computer, so leave it off if it fails.

Read `SKILL.md` before you install any skill, this one too. Licenses for the font and code libraries are in
`LICENSES.txt`.
