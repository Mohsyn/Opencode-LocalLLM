# OpenCode-localLLM

**opencode-localLLM** is a lightweight tool that makes it easy to configure **OpenCode** to use local LLMs for inference. With a modern GUI built on Tkinter, you can manage providers, models, and credentials without editing JSON files manually.

## Features

- Intuitive interface for managing `opencode.json` and `auth.json`
- Add, edit, and remove providers, models, and API keys
- Support for local LLMs to run inference offline
- Tracks unsaved changes and prevents accidental data loss
- Modern, responsive UI with keyboard shortcuts and enhanced usability

## Installation

```bash
git clone https://github.com/mohsyn/opencode-localLLM.git
cd opencode-localLLM
python opencode_config.py
```

No extra dependencies required — runs with standard Python libraries.

## Usage

1. Launch the app with `python opencode_config.py`.
2. Add your local LLM providers and models.
3. Configure default models for fast or primary inference.
4. Save changes and start using OpenCode with your local LLMs.

## License

MIT License
