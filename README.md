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

NetWokie AI is a complete, offline AI-powered network monitoring system that captures network traffic, utilizes machine learning to classify connected devices, and leverages local LLMs (Ollama) to perform security analyses and alert generations.

The Hugging Face Space runs the Streamlit dashboard. For real-time data, set `NETWOKIE_API_BASE` to a reachable Flask backend that exposes `/scan-network`; the Streamlit app will auto-refresh and stream that backend snapshot live.

## Project Structure

- `datasets/`: Place your raw dataset CSV files here. Models and encoders will also be saved here.
- `data_pipeline/`: Scripts to consolidate datasets and preprocess them for ML model training.
- `ml_models/`: Contains the model training and evaluation scripts.
- `network_sniffer/`: The `scapy` based background traffic capture.
- `api_server/`: Flask REST API serving traffic data, AI insights, and the web dashboard.
- `ollama_ai/`: The script interacting with the local `ollama` CLI to generate network insights.
- `dashboard/`: The frontend HTML/CSS/JS files for the User Interface.
- `main.py`: The entry orchestrator to spin everything up synchronously.

## Step-by-Step Setup Instructions

### 1. Install Dependencies
Make sure you are running Python 3.10+. Open your terminal in the project directory and run:

```bash
pip install -r requirements.txt
```

You will also need [Npcap](https://npcap.com/) (on Windows) or `libpcap` installed for `scapy` to capture packets correctly. 

If raw packet capture is blocked on your machine, NetWokie AI now falls back to a WiFi telemetry mode built from the active wireless adapter and ARP cache, so the dashboard can still show live network activity over your WiFi connection.

### 2. Prepare the AI LLM (Ollama)
Install [Ollama](https://ollama.com/). Pull the desired model (we default to `llama3`):
```bash
ollama run llama3
```
Ensure Ollama is running in the background for the AI insight feature to work.

### 3. Data Pipeline & Model Training
If you haven't trained your machine learning model yet:

1. **Clean Datasets**: Run the dataset consolidator. This reads all `.csv` files from the `/datasets` directory.
   ```bash
   python data_pipeline/load_datasets.py
   ```
2. **Preprocess**: Run the preprocessing script which cleans features, encodes categories, and normalizes numeric values.
   ```bash
   python data_pipeline/preprocess.py
   ```
3. **Train Model**: Run the training script to evaluate the Random Forest, Decision Tree, and KNN models, and save the best one automatically.
   ```bash
   python ml_models/train_model.py
   ```
4. **Train the ensemble pipeline**: This uses the CICIDS-style CSV in `datasets/` when available, trains the RF / Isolation Forest / autoencoder benchmarks, and also reports optional XGBoost and LSTM results if those packages are installed.
   ```bash
   python ml_models/train_ensemble.py
   ```

### 4. Running the Complete System
Once your model `device_classifier.pkl` is situated in `ml_models/`, run the orchestrator:

```bash
# **Ensure you run this with Administrative/sudo privileges to capture network packets**
python main.py
```

If you want to force a specific WiFi adapter, set `NETWOKIE_CAPTURE_IFACE` before launching:

```bash
set NETWOKIE_CAPTURE_IFACE=Wi-Fi
python main.py
```

On PowerShell, use:

```powershell
$env:NETWOKIE_CAPTURE_IFACE="Wi-Fi"
python main.py
```

### 5. View Dashboard
Navigate to `http://localhost:5000` in your web browser. The dashboard now receives live updates over Socket.IO and is packaged as a PWA with a Vivo Y29-friendly mobile layout, so it can be installed directly from the browser on Android.

## 🚀 Hugging Face Spaces Deployment

This project is deployed on Hugging Face Spaces with a Streamlit interface running in Docker, showcasing AI-powered network analysis capabilities.

### Deployment Features

- **Interactive Dashboard**: Explore network traffic analysis with real-time visualizations
- **AI Insights**: Powered by Ollama for intelligent network threat assessment
- **ML Model Integration**: Device classification using trained ensemble models
- **Demo Mode**: Pre-generated sample network data for demonstrations
- **Multiple Analysis Views**:
  - Network traffic visualization and metrics
  - Device distribution and protocol analysis
  - Threat detection and anomaly identification
  - AI-powered security insights
  - Statistical analysis and trends

### Run Locally with Streamlit

For local development and testing with the Streamlit interface:

```bash
# Install dependencies
pip install -r requirements.txt

# Run the Streamlit app
streamlit run streamlit_app.py
```

The app will open at `http://localhost:8501`

### Live Deployment

Visit the live deployment: [https://huggingface.co/spaces/KaustavMP/NetWokie-AI](https://huggingface.co/spaces/KaustavMP/NetWokie-AI)

### Deployment Configuration for HF Spaces

1. **Space Settings**: Configured to use the Docker SDK
2. **Requirements**: All dependencies specified in `requirements.txt`
3. **Entry Point**: `Dockerfile` starts Streamlit and loads `streamlit_app.py`
4. **Demo Mode**: Uses synthetic network data for demonstrations (no real packet capture needed)
5. **Optional Ollama Integration**: AI insights feature integrates with Ollama when available

### Customizing for Your Deployment

To fork and deploy your own version:

1. Create a new Hugging Face Space: https://huggingface.co/new-space
2. Clone this repository into your Space
3. Update the `streamlit_app.py` with your custom analysis logic
4. Optional: Add your trained ML models to the `ml_models/` directory
5. Push changes to automatically redeploy

### Key Files for Deployment

- `streamlit_app.py`: Main Streamlit application
- `requirements.txt`: Python dependencies (optimized for HF Spaces)
- `ml_models/`: Pre-trained ML models and ensemble pipelines
- `datasets/`: Sample data and model artifacts
