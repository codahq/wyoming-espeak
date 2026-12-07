"""Thin wrapper around the espeak-ng command line."""

from __future__ import annotations

import asyncio
import logging
import os
import re
import tempfile
from dataclasses import dataclass

_LOGGER = logging.getLogger(__name__)

ESPEAK = os.environ.get("ESPEAK_NG", "espeak-ng")


@dataclass(frozen=True)
class Settings:
    """Synthesis settings; espeak-ng's own ranges."""

    speed: int = 150  # words per minute, 80-500
    pitch: int = 50  # 0-99
    amplitude: int = 100  # 0-200
    word_gap: int = 0  # extra pause between words, in 10 ms units


async def _run(*args: str) -> str:
    proc = await asyncio.create_subprocess_exec(
        ESPEAK, *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    out, err = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"espeak-ng {' '.join(args)} failed: {err.decode(errors='replace').strip()}")
    return out.decode(errors="replace")


async def list_languages() -> list[tuple[str, str]]:
    """(language code, voice name) for every installed language voice."""
    text = await _run("--voices")
    voices = []
    for line in text.splitlines()[1:]:
        # Pty Language       Age/Gender VoiceName          File                 Other Languages
        parts = line.split()
        if len(parts) >= 4:
            voices.append((parts[1], parts[3]))
    return voices


async def list_variants() -> list[str]:
    """Variant names (klatt3, m1, whisper, ...) usable as `<language>+<variant>`."""
    text = await _run("--voices=variant")
    variants = []
    for line in text.splitlines()[1:]:
        match = re.search(r"!v/(\S+)", line)
        if match:
            variants.append(match.group(1))
    return sorted(set(variants))


async def synthesize(text: str, voice: str, settings: Settings) -> bytes:
    """WAV bytes for `text`, spoken by `voice` (e.g. en-us+klatt3)."""
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        await _run(
            "-v", voice,
            "-s", str(settings.speed),
            "-p", str(settings.pitch),
            "-a", str(settings.amplitude),
            "-g", str(settings.word_gap),
            "-w", path,
            "--", text,
        )
        with open(path, "rb") as wav:
            return wav.read()
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
