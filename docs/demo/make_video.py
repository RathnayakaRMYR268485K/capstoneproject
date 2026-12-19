"""Build the Milestone 3 demonstration video and its written script from scenes.py.

    python docs/demo/capture_dashboard.py   (with the dashboard running)
    python docs/demo/make_video.py           -> docs/demo/Milestone3_Demo.mp4 and docs/demo/demo_script.md

Narration uses the Windows speech synthesiser (System.Speech) as a placeholder voice; to use your own voice,
record one WAV per scene as docs/demo/build/audio/NN.wav and run with --keep-audio.
Your own voice: put one recording per scene in docs/demo/my_voice/ named by scene number (01.m4a, 02.mp3,
09.wav, ...; most audio formats work) and run with --keep-audio; those scenes use your recording.
Video encoding uses the ffmpeg binary bundled with imageio-ffmpeg (pip install imageio-ffmpeg)."""
import subprocess, sys, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

sys.path.insert(0, str(Path(__file__).parent))
from scenes import SCENES, TITLE, REPO, M2_VIDEO, REPORT

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
BUILD = HERE / "build"
AUD, IMG, SEG = BUILD / "audio", BUILD / "slides", BUILD / "segments"
for d in (AUD, IMG, SEG):
    d.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1920, 1080
NAVY, INK, GREY, ACCENT = (31, 58, 95), (30, 30, 30), (110, 110, 110), (42, 120, 214)
FONTS = "C:/Windows/Fonts/"


def font(size, bold=False):
    return ImageFont.truetype(FONTS + ("segoeuib.ttf" if bold else "segoeui.ttf"), size)


def wrap(draw, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + [cur]


def header(draw, heading, rubric):
    draw.rectangle([0, 0, W, 120], fill=NAVY)
    draw.text((70, 28), heading, font=font(48, True), fill="white")
    if rubric:
        f = font(24)
        draw.text((W - 70 - draw.textlength(rubric, font=f), 46), rubric, font=f, fill=(200, 215, 235))


def footer(draw, i, n):
    f = font(22)
    draw.text((70, H - 50), TITLE, font=f, fill=GREY)
    s = f"{i}/{n}"
    draw.text((W - 70 - draw.textlength(s, font=f), H - 50), s, font=f, fill=GREY)


def title_slide(end=False):
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 14], fill=NAVY); d.rectangle([0, H - 14, W, H], fill=NAVY)
    y = 230 if not end else 170
    top = "Thank you" if end else TITLE
    for line in wrap(d, top, font(66, True), 1600):
        d.text(((W - d.textlength(line, font=font(66, True))) / 2, y), line, font=font(66, True), fill=NAVY); y += 88
    y += 20
    sub = ("Milestone 3 - final demonstration" if not end else TITLE)
    d.text(((W - d.textlength(sub, font=font(36))) / 2, y), sub, font=font(36), fill=INK); y += 110
    lines = [("R. M. Y. R. Rathnayaka (268485K)", True), ("CS5998 Capstone Project", False), ("", False),
             ("Code and system:  " + REPO, False), ("Final report:  " + REPORT, False),
             ("Milestone 2 demo video:  " + M2_VIDEO, False)]
    for t, b in lines:
        f = font(32, b)
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=INK if b else (60, 60, 60)); y += 54
    return im


def card_slide(heading, bullets, rubric):
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    header(d, heading, rubric)
    y, f = 200, font(38)
    for b in bullets:
        lines = wrap(d, b, f, W - 260)
        d.ellipse([90, y + 20, 104, y + 34], fill=ACCENT)
        for ln in lines:
            d.text((130, y), ln, font=f, fill=INK); y += 54
        y += 30
    return im


def fig_slide(path, heading, rubric):
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    header(d, heading, rubric)
    fg = Image.open(ROOT / path).convert("RGB")
    box_w, box_h = W - 140, H - 120 - 110
    s = min(box_w / fg.width, box_h / fg.height)
    fg = fg.resize((int(fg.width * s), int(fg.height * s)), Image.LANCZOS)
    im.paste(fg, ((W - fg.width) // 2, 130 + (box_h - fg.height) // 2))
    return im


def dash_slide(path, label):
    im = Image.open(ROOT / path).convert("RGB").resize((W, H), Image.LANCZOS)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    f = font(34, True); tw = d.textlength(label, font=f)
    d.rounded_rectangle([40, 18, tw + 110, 82], radius=14, fill=(31, 58, 95, 235))
    d.text((75, 26), label, font=f, fill="white")
    return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")


def tts(text, out):
    ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          "try { $s.SelectVoice('Microsoft Zira Desktop') } catch {}; $s.Rate = 0; "
          f"$s.SetOutputToWaveFile('{out}'); $s.Speak([IO.File]::ReadAllText('{out}.txt')); $s.Dispose()")
    Path(str(out) + ".txt").write_text(text, encoding="utf-8")
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps], check=True)


