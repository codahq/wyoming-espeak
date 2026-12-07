"""Answers Wyoming describe and synthesize requests."""

from __future__ import annotations

import asyncio
import io
import logging
import wave
from dataclasses import dataclass, replace

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import Describe, Info
from wyoming.server import AsyncEventHandler
from wyoming.tts import Synthesize

from .espeak import Settings, synthesize

_LOGGER = logging.getLogger(__name__)

# espeak-ng writes 22.05 kHz, 16-bit mono.
SILENCE_RATE, SILENCE_WIDTH, SILENCE_CHANNELS = 22050, 2, 1


@dataclass
class ServerState:
    """Shared by every connection."""

    info: Info
    voices: frozenset[str]
    default_voice: str
    settings: Settings
    samples_per_chunk: int
    max_text: int
    # Caps how many espeak-ng processes run at once, whatever the number of clients.
    limit: asyncio.Semaphore


class EspeakEventHandler(AsyncEventHandler):
    def __init__(self, state: ServerState, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.state = state

    async def handle_event(self, event: Event) -> bool:
        if Describe.is_type(event.type):
            await self.write_event(self.state.info.event())
            return True

        if not Synthesize.is_type(event.type):
            return True

        request = Synthesize.from_event(event)
        voice = self._voice(request)
        text = " ".join((request.text or "").split())
        if len(text) > self.state.max_text:
            _LOGGER.warning("Text is %d characters; speaking the first %d", len(text), self.state.max_text)
            text = text[: self.state.max_text]
        settings = self._settings(request)
        _LOGGER.debug("Synthesize voice=%s amplitude=%d text=%r", voice, settings.amplitude, text)

        if not text:
            # Nothing to say: a valid, empty stream.
            await self.write_event(
                AudioStart(rate=SILENCE_RATE, width=SILENCE_WIDTH, channels=SILENCE_CHANNELS).event()
            )
            await self.write_event(AudioStop().event())
            return True

        try:
            async with self.state.limit:
                wav_bytes = await synthesize(text, voice, settings)
            with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
                rate, width, channels = wav.getframerate(), wav.getsampwidth(), wav.getnchannels()
                audio = wav.readframes(wav.getnframes())
        except Exception as err:  # noqa: BLE001 - report any failure to the client
            _LOGGER.error("Synthesis failed: %s", err)
            await self.write_event(Error(text=str(err), code=err.__class__.__name__).event())
            return True

        await self.write_event(AudioStart(rate=rate, width=width, channels=channels).event())
        step = width * channels * self.state.samples_per_chunk
        for offset in range(0, len(audio), step):
            chunk = audio[offset : offset + step]
            await self.write_event(AudioChunk(audio=chunk, rate=rate, width=width, channels=channels).event())
        await self.write_event(AudioStop().event())
        return True

    def _voice(self, request: Synthesize) -> str:
        """The requested voice if it's one we advertise, else the default."""
        name = request.voice.name if request.voice and request.voice.name else None
        if name is None:
            return self.state.default_voice
        if name not in self.state.voices:
            _LOGGER.warning("Unknown voice %r; using %s", name, self.state.default_voice)
            return self.state.default_voice
        return name

    def _settings(self, request: Synthesize) -> Settings:
        """The app's settings, with the amplitude overridden by a `speaker` of `amplitude=N`.

        Home Assistant passes only `voice` and `speaker` through to Wyoming, so per-request
        settings ride in `speaker`.
        """
        speaker = request.voice.speaker if request.voice and request.voice.speaker else None
        if speaker is None:
            return self.state.settings
        key, _, value = speaker.partition("=")
        if key.strip().lower() != "amplitude" or not value.strip().isdigit():
            _LOGGER.warning("Unknown speaker %r; expected amplitude=0-200", speaker)
            return self.state.settings
        return replace(self.state.settings, amplitude=min(int(value), 200))
