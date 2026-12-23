"""Turn a story file into a short video. Everything runs on this computer.

    python make_short.py check  story.json
    python make_short.py stills story.json                      one picture per beat, in one sheet
    python make_short.py film   story.json --draft -o draft.mp4     half size, quick look
    python make_short.py film   story.json -o short.mp4
    python make_short.py film   story.json --voice voice.wav --music bed.mp3 -o short.mp4

Needs: pip install playwright, playwright install chromium, and ffmpeg on the PATH.
With a voice, beat lengths follow the recording: words set the share, pauses set the exact cut.
"""
import argparse
import base64
import json
import math
import mimetypes
import pathlib
import re
import shutil
import subprocess
import sys

ENGINE = pathlib.Path(__file__).resolve().parent.parent / "engine"
SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}
FPS = 30
DRAFT = GPU = False


def run(command):
    done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        sys.exit(f"{command[0]} failed:\n" + "\n".join(done.stderr.strip().splitlines()[-8:]))
    return done


def words(text):
    return len(re.findall(r"[^\W_][\w'-]*", text or ""))


def load(path):
    try:
        story = json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))
    except OSError as problem:
        sys.exit(f"cannot read the story: {problem}")
    except json.JSONDecodeError as problem:
        sys.exit(f"{path} is not valid JSON, line {problem.lineno}: {problem.msg}")
    if not isinstance(story, dict) or not isinstance(story.get("beats"), list) or not story["beats"]:
        sys.exit('the story needs a "beats" list')
    if story.get("format", "9:16") not in SIZES:
        sys.exit('"format" is one of ' + ", ".join(SIZES))
    for i, beat in enumerate(story["beats"], 1):
        if not isinstance(beat, dict):
            sys.exit(f"beat {i} is not an object")
        if not beat.get("say") and not beat.get("sec"):
            sys.exit(f'beat {i} needs "say" (the spoken line) or "sec" (its length)')
    return story


def warn(story):
    beats, notes = story["beats"], []
    for i, beat in enumerate(beats, 1):
        count = words(beat.get("say"))
        if count > 26:
            notes.append(f"beat {i} says {count} words, split it so the picture keeps moving")
        if re.search(r"\b[A-Z]{4,}\b", beat.get("say", "")):
            notes.append(f"beat {i} has a word in capitals, a voice may spell it out")
    if words(beats[0].get("say")) > 16:
        notes.append("the first line is long, open with 16 words or fewer")
    return notes


def lengths(story, voice):
    beats = story["beats"]
    plain = [float(b.get("sec") or max(2.2, words(b.get("say")) / 2.5 + 0.4)) for b in beats]
    if not voice:
        return plain
    if not pathlib.Path(voice).is_file():
        sys.exit(f"file not found: {voice}")
    probe = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voice])
    whole = float(probe.stdout.strip())
    log = run(["ffmpeg", "-hide_banner", "-i", voice, "-af", "silencedetect=n=-35dB:d=0.18", "-f", "null", "-"]).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    pauses = [(a + 2 * b) / 3 for a, b in zip(starts, ends)]
    share = [max(words(b.get("say")), 1) for b in beats]
    cuts, spoken = [0.0], 0
    for count in share[:-1]:
        spoken += count
        guess = whole * spoken / sum(share)
        near = [p for p in pauses if abs(p - guess) < 1.6 and p > cuts[-1] + 0.8]
        cuts.append(min(near, key=lambda p: abs(p - guess)) if near else max(guess, cuts[-1] + 0.8))
    cuts.append(max(whole + 0.7, cuts[-1] + 1))
    return [b - a for a, b in zip(cuts, cuts[1:])]


