# Nilu Cartoon Studio

Original Hindi 2D family-comedy cartoon production project.

The Python engine generates simple reusable characters, dialogue-driven motion, Hindi speech, subtitles, a thumbnail and an MP4. This is a prototype, not studio-quality animation.

## Development
Install Python dependencies from requirements.txt and FFmpeg, eSpeak NG and a Devanagari font in a development environment. The demo uses a built-in story; non-demo story generation needs an Ollama endpoint and model. The GitHub Actions workflow is intended only for software testing, not scheduled video production.

## Deployment
Production rendering needs an appropriate cloud compute service. No always-free production host has been established. YouTube upload requires OAuth authorization and a reviewed audience setting. Keep credentials outside the repository. No automatic public publishing is enabled.

