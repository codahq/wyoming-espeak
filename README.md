# Wyoming eSpeak

A [Wyoming](https://github.com/rhasspy/wyoming) text-to-speech server for [eSpeak NG](https://github.com/espeak-ng/espeak-ng), packaged as a Home Assistant app.

Modern TTS voices sound human. Sometimes you want the house to sound like a computer instead: the flat, slightly odd 80s/90s synthesizer voice of sci-fi movie houses and the DECtalk era. eSpeak NG is a formant synthesizer, and its **Klatt** variants use the same kind of synthesis DECtalk was built on.

## Install (Home Assistant)

1. **Settings → Apps → App store → ⋮ → Repositories**, add `https://github.com/codahq/wyoming-espeak`.
2. Install **eSpeak** and start it.
3. Home Assistant discovers it automatically. Accept the **Wyoming Protocol** discovery, and `tts.espeak` appears.

## Voices

Voices are `<language>[+<variant>]`, for example:

| Voice | Sound |
|---|---|
| `en-us+klatt5` | The default; the classic synthesized computer voice |
| `en-us+klatt`, `+klatt2` … `+klatt4` | Other Klatt (DECtalk-style) voices |
| `en-us+klatt6` | Soft and breathy; good for quiet hours |
| `en-us+m1` … `+m7`, `+f1` … `+f5` | Male and female variants |
| `en-us+whisper` | Whispered |

Pick a voice per call:

```yaml
action: tts.speak
target:
  entity_id: tts.espeak
data:
  media_player_entity_id: media_player.kitchen_speaker
  message: Welcome home.
  options:
    voice: en-us+klatt5
```

## Options

| Option | Default | |
|---|---|---|
| `voice` | `en-us+klatt5` | Default voice |
| `languages` | `en-us` | Which languages (and their variants) to offer, e.g. add `en-gb`. Empty = every language, which is thousands of voices. |
| `speed` | 150 | Words per minute, 80–500 |
| `pitch` | 50 | 0–99 |
| `amplitude` | 100 | 0–200 |
| `word_gap` | 0 | Extra pause between words, in 10 ms units |

## Without Home Assistant

```
pip install wyoming                 # add [zeroconf] to use --zeroconf
apt install espeak-ng
python -m wyoming_espeak --uri tcp://0.0.0.0:10205   # run from espeak/
```

Port 10205 avoids Piper's 10200.

## License

MIT for this server. eSpeak NG is GPL-3.0 and runs as a separate program.
