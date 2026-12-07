"""Answers Wyoming describe and synthesize requests."""

from __future__ import annotations

import io
import logging
import math
import wave

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import Describe, Info
from wyoming.server import AsyncEventHandler
from wyoming.tts import Synthesize

from .espeak import Settings, synthesize

_LOGGER = logging.getLogger(__name__)


class EspeakEventHandler(AsyncEventHandler):
    def __init__(
        self,
        info: Info,
        default_voice: str,
        settings: Settings,
        samples_per_chunk: int,
        *args,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.info = info
        self.default_voice = default_voice
        self.settings = settings
        self.samples_per_chunk = samples_per_chunk

    async def handle_event(self, event: Event) -> bool:
        if Describe.is_type(event.type):
            await self.write_event(self.info.event())
            return True

        if not Synthesize.is_type(event.type):
            return True

        request = Synthesize.from_event(event)
        voice = (request.voice.name if request.voice and request.voice.name else None) or self.default_voice
        text = " ".join(request.text.strip().splitlines())
        _LOGGER.debug("Synthesize voice=%s text=%r", voice, text)

        try:
            wav_bytes = await synthesize(text, voice, self.settings)
        except Exception as err:  # noqa: BLE001 - report any failure to the client
            _LOGGER.exception("Synthesis failed")
            await self.write_event(Error(text=str(err), code=err.__class__.__name__).event())
            return True

        with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
            rate, width, channels = wav.getframerate(), wav.getsampwidth(), wav.getnchannels()
            audio = wav.readframes(wav.getnframes())

        await self.write_event(AudioStart(rate=rate, width=width, channels=channels).event())
        chunk_bytes = width * channels * self.samples_per_chunk
        for i in range(math.ceil(len(audio) / chunk_bytes)):
            chunk = audio[i * chunk_bytes : (i + 1) * chunk_bytes]
            await self.write_event(AudioChunk(audio=chunk, rate=rate, width=width, channels=channels).event())
        await self.write_event(AudioStop().event())
        return True
