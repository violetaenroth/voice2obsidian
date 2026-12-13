"""Phase 2: watch an inbox folder and turn audio files into Obsidian notes.

Drop an audio file into the inbox; it gets transcribed locally and written as a
markdown note into your vault. The original is moved to inbox/processed (or
inbox/failed if transcription fails).

Usage:
    uv run voice2obsidian.py
    uv run voice2obsidian.py --inbox D:/voice-inbox --vault "C:/Users/me/Obsidian/MyVault/Voice Notes"
    uv run voice2obsidian.py --once        # process what's in the inbox, then exit
"""

import argparse
import time
from datetime import datetime
from pathlib import Path

from transcribe import AUDIO_EXT, load_model

# --- Settings (can also be overridden with command-line flags) ---------------
INBOX = Path("~/voice-inbox").expanduser()
VAULT_DIR = Path("~/vaults/Voice Notes").expanduser()
MODEL_SIZE = "small"
LANGUAGE = None   # None = auto-detect; "es" to force Spanish
PROMPT = None     # e.g. "Notas de voz en español con algunas palabras en inglés."
POLL_SECONDS = 5
# -----------------------------------------------------------------------------


def is_stable(path: Path, wait: float = 2) -> bool:
    """True if the file stopped growing (finished copying/syncing)."""
    try:
        size = path.stat().st_size
        time.sleep(wait)
        return size > 0 and size == path.stat().st_size
    except FileNotFoundError:
        return False


def unique_path(path: Path) -> Path:
    """Add ' (2)', ' (3)'... if the file already exists."""
    if not path.exists():
        return path
    n = 2
    while (candidate := path.with_stem(f"{path.stem} ({n})")).exists():
        n += 1
    return candidate


def process(model, path: Path, vault: Path, processed: Path, language, prompt):
    start = time.perf_counter()
    segments, info = model.transcribe(
        str(path), language=language, initial_prompt=prompt, vad_filter=True, beam_size=5
    )
    text = " ".join(s.text.strip() for s in segments).strip()
    elapsed = time.perf_counter() - start

    stamp = datetime.fromtimestamp(path.stat().st_mtime)
    note = unique_path(vault / f"{stamp:%Y-%m-%d %H-%M} voice note.md")
    note.write_text(
        f"---\n"
        f"date: {stamp:%Y-%m-%d %H:%M}\n"
        f"language: {info.language}\n"
        f"duration: {info.duration:.0f}s\n"
        f"source: {path.name}\n"
        f"tags: [voice-note]\n"
        f"---\n\n{text or '_(no speech detected)_'}\n",
        encoding="utf-8",
    )
    path.rename(unique_path(processed / path.name))
    print(f"Done: {note.name}  ({info.duration:.0f}s audio in {elapsed:.0f}s)")


def main():
    parser = argparse.ArgumentParser(description="Audio inbox -> Obsidian notes")
    parser.add_argument("--inbox", type=Path, default=INBOX)
    parser.add_argument("--vault", type=Path, default=VAULT_DIR, help="folder where notes are written")
    parser.add_argument("-m", "--model", default=MODEL_SIZE)
    parser.add_argument("-l", "--language", default=LANGUAGE)
    parser.add_argument("--prompt", default=PROMPT)
    parser.add_argument("--once", action="store_true", help="process the inbox once and exit")
    args = parser.parse_args()

    inbox, vault = args.inbox.expanduser(), args.vault.expanduser()
    processed, failed = inbox / "processed", inbox / "failed"
    for d in (inbox, processed, failed, vault):
        d.mkdir(parents=True, exist_ok=True)

    print(f"Loading model '{args.model}'...")
    model = load_model(args.model)
    print(f"Watching {inbox}\nWriting notes to {vault}\n(Ctrl+C to stop)")

    try:
        while True:
            for f in sorted(inbox.iterdir()):
                if f.is_file() and f.suffix.lower() in AUDIO_EXT and is_stable(f):
                    print(f"Transcribing {f.name}...")
                    try:
                        process(model, f, vault, processed, args.language, args.prompt)
                    except Exception as e:
                        print(f"Failed: {f.name}: {e}")
                        f.rename(unique_path(failed / f.name))
            if args.once:
                break
            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
