# Your narration files

Put one recording per scene here, named by its number, for example `01.m4a`, `02.mp3`, `09.wav`.
Phone voice memos, WhatsApp voice notes, MP3, M4A, WAV, OGG and most other audio formats work.
The text to read for each scene is in `../demo_script.md`. Then run:

    python docs/demo/make_video.py --keep-audio

Scenes with a file here use your voice; the others keep the computer voice. Silence at the start and end
is trimmed and the volume is evened out automatically. Audio files in this folder are not uploaded to GitHub.

| File | Scene |
|---|---|
| 01 | Introduction |
| 02 | Problem and what changed |
| 03 | End-to-end pipeline |
| 04 | Data preparation |
| 05 | Dashboard: risk map |
| 06 | Dashboard: trends and clusters |
| 07 | Dashboard: forecasts |
| 08 | Dashboard: model evaluation |
| 09 | Dashboard: 2026 predictions |
| 10 | Evaluation protocol |
| 11 | Main results |
| 12 | Error analysis |
| 13 | Limitations and trade-offs |
| 14 | Reproducibility |
| 15 | Future work |
| 16 | Conclusion |
