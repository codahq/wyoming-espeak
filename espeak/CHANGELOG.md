# Changelog

## 0.4.1

- Regional voices (such as `en-us-nyc`) are listed under the language they belong to (`en-us`) instead of as a language of their own.

## 0.4.0

- Per-request volume: a `speaker` of `amplitude=N` (0–200) overrides the app's amplitude for that phrase.

## 0.3.0

- Only voices the server advertises (plus the configured default) are accepted; unknown voices fall back to the default.
- Text capped at 2,000 characters, at most two synthesis processes at once, and a 30-second timeout per phrase.
- Empty text returns an empty audio stream instead of an error.
- Docker health check, so the Supervisor restarts the app if the server stops answering.
- Option descriptions, documentation, icon and logo.

## 0.2.0

- Alpine base image with only eSpeak NG, Python and the Wyoming library; no zeroconf.
- Offers `en-us` only by default; default voice `en-us+klatt5`.

## 0.1.0

- First release.
