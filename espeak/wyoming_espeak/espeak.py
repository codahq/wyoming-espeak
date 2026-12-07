"""Thin wrapper around the espeak-ng command line."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

_LOGGER = logging.getLogger(__name__)

ESPEAK = os.environ.get("ESPEAK_NG", "espeak-ng")

# Longest synthesis allowed before espeak-ng is killed.
TIMEOUT = 30.0


@dataclass(frozen=True)
class Settings:
    """Synthesis settings; espeak-ng's own ranges."""

    speed: int = 150  # words per minute, 80-500
    pitch: int = 50  # 0-99
    amplitude: int = 100  # 0-200
    word_gap: int = 0  # extra pause between words, in 10 ms units


async def _run(*args: str) -> str:
    """Run espeak-ng (no shell) and return its stdout; killed after TIMEOUT seconds."""
    proc = await asyncio.create_subprocess_exec(
        ESPEAK, *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    try:
        out, err = await asyncio.wait_for(proc.communicate(), TIMEOUT)
    except TimeoutError:
        proc.kill()
        await proc.wait()
        raise RuntimeError(f"espeak-ng took longer than {TIMEOUT:.0f} s") from None
    if proc.returncode != 0:
        raise RuntimeError(f"espeak-ng failed: {err.decode(errors='replace').strip()}")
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
    """Variant names (klatt5, m1, whisper, ...) usable as `<language>+<variant>`."""
    text = await _run("--voices=variant")
    variants = set()
    for line in text.splitlines()[1:]:
        match = re.search(r"!v/(\S+)", line)
        if match:
            variants.add(match.group(1))
    return sorted(variants)


async def synthesize(text: str, voice: str, settings: Settings) -> bytes:
    """WAV bytes for `text`, spoken by `voice` (e.g. en-us+klatt5).

    `voice` must come from the advertised voice list (the caller checks), and the text is
    passed after `--`, so neither can be read as an espeak-ng option.
    """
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
        # Read off the event loop so a slow disk can't stall other requests.
        return await asyncio.to_thread(Path(path).read_bytes)
    finally:
        with contextlib.suppress(OSError):
            os.unlink(path)
