# Production candidate

`production.py` is separate from the fixed V1–V3 software-test fixtures. It generates an original twelve-scene outline and new dialogue through an Ollama endpoint, or accepts an original JSON script. Persistent episode history rejects matching titles, matching scripts and substantially similar premise wording. It is not a semantic originality guarantee.

The renderer targets 1080p encoded output from a 960x540 canvas at 24fps. It uses V3 vector character rigs, three provisional cast variants, room/school/park backgrounds, props, shot directions, basic articulated gestures and amplitude-based mouth animation. The four Kokoro Hindi base voices are assigned to five characters; two share a voice at different speeds. No eSpeak synthesized-audio fallback. Neither studio animation nor natural acting is guaranteed.

An actual measured 600–900 second episode with video/audio streams is required to pass the technical gate. It then enters awaiting_quality_review. No public or private upload occurs in this entry point. Human visual and voice review is still required; an automated technical test cannot establish professional quality.

## Host requirements

A permitted production compute host with persistent disk, network access, Python 3.12, FFmpeg/ffprobe, espeak-ng (Kokoro phonemization), Cairo, libsndfile, Noto Devanagari fonts, CPU PyTorch, and the dependencies in requirements.txt plus kokoro, misaki[en], soundfile, cairosvg and numpy. An accessible Ollama endpoint with the configured model is needed for automated stories. Keep the episode state across runs.

Cloud operator command: python production.py --state /persistent/nilu

No production host is deployed, no YouTube credentials are connected, no paid resources are authorized, and no production schedule is active. GitHub Actions is used for software checks only. The V3 test checks short fixture rendering and duplicate rejection, not a 10-minute episode. The previous runner failed with a package-server HTTP 403 before rendering; the workflow now uses Ubuntu 24.04 and removes the unused Microsoft package source.

The next acceptance test must be a complete, original episode on suitable production infrastructure, not repeated user downloads of intermediate test fixtures.
