"""Phase 1: transcribe audio files locally with faster-whisper.

Examples:
    uv run transcribe.py sample_audios/note1.m4a
    uv run transcribe.py sample_audios                      # every audio file in the folder
    uv run transcribe.py sample_audios -m base small medium # compare model sizes
    uv run transcribe.py sample_audios -l es --prompt "Notas de voz en español con algunas palabras en inglés."
    uv run transcribe.py --download small medium            # only download models

Transcripts are saved to transcripts/<model>/<audio name>.txt, and a summary
(language, audio length, transcription time, speed) is printed at the end.
"""

import argparse
import time
from pathlib import Path

from faster_whisper import WhisperModel

AUDIO_EXT = {".m4a", ".mp3", ".wav", ".ogg", ".opus", ".flac", ".aac", ".webm", ".mp4"}
DEFAULT_MODEL = "small"
OUT_DIR = Path(__file__).parent / "transcripts"


def load_model(size: str) -> WhisperModel:
    # First call downloads the model to the Hugging Face cache; afterwards it runs offline.
    # Note: never use the ".en" models, they are English-only.
    return WhisperModel(size, device="cpu", compute_type="int8")


def collect_files(inputs: list[Path]) -> list[Path]:
    files = []
    for p in inputs:
        if p.is_dir():
            files += sorted(f for f in p.iterdir() if f.suffix.lower() in AUDIO_EXT)
        elif p.is_file():
            files.append(p)
        else:
            print(f"Skipping, not found: {p}")
    return files


def transcribe(model: WhisperModel, path: Path, language: str | None, prompt: str | None):
    start = time.perf_counter()
    segments, info = model.transcribe(
        str(path),
        language=language,  # None = automatic detection
        initial_prompt=prompt,
        vad_filter=True,
        beam_size=5,
    )
    # segments is a generator: transcription actually happens while iterating.
    text = " ".join(s.text.strip() for s in segments).strip()
    elapsed = time.perf_counter() - start
    return text, info, elapsed


def main():
    parser = argparse.ArgumentParser(description="Local speech-to-text with faster-whisper")
    parser.add_argument("inputs", nargs="*", type=Path, help="audio files or folders")
    parser.add_argument("-m", "--models", nargs="+", default=[DEFAULT_MODEL],
                        help="model sizes: tiny, base, small, medium, large-v3-turbo, large-v3")
    parser.add_argument("-l", "--language", default=None, help="force a language, e.g. es or en")
    parser.add_argument("--prompt", default=None, help="initial prompt / hint for the model")
    parser.add_argument("--download", nargs="+", metavar="MODEL", help="only download these models")
    args = parser.parse_args()

    if args.download:
        for size in args.download:
            print(f"Downloading {size}...")
            load_model(size)
        print("Done.")
        return

    files = collect_files(args.inputs or [Path(__file__).parent / "sample_audios"])
    if not files:
        print("No audio files found.")
        return

    results = []
    for size in args.models:
        print(f"\n=== Model: {size} ===")
        model = load_model(size)
        out_dir = OUT_DIR / size
        out_dir.mkdir(parents=True, exist_ok=True)

        for f in files:
            print(f"\n--- {f.name}")
            try:
                text, info, elapsed = transcribe(model, f, args.language, args.prompt)
            except Exception as e:
                print(f"Failed: {e}")
                continue
            print(f"Language: {info.language} ({info.language_probability:.0%})")
            print(text)
            (out_dir / f"{f.stem}.txt").write_text(text + "\n", encoding="utf-8")
            results.append((size, f.name, info.language, info.duration, elapsed))

    print("\n=== Summary ===")
    print(f"{'model':<16}{'file':<32}{'lang':<6}{'audio s':>9}{'time s':>9}{'speed':>8}")
    for size, name, lang, dur, elapsed in results:
        speed = dur / elapsed if elapsed else 0
        print(f"{size:<16}{name[:31]:<32}{lang:<6}{dur:>9.1f}{elapsed:>9.1f}{speed:>7.1f}x")
    print(f"\nTranscripts saved in {OUT_DIR}")


if __name__ == "__main__":
    main()