class Stage:
    def __init__(self, story, secs):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            sys.exit("playwright is missing: pip install playwright, then: playwright install chromium")
        self.play = sync_playwright().start()
        try:
            self.browser = self.play.chromium.launch(
                **({"channel": "chromium"} if GPU else {}),
                args=["--ignore-gpu-blocklist"] + ([] if GPU else ["--use-gl=angle", "--use-angle=swiftshader",
                                                                   "--enable-unsafe-swiftshader"]))
        except Exception as problem:
            self.play.stop()
            sys.exit("Chromium did not start, run: playwright install chromium\n" + str(problem).splitlines()[0])
        self.page = self.browser.new_page(viewport={"width": 800, "height": 600})
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.route("**/*", self.serve)
        self.page.goto("http://stage.test/stage.html")
        w, h = (n // 2 if DRAFT else n for n in SIZES[story.get("format", "9:16")])
        try:
            self.page.wait_for_function("() => !!window.setup", timeout=20000)
            self.page.evaluate("([s,d,w,h]) => window.setup(s,d,w,h)", [story, secs, w, h])
        except Exception as problem:
            self.stop("the engine stopped: " + (self.errors[0] if self.errors else str(problem).splitlines()[0]))

    @staticmethod
    def serve(route):
        name = route.request.url.split("stage.test/", 1)[-1].split("?")[0]
        file = (ENGINE / name).resolve()
        if "stage.test/" in route.request.url and file.is_file() and ENGINE in file.parents:
            kind = {".js": "text/javascript", ".json": "application/json", ".woff2": "font/woff2"}.get(file.suffix)
            route.fulfill(body=file.read_bytes(), content_type=kind or mimetypes.guess_type(name)[0] or "text/plain")
        else:
            route.abort()

    def shot(self, t):
        try:
            data = self.page.evaluate("t => window.shot(t)", t)
        except Exception as problem:
            self.stop(f"the engine stopped at {t:.1f}s: " + str(problem).splitlines()[0])
        return base64.b64decode(data.split(",", 1)[1])

    def close(self):
        self.browser.close()
        self.play.stop()

    def stop(self, message):
        self.close()
        sys.exit(message)


def sheet(pictures, out, across=4):
    rows = math.ceil(len(pictures) / across)
    across = min(across, len(pictures))
    pipe = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", "1", "-i", "-",
                             "-vf", f"scale=400:-2,tile={across}x{rows}:padding=8", "-frames:v", "1", "-q:v", "3",
                             str(out)], stdin=subprocess.PIPE)
    pipe.communicate(b"".join(pictures))
    if pipe.returncode:
        sys.exit("ffmpeg could not make the sheet")
    print(f"{out}  look at it before you go on")


def main():
    ask = argparse.ArgumentParser(description="Story file to short video.")
    ask.add_argument("job", choices=["check", "stills", "film"])
    ask.add_argument("story")
    ask.add_argument("--voice")
    ask.add_argument("--music")
    ask.add_argument("-o", "--out")
    ask.add_argument("--draft", action="store_true", help="half size, 15 frames a second, for a quick look")
    ask.add_argument("--gpu", action="store_true", help="draw on the graphics card, leave it off if it fails")
    got = ask.parse_args()
    global FPS, DRAFT, GPU
    GPU = got.gpu
    if got.draft:
        FPS, DRAFT = 15, True
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is not installed or not on the PATH")
    story = load(got.story)
    for note in warn(story):
        print("NOTE", note)
    secs = lengths(story, got.voice)
    total = sum(secs)
    stage = Stage(story, secs)
    base = pathlib.Path(got.out) if got.out else pathlib.Path(got.story).with_suffix(".mp4")

    marks, at = [], 0.0
    for sec in secs:
        marks.append(at + sec * 0.8)
        at += sec
    if got.job == "check":
        for mark in marks:
            stage.shot(mark)
        stage.close()
        print(f"OK  {len(secs)} beats, {total:.1f} seconds")
        return
    if got.job == "stills":
        pictures = [stage.shot(m) for m in marks]
        stage.close()
        sheet(pictures, base.with_name(base.stem + "_stills.jpg"))
        return

    command = ["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-"]
    mix, inputs = [], 1
    for path, level in ((got.voice, 1), (got.music, 0.12)):
        if path:
            if not pathlib.Path(path).is_file():
                stage.stop(f"file not found: {path}")
            if pathlib.Path(path).resolve() == base.resolve():
                stage.stop("the output would overwrite the sound, pick another name with -o")
            command += (["-stream_loop", "-1"] if path is got.music else []) + ["-i", path]
            mix.append(f"[{inputs}:a]aresample=48000,aformat=channel_layouts=stereo,volume={level}[s{inputs}]")
            inputs += 1
    if mix:
        names = "".join(f"[s{i}]" for i in range(1, inputs))
        mix.append(f"{names}amix=inputs={inputs - 1}:duration=longest:normalize=0,apad,alimiter=limit=0.95[a]")
        command += ["-filter_complex", ";".join(mix), "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    command += ["-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(base)]
    pipe = subprocess.Popen(command, stdin=subprocess.PIPE)
    frames, keep, look = math.ceil(total * FPS), [], max(FPS * 2, math.ceil(total * FPS / 24))
    try:
        for n in range(frames):
            data = stage.shot(n / FPS)
            pipe.stdin.write(data)
            if n % look == look // 2:
                keep.append(data)
            if n % (FPS * 5) == 0:
                print(f"{n / FPS:.0f} of {total:.0f} seconds drawn", flush=True)
        pipe.stdin.close()
    except (BrokenPipeError, OSError):
        stage.stop("ffmpeg stopped while the film was being drawn")
    stage.close()
    if pipe.wait():
        sys.exit("ffmpeg could not write the film")
    print(f"{base}  {total:.1f} seconds")
    sheet(keep, base.with_name(base.stem + "_sheet.jpg"))


if __name__ == "__main__":
    main()