MYVOICE = HERE / "my_voice"
AUDIO_EXT = {".wav", ".m4a", ".mp3", ".aac", ".ogg", ".opus", ".flac", ".wma", ".webm", ".mp4", ".amr", ".3gp"}


def import_voice(src, wav):
    """Convert a recording (phone voice memo, WhatsApp note, ...) to 44.1 kHz mono WAV: silence trimmed at both
    ends, loudness evened out between scenes."""
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.2,areverse,"
            "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.3,areverse,"
            "highpass=f=80,loudnorm=I=-18:TP=-1.5:LRA=11")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(src), "-vn", "-af", trim, "-ac", "1", "-ar", "44100",
                    "-c:a", "pcm_s16le", str(wav)], check=True)


def wav_seconds(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def main(keep_audio=False):
    n = len(SCENES)
    segs = []
    for i, sc in enumerate(SCENES, 1):
        wav = AUD / f"{i:02d}.wav"
        mine = sorted(p for p in MYVOICE.glob(f"{i:02d}.*") if p.suffix.lower() in AUDIO_EXT)
        if mine:                                  # your own recording for this scene, any common format
            import_voice(mine[0], wav)
            print(f"scene {i:2d}: using your recording {mine[0].name}", flush=True)
        elif not (keep_audio and wav.exists()):
            tts(sc["say"], wav)
        dur = wav_seconds(wav) + 1.0          # 0.4 s lead-in + 0.6 s tail
        frames = []
        for k, (kind, a, b) in enumerate(sc["frames"]):
            if kind == "title":
                im = title_slide()
            elif kind == "end":
                im = title_slide(end=True)
            elif kind == "card":
                im = card_slide(a, b, sc["rubric"])
            elif kind == "fig":
                im = fig_slide(a, b, sc["rubric"])
            else:
                im = dash_slide(a, b)
            if kind not in ("title", "end", "dash"):
                footer(ImageDraw.Draw(im), i, n)
            p = IMG / f"{i:02d}_{k}.png"; im.save(p); frames.append(p)
        each = dur / len(frames)
        lst = SEG / f"{i:02d}.txt"
        lst.write_text("".join(f"file '{p.as_posix()}'\nduration {each:.3f}\n" for p in frames)
                       + f"file '{frames[-1].as_posix()}'\n", encoding="utf-8")
        seg = SEG / f"{i:02d}.mp4"
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-i", str(wav), "-filter_complex", "[1:a]adelay=400|400,apad[a]", "-map", "0:v", "-map", "[a]",
                        "-t", f"{dur:.3f}", "-r", "30", "-c:v", "libx264", "-preset", "medium", "-tune", "stillimage",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", str(seg)], check=True)
        segs.append(seg)
        print(f"scene {i:2d} {sc['name']:<32} {dur:5.1f} s", flush=True)
    allst = SEG / "all.txt"
    allst.write_text("".join(f"file '{s.as_posix()}'\n" for s in segs), encoding="utf-8")
    out = HERE / "Milestone3_Demo.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(allst), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)
    write_script()
    print("wrote", out)


def write_script():
    t, lines = 0.0, [f"# Demonstration video script - {TITLE}", "",
                     "Milestone 3 final demonstration. The video `Milestone3_Demo.mp4` is generated from "
                     "`scenes.py` by `make_video.py`; the narration below is what is said in each scene. "
                     "To record in your own voice, run `python docs/demo/record_voice.py` (it shows each scene, records it and rebuilds the video), or save each scene as `build/audio/NN.wav` and run "
                     "`python docs/demo/make_video.py --keep-audio`.", "",
                     f"* Code and system: {REPO}", f"* Final report: `{REPORT}`", "* Final demonstration video (YouTube): https://youtu.be/6q6WhrmIYFo", f"* Milestone 2 demo video: {M2_VIDEO}", ""]
    for i, sc in enumerate(SCENES, 1):
        wav = AUD / f"{i:02d}.wav"
        dur = wav_seconds(wav) + 1.0 if wav.exists() else 0
        shown = []
        for kind, a, b in sc["frames"]:
            shown.append({"title": "Title slide with links", "end": "Closing slide with links",
                          "card": f"Slide: {a}", "fig": f"Figure: {b} (`{a}`)",
                          "dash": f"Dashboard: {b}"}[kind])
        lines += [f"## {i}. {sc['name']}  ({int(t // 60)}:{int(t % 60):02d})", "",
                  f"*Rubric criterion:* {sc['rubric']}", "", "*On screen:* " + "; ".join(shown), "",
                  "> " + sc["say"], ""]
        t += dur
    lines.append(f"Total length: about {int(t // 60)} min {int(t % 60)} s.")
    (HERE / "demo_script.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(keep_audio="--keep-audio" in sys.argv)
