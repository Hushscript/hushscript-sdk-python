# Changelog

## [1.3.2](https://github.com/Hushscript/hushscript-sdk-python/compare/v1.3.1...v1.3.2) (2026-12-28)


### Bug Fixes

* split subtitles between words in Chinese, Japanese, Thai, Lao, Khmer, Burmese and Tibetan, and caption slow speech to its end ([1ee931e](https://github.com/Hushscript/hushscript-sdk-python/commit/1ee931e9c7c250461630d43997bd8968790d9a9d))
* text output joins two Chinese or Japanese utterances of one speaker without a space

## [1.3.1](https://github.com/Hushscript/hushscript-sdk-python/compare/v1.3.0...v1.3.1) (2026-12-21)


### Miscellaneous Chores

* **deps:** refresh the locked dependency set (cryptography 51.0.1, idna 3.22, urllib3 2.8.1 and others), dev tooling, CI actions and image pins

## [1.3.0](https://github.com/Hushscript/hushscript-sdk-python/compare/v1.2.1...v1.3.0) (2026-12-01)


### Features

* require Python 3.14 or later (was 3.10); CI tests 3.14 and 3.15 ([683f5f8](https://github.com/Hushscript/hushscript-sdk-python/commit/683f5f89df41125a58295f88d02c6fcef218aec6))

### Dependencies

* runtime dependencies are now `httpx`, `mutagen` and `attrs` only: `typing-extensions`, `anyio`, `async-timeout` and `exceptiongroup` are no longer required, since Python 3.14 covers them ([a854183](https://github.com/Hushscript/hushscript-sdk-python/commit/a8541838c2160121b866e17fc91a927f3f12144f))
* `httpx` >=0.29.0,<0.30 (was >=0.28.1,<0.29)

## [1.2.1](https://github.com/Hushscript/hushscript-sdk-python/compare/v1.2.0...v1.2.1) (2026-11-27)


### Bug Fixes

* sync the spec with the backend: org summary drops is_owner and owner_user_id (never sent) and adds matter_code_policy, rebill_rate_cents_per_hour and letterhead; upload mode is standard or private; six more upload options; rotate always returns expires_at ([c62fcfa](https://github.com/Hushscript/hushscript-sdk-python/commit/c62fcfa3d759b8df4eed53fa5062d29435806a15))

## [1.2.0](https://github.com/Hushscript/hushscript-sdk-python/compare/v1.1.2...v1.2.0) (2026-11-27)

### Features

* add the `vet_mode` (Veterinary mode, beta; en, en_au, en_uk, en_us, es, fr, de, de_ch; refused with `medical_mode` and in private mode) and `keep_disfluencies` (free, default off) transcription options, both echoed in the job options summary; the medical language list is synced.

### Bug Fixes

* sync `openapi.json` with the production spec (`translation_targets` loses `maxItems`: the API counts the 15-target cap after dedup, as the preflight already does) and pin the conformance suite to `v1.1.0`.
* `transcribe()` no longer forces speaker detection on when `translate_to` is set: `speakers=False` is sent as given, as the API now takes it.
* refuse a `translate_to` of more than 15 distinct targets (trimmed, lowercased) with `PreflightError` `invalid_option` before any request; the API refuses it with `invalid_transcription_options`.
* regenerate the models from the current API spec: translation targets are any base source language code (99), and jobs and transcripts carry `origin_source` and `origin_app`, jobs also `title`.

### Documentation

* README links point at the live pricing page and the SDK section of the developers page; the old `/pricing` and `/sdks` URLs redirect there.

## [1.1.2](https://github.com/Hushscript/hushscript-sdk-python/compare/v1.1.1...v1.1.2) (2026-11-09)


### Miscellaneous Chores

* release 1.1.2 ([d101668](https://github.com/Hushscript/hushscript-sdk-python/commit/d101668023c8eb97fdcda9aa4851f13facf3d026))

## [1.1.1](https://github.com/Hushscript/hushscript-sdk-python/compare/v1.1.0...v1.1.1) (2026-10-31)


### Bug Fixes

* **deps:** update dependencies to latest ([f74c0d8](https://github.com/Hushscript/hushscript-sdk-python/commit/f74c0d8ab32ed86d50345c4b3b453f87dde15e47))

## [1.1.0](https://github.com/Hushscript/hushscript-sdk-python/compare/v1.0.0...v1.1.0) (2026-10-23)


### Features

* sync with the api spec ([801a89e](https://github.com/Hushscript/hushscript-sdk-python/commit/801a89e899d962ef4d551b34503593ab48d1c3df))

## 1.0.0 (2026-10-13)


### Features

* initial release ([a8fd980](https://github.com/Hushscript/hushscript-sdk-python/commit/a8fd9808c04de2bc42058d70be4e633dc24f7699))


### Miscellaneous Chores

* release 1.0.0 ([911afa9](https://github.com/Hushscript/hushscript-sdk-python/commit/911afa9d956905fd917fe405eccfebd1d0d3f1c5))
