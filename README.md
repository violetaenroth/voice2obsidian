# voice-recorder

Little project to turn my voice notes into Obsidian notes. I record mostly in Spanish (sometimes with some English mixed), and everything is transcribed locally with [faster-whisper](https://github.com/SYSTRAN/faster-whisper). No cloud and no API keys, so my audios never leave my devices and they don't end up as training data for someone.

## Heads up: still in development 🚧

This is in the middle of development, so expect things to change. Right now it only works if you have `voice2obsidian.py` running somewhere, because that is the part who does all the work. For me "somewhere" is my laptop. If it is not running, your audios just wait in the folder.

## How it works

1. You put an audio file in the inbox folder (`~/voice-inbox` by default)
2. The script sees it and transcribes it
3. A markdown note appears in your vault (`~/vaults/Voice Notes` by default)
4. The original audio is moved to `processed/`, or to `failed/` if something went wrong

## How to run it

You need [uv](https://docs.astral.sh/uv/). Then:

```bash
uv run voice2obsidian.py
```

The first time it downloads the model, so you need internet for that. After it works offline.

If your folders are in other place:

```bash
uv run voice2obsidian.py --inbox path/to/inbox --vault "path/to/vault/Voice Notes"
```

Other useful options:

- `--once` process what is in the inbox and exit
- `-l es` force Spanish instead of auto detect
- `-m medium` use other model size (default is `small`)

## Syncing from your phone

To not copy the audios by hand, you can use [Syncthing](https://syncthing.net). It sends the files directly between your devices, without a cloud in the middle. On Android you can use the Syncthing-Fork app.

**First, check where your recordings are saved.** On certain Android phones you can't access the folder where the "native" recorder app saves them. In that case you maybe need to download a third party recorder app, one that lets you choose or at least see the folder.

Then:

1. Install Syncthing on your phone and on your computer, and pair them
2. On the phone, share the folder with the recordings and set it as **Send Only**
3. On the computer, accept it, choose your inbox folder (`~/voice-inbox`) as the destination and set it as **Receive Only**

Like this the phone only sends, and what the script does on the computer doesn't touch the recordings on your phone.

⚠️ Because the script moves the audios to `processed/`, Syncthing will say there are local changes in the folder. That is normal, but **don't press "Revert Local Changes"**: it can delete what is in `processed/` and download the audios again, so you get repeated notes.

Also check the format of your recorder. The script reads `.m4a`, `.mp3`, `.wav`, `.ogg`, `.opus`, `.flac`, `.aac`, `.webm` and `.mp4`, other formats are ignored.

## Testing the models

`transcribe.py` is for trying different model sizes and see which one is good enough for you:

```bash
uv run transcribe.py sample_audios -m base small medium
```

My sample audios are not in the repo (they are my voice, sorry).

## What's next

The idea is to use it for a while, and maybe later build a small gadget with a Raspberry Pi so I don't depend on my laptop.
