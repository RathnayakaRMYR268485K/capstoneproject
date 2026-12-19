"""Record your own narration for the demonstration video, scene by scene, then rebuild the video.

    python docs/demo/record_voice.py              # record every scene, in order
    python docs/demo/record_voice.py --scene 9    # (re)record only scene 9
    python docs/demo/record_voice.py --from 5     # record scene 5 to the end
    python docs/demo/record_voice.py --build      # only rebuild the video from the recordings you have

For each scene the narration is shown; press Enter to start, read it, press Enter to stop. Then:
Enter = keep, p = play back, r = record again, s = skip (keep the previous take or the computer voice).
Takes are saved as docs/demo/build/audio/NN.wav (16-bit mono, 44.1 kHz, silence trimmed at both ends).
Scenes without a recording keep the computer voice. Needs: pip install sounddevice soundfile
"""
import argparse
import subprocess
import sys
import textwrap
import threading
from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from scenes import SCENES  # noqa: E402

AUD = HERE / "build" / "audio"
AUD.mkdir(parents=True, exist_ok=True)
SR = 44100


def record():
    chunks, stop = [], threading.Event()

    def cb(indata, frames, t, status):
        chunks.append(indata[:, 0].copy())

    with sd.InputStream(samplerate=SR, channels=1, dtype="float32", callback=cb):
        print("  ** recording ** - press Enter to stop", flush=True)
        input()
    return np.concatenate(chunks) if chunks else np.zeros(0, "float32")


def trim(x, thr=0.02, keep=0.25):
    loud = np.where(np.abs(x) > thr * max(np.abs(x).max(), 1e-6))[0]
    if loud.size == 0:
        return x
    a, b = max(0, loud[0] - int(keep * SR)), min(len(x), loud[-1] + int(keep * SR))
    return x[a:b]


def take(i, sc):
    print("\n" + "=" * 78)
    print(f"Scene {i}/{len(SCENES)}: {sc['name']}")
    print("=" * 78)
    print(textwrap.fill(sc["say"], 78))
    out = AUD / f"{i:02d}.wav"
    while True:
        cmd = input("\nEnter = start recording, s = skip this scene: ").strip().lower()
        if cmd == "s":
            return False
        x = trim(record())
        peak = float(np.abs(x).max()) if x.size else 0.0
        print(f"  {len(x) / SR:.1f} s recorded, peak level {peak:.2f}"
              + ("  - very quiet, move closer to the microphone" if peak < 0.1 else "")
              + ("  - clipping, speak a little softer" if peak > 0.99 else ""))
        while True:
            c = input("  Enter = keep, p = play back, r = record again: ").strip().lower()
            if c == "p":
                sd.play(x, SR); sd.wait()
            elif c == "r":
                break
            else:
                if peak > 0:
                    x = x / peak * 0.9              # normalise to a consistent level
                sf.write(out, x, SR, subtype="PCM_16")
                print(f"  saved {out.relative_to(HERE.parents[1])}")
                return True


def build():
    print("\nRebuilding the video with your recordings (scenes you did not record keep the computer voice)...")
    subprocess.run([sys.executable, str(HERE / "make_video.py"), "--keep-audio"], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", type=int, help="record only this scene (1-based)")
    ap.add_argument("--from", dest="start", type=int, default=1, help="start at this scene")
    ap.add_argument("--build", action="store_true", help="only rebuild the video")
    a = ap.parse_args()
    if not a.build:
        dev = sd.query_devices(kind="input")
        print(f"Microphone: {dev['name']}  (change the Windows default input device to use another one)")
        print("Tip: quiet room, microphone about a hand's width from your mouth, read at a calm pace.")
        idx = [a.scene] if a.scene else range(a.start, len(SCENES) + 1)
        for i in idx:
            take(i, SCENES[i - 1])
        if input("\nBuild the video now? [Y/n]: ").strip().lower() == "n":
            print("Later:  python docs/demo/record_voice.py --build")
            return
    build()


if __name__ == "__main__":
    main()
