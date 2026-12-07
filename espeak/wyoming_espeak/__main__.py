"""Run the Wyoming eSpeak NG server."""

from __future__ import annotations

import argparse
import asyncio
import logging
import signal
from functools import partial

from wyoming.info import Attribution, Info, TtsProgram, TtsVoice
from wyoming.server import AsyncServer, AsyncTcpServer

from . import __version__
from .espeak import Settings, list_languages, list_variants
from .handler import EspeakEventHandler, ServerState

_LOGGER = logging.getLogger(__name__)

ESPEAK_ATTRIBUTION = Attribution(name="eSpeak NG", url="https://github.com/espeak-ng/espeak-ng")


async def build_info(languages: list[str]) -> Info:
    """Every language voice, plus every <language>+<variant> combination for the chosen languages.

    Voices are tagged with the configured language they matched, so regional voices such as
    en-us-nyc are listed under en-us instead of as a language of their own.
    """
    installed = await list_languages()
    variants = await list_variants()
    voices = []
    for code, name in installed:
        if languages:
            matched = next((lang for lang in languages if code == lang or code.startswith(f"{lang}-")), None)
            if matched is None:
                continue
        else:
            matched = code
        voices.append(
            TtsVoice(
                name=code,
                description=f"{name} (eSpeak NG)",
                attribution=ESPEAK_ATTRIBUTION,
                installed=True,
                version=None,
                languages=[matched],
            )
        )
        for variant in variants:
            voices.append(
                TtsVoice(
                    name=f"{code}+{variant}",
                    description=f"{name}, {variant} (eSpeak NG)",
                    attribution=ESPEAK_ATTRIBUTION,
                    installed=True,
                    version=None,
                    languages=[matched],
                )
            )
    _LOGGER.info("Advertising %d voices (%d variants)", len(voices), len(variants))
    return Info(
        tts=[
            TtsProgram(
                name="espeak",
                description="eSpeak NG formant speech synthesizer: the classic 80s/90s computer voice",
                attribution=ESPEAK_ATTRIBUTION,
                installed=True,
                version=__version__,
                voices=voices,
            )
        ]
    )


async def main() -> None:
    parser = argparse.ArgumentParser(prog="wyoming_espeak")
    parser.add_argument("--uri", default="tcp://0.0.0.0:10205", help="unix:// or tcp://")
    parser.add_argument("--voice", default="en-us+klatt5", help="Default voice, <language>[+<variant>]")
    parser.add_argument(
        "--language",
        action="append",
        default=[],
        help="Only advertise these languages and their variants (repeatable, e.g. en). Default: all.",
    )
    parser.add_argument("--speed", type=int, default=150, help="Words per minute (80-500)")
    parser.add_argument("--pitch", type=int, default=50, help="Pitch (0-99)")
    parser.add_argument("--amplitude", type=int, default=100, help="Volume (0-200)")
    parser.add_argument("--word-gap", type=int, default=0, help="Extra pause between words, 10 ms units")
    parser.add_argument("--samples-per-chunk", type=int, default=1024)
    parser.add_argument("--max-concurrent", type=int, default=2, help="espeak-ng processes allowed at once")
    parser.add_argument("--max-text", type=int, default=2000, help="Longest text spoken, in characters")
    parser.add_argument("--zeroconf", nargs="?", const="espeak", help="Announce over zeroconf (optional name)")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO)
    settings = Settings(speed=args.speed, pitch=args.pitch, amplitude=args.amplitude, word_gap=args.word_gap)
    info = await build_info(args.language)
    # Only advertised voices (and the configured default) are ever passed to espeak-ng.
    advertised = frozenset(v.name for program in info.tts for v in program.voices)
    if args.voice not in advertised:
        _LOGGER.warning("Default voice %s isn't in the advertised list; check --voice and --language", args.voice)
    voices = advertised | {args.voice}
    state = ServerState(
        info=info,
        voices=voices,
        default_voice=args.voice,
        settings=settings,
        samples_per_chunk=args.samples_per_chunk,
        max_text=args.max_text,
        limit=asyncio.Semaphore(max(1, args.max_concurrent)),
    )

    server = AsyncServer.from_uri(args.uri)
    if args.zeroconf:
        if not isinstance(server, AsyncTcpServer):
            raise ValueError("Zeroconf requires a tcp:// uri")
        from wyoming.zeroconf import HomeAssistantZeroconf

        await HomeAssistantZeroconf(name=args.zeroconf, port=server.port, host=server.host).register_server()

    _LOGGER.info("Ready (default voice %s)", args.voice)
    task = asyncio.create_task(server.run(partial(EspeakEventHandler, state)))
    loop = asyncio.get_running_loop()
    loop.add_signal_handler(signal.SIGINT, task.cancel)
    loop.add_signal_handler(signal.SIGTERM, task.cancel)
    try:
        await task
    except asyncio.CancelledError:
        _LOGGER.info("Stopped")


def run() -> None:
    asyncio.run(main())


if __name__ == "__main__":
    run()
