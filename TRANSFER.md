# Transfer & Setup Guide

Steps to get Jarvis running on a new machine.

---

## 1. Python Environment

Requires Python 3.12. Create and activate the virtual environment:

```bash
python3 -m venv mainenv
source mainenv/bin/activate
pip install -r requirements.txt
```

### PyTorch (manual — commented out in requirements.txt)

Install PyTorch matching your CUDA version. For CUDA 12.4:

```bash
pip install torch==2.6.0 torchaudio==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
```

For CPU-only:

```bash
pip install torch==2.6.0 torchaudio==2.6.0+cpu torchvision==0.21.0+cpu --index-url https://download.pytorch.org/whl/cpu
```

---

## 2. Configuration File

Copy `classes/conf.conf` to the new machine. It contains all API keys and credentials:

- OpenAI API key
- ElevenLabs TTS API key
- Picovoice/Porcupine API key (wake word)
- Govee API key (smart lighting)
- NewsAPI key
- Twilio SID + token
- Telegram bot API token
- Google CalDAV credentials (app password)
- Brain server IP + port (`jarvis_ip`, `jarvis_port`)

Update `jarvis_ip` to the new machine's IP address.

---

## 3. Artifact Files to Copy

These are gitignored and must be manually transferred:

| File | Purpose |
|------|---------|
| `artifacts/jarvis_done.wav` | Audio confirmation chime (hardcoded path — see note below) |
| `artifacts/activation_keys.txt` | Keywords that trigger function/skill calling |
| `artifacts/news_whitelist.txt` | News topic whitelist |
| `artifacts/news_blacklist.txt` | News topic blacklist |
| `artifacts/memory_db/` | ChromaDB conversation memory (optional — can start fresh) |

### Hardcoded path note

`ecosystem/listener_client.py` has `jarvis_done.wav` hardcoded to `/home/cnrdxn/projects/house-butler/artifacts/jarvis_done.wav`. If the project is at a different path on the new machine, update line 27 of that file.

---

## 4. Tuya Smart Home Devices

`devices.json`, `tinytuya.json`, and `snapshot.json` are device-specific and network-specific. You have two options:

**Option A — Copy existing files** (if devices are on the same network):

Copy these from the old machine:
- `artifacts/devices.json`
- `artifacts/tinytuya.json`
- `artifacts/snapshot.json`

**Option B — Rediscover (new network or new devices)**:

```bash
source mainenv/bin/activate
python3 -m tinytuya wizard
```

This will regenerate `devices.json`, `tinytuya.json`, and `snapshot.json` in `artifacts/`.

---

## 5. Auto-downloaded Models (no action needed)

These are fetched automatically on first run:

- **Whisper** (`base.en`) — downloaded by `faster-whisper` on first STT use
- **`all-MiniLM-L6-v2`** — downloaded by `sentence-transformers` on first memory use

---

## 6. Verify Setup

```bash
source mainenv/bin/activate

# Test the brain server starts
python3 -m ecosystem.manual_input

# Run the test suite
pytest
```

---

## What NOT to Transfer

These are unused/legacy and can be ignored:

- `models/Mistral-7B-Instruct-v0.3-GPTQ-4bit/` — local LLM, not used
- `models/intent_classification/`, `models/snips-nlu-bert-base/`, `models/XLMRoberta-Alexa-Intents-Classification/` — legacy intent models, not used
- `packages/TTS/`, `packages/AutoGPTQ/`, `packages/GPTQModel/` — local packages, not used
- `models/stt/`, `models/WhisperLive/` — Whisper loaded from pip package, not these dirs
- `butlerenv/` — old unused virtual environment
