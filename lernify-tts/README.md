# Lernify: missing word and example recordings

Uses the model Lernify already records with (Supertonic 3, run by `scripts/audio_voices.py`). CPU only, no API key.
Writes only `public/audio/de/v3/words/`; existing files are never overwritten.

Needs Node 20+, Python 3, ffmpeg (ffmpeg and ffprobe on the PATH).

    pip install sherpa-onnx numpy
    # model: sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2, "tts-models" release of github.com/k2-fsa/sherpa-onnx

    node vocab-audio.mjs --lernify ../lernify-web                                   # dry run
    node vocab-audio.mjs --lernify ../lernify-web --level A1 --limit 20 --run --model <folder>
    node vocab-audio.mjs --lernify ../lernify-web --run --model <folder> --parts 4 --manifest

Listen to a sample before `--manifest` (which makes the app play the files), keep a copy of the model (its maker has
stopped), and show the "voices are machine-made" line wherever the files are played (licence requirement).
`namuna-A1.mp3` holds the six test recordings.
