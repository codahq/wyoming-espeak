# eSpeak

Text-to-speech with [eSpeak NG](https://github.com/espeak-ng/espeak-ng), the classic 80s/90s computer voice. Its **Klatt** voices use the same kind of formant synthesis as DECtalk.

## Setup

1. Start the app.
2. Home Assistant discovers it. Under **Settings → Devices & services**, accept the **Wyoming Protocol** discovery for **eSpeak**.
3. `tts.espeak` is now available to automations, scripts and voice assistants.

## Voices

Voices are `<language>[+<variant>]`:

| Voice | Sound |
|---|---|
| `en-us+klatt5` | Default; the classic synthesized computer voice |
| `en-us+klatt` … `+klatt4` | Other Klatt (DECtalk-style) voices |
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

- **Default voice**: used when a request doesn't name one, or names one the app doesn't offer.
- **Languages**: which languages to offer, each with all its variants. Empty means every language (thousands of voices).
- **Speed** (80–500 words per minute), **Pitch** (0–99), **Amplitude** (0–200), **Word gap** (10 ms steps).
- **Debug logging**: logs each request, including the text spoken.

## Limits

Text is capped at 2,000 characters per request, at most two phrases are synthesized at once, and a phrase that takes longer than 30 seconds is stopped. The server's port (10205) isn't published on the host unless you set one in the app's network settings.
