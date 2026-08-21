---
title: NetWokie AI
emoji: 🌐
colorFrom: blue
colorTo: indigo
sdk: streamlit
sdk_version: "1.28.1"
python_version: "3.11"
app_file: streamlit_app.py
pinned: false
---

# NetWokie AI

[![CI](https://github.com/Kaustavmp/NetWokie/actions/workflows/ci.yml/badge.svg)](https://github.com/Kaustavmp/NetWokie/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)

NetWokie AI is an network monitoring system that captures live traffic, classifies connected devices with a trained ML model, and detects anomalous/intrusion-style flows with an ensemble of classical models (RandomForest, Isolation Forest, Autoencoder). An optional local LLM (via [Ollama](https://ollama.com/)) turns the raw numbers into a plain-English risk summary.

It ships as three interchangeable front ends over the same backend logic: a real-time Flask + Socket.IO dashboard (installable as a PWA), a Streamlit app (deployed to Hugging Face Spaces for a no-install demo), and a thin Android WebView client that points at your backend.

## Quickstart (works out of the box, no external dataset required)

```bash
git clone https://github.com/Kaustavmp/NetWokie.git
cd NetWokie
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1. Generate a realistic labeled sample dataset (device traffic + intrusion flows)
python data_pipeline/generate_sample_dataset.py

# 2. Train the device classifier and the intrusion-detection ensemble
python ml_models/train_model.py
python ml_models/train_ensemble.py

# 3. Run it
python main.py
```

Then open `http://localhost:5000`. Packet capture needs [Npcap](https://npcap.com/) (Windows) or `libpcap` (Linux/Mac) and elevated privileges; without it, NetWokie AI automatically falls back to a WiFi-telemetry mode built from your active adapter and ARP cache, so the dashboard still shows live activity.

Want the browser-only demo instead? `streamlit run streamlit_app.py` (no privileges or capture needed — it runs on synthetic sample traffic).

### Using a real capture instead of the sample data

Drop CIC-IDS-style CSVs into `datasets/raw/` and run:
```bash
python data_pipeline/load_datasets.py
python data_pipeline/preprocess.py
python ml_models/train_model.py
python ml_models/train_ensemble.py
```
`ensemble_pipeline.py` auto-detects CICIDS-formatted columns (`Label`, `Flow.Packets.s`, `Flow.Bytes.s`, ...) vs. generic device-usage CSVs and adapts its feature engineering accordingly.

## Results (on the bundled synthetic dataset — see caveat below)

| Model | Task | Precision | Recall | F1 |
|---|---|---|---|---|
| RandomForest | 7-class attack classification (Normal/DDoS/DoS/PortScan/Bot/BruteForce/WebAttack) | 0.969 | 0.970 | 0.969 |
| Isolation Forest | Binary anomaly detection | 0.847 | 0.845 | 0.844 |
| Autoencoder (reconstruction error) | Binary anomaly detection | 0.881 | 0.878 | 0.877 |
| RandomForest | 8-class device-type classification | — | — | 0.815 accuracy |

**Caveat:** these numbers come from the synthetic generator in `data_pipeline/generate_sample_dataset.py` (class-conditional Gaussians with deliberate overlap), not a real packet capture. They're meant to demonstrate a working, reproducible pipeline with honest, non-trivial scores — not to claim real-world intrusion-detection performance. Swap in a real CIC-IDS2017/2018 capture (see above) before drawing any conclusions about real traffic.

## Project Structure

- `datasets/`: Raw and processed data, trained encoders/scalers (gitignored — regenerate with the quickstart above).
- `data_pipeline/`: Dataset consolidation, schema-aware cleaning, and the synthetic sample-data generator.
- `ml_models/`: Device classifier training/eval, plus the ensemble (RandomForest/Isolation Forest/Autoencoder, optional XGBoost/LSTM) pipeline.
- `network_sniffer/` + `capture.py`: Live packet capture via `scapy`, with automatic WiFi-telemetry fallback.
- `api_server/`: Flask + Socket.IO REST/streaming API serving traffic data, AI insights, and the dashboard.
- `ollama_ai/`: Talks to a local Ollama model to turn a traffic snapshot into a risk assessment.
- `dashboard/`: Real-time HTML/CSS/JS PWA dashboard.
- `streamlit_app.py`: Standalone Streamlit UI (used for the Hugging Face Spaces demo).
- `mobile/android/`: Thin Android WebView client that opens your backend's dashboard.
- `main.py`: Orchestrator — starts the sniffer and the live API/dashboard together.
- `tests/`: Pytest suite covering the API, packet-flow aggregation, and data pipeline.

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

CI (`.github/workflows/ci.yml`) runs this same suite on every push, after generating sample data and training both models fresh — so a green badge means the whole pipeline, not just imports, actually works.

## AI Insights (optional)

Install [Ollama](https://ollama.com/) and pull a model (defaults to `llama3`):
```bash
ollama run llama3
```
With Ollama running, the dashboard's "Analyze with Ollama" button sends the current traffic snapshot and gets back a structured risk level, explanation, and recommended action.

## 🚀 Hugging Face Spaces Deployment

The Streamlit app is deployed at [huggingface.co/spaces/KaustavMP/NetWokie-AI](https://huggingface.co/spaces/KaustavMP/NetWokie-AI), running in Docker with pre-generated demo traffic (no packet capture needed). Set `NETWOKIE_API_BASE` to a reachable Flask backend to stream that backend's live `/scan-network` data into the Streamlit UI instead of the demo data.

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py   # http://localhost:8501
```

To deploy your own fork: create a Space with the Docker SDK, push this repo to it, optionally set `NETWOKIE_API_BASE`, and it redeploys automatically on push.

## Android Client

`mobile/android/` is a lightweight WebView wrapper that opens your backend's dashboard URL (with a QR-code pairing flow for entering it on-device). It's a companion client, not a standalone native app — the backend (`python main.py`) still needs to be reachable on your network.
