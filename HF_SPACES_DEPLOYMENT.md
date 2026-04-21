# Hugging Face Spaces Deployment Guide

This document provides step-by-step instructions for deploying NetWokie AI to Hugging Face Spaces.

## Prerequisites

- Hugging Face account: https://huggingface.co
- Git installed on your machine
- Basic knowledge of Git commands

## Deployment Steps

### Step 1: Create a New Hugging Face Space

1. Visit https://huggingface.co/new-space
2. Fill in the form:
   - **Space name**: `NetWokie-AI`
   - **License**: Choose appropriate (e.g., MIT, Apache 2.0)
   - **Space SDK**: Select **Docker**
   - **Visibility**: Public or Private based on preference

3. Click "Create Space"

### Step 2: Clone Your Space Repository

```bash
git clone https://huggingface.co/spaces/YOUR_USERNAME/NetWokie-AI
cd NetWokie-AI
```

### Step 3: Add Project Files

Copy all NetWokie-AI project files to the cloned directory:

```bash
# From your NetWokie-AI project directory
cp -r * /path/to/huggingface/space/
```

Essential files to include:
- `streamlit_app.py` (Entry point)
- `Dockerfile` (Launches Streamlit inside the container)
- `requirements.txt` (Dependencies)
- `.streamlit/config.toml` (Streamlit configuration)
- `README.md` (Documentation)
- `ml_models/` directory
- `data_pipeline/`, `ollama_ai/`, etc.

### Step 4: Update Requirements

Ensure `requirements.txt` includes all Streamlit dependencies:

```
pandas==2.0.3
numpy==1.24.3
scikit-learn==1.3.0
matplotlib==3.7.2
seaborn==0.12.2
joblib==1.3.1
requests==2.31.0
plotly==5.16.1
streamlit==1.28.1
flask==2.3.3
flask-cors==4.0.0
flask-socketio==5.3.4
python-socketio==5.9.0
python-engineio==4.7.1
```

Use the `Dockerfile` in the repo root to start Streamlit on port `8501`.

### Step 5: Push to Hugging Face

```bash
cd /path/to/huggingface/space/
git add .
git commit -m "Deploy NetWokie AI"
git push
```

The space will automatically redeploy after pushing.

### Step 6: Verify Deployment

1. Navigate to your Space URL: `https://huggingface.co/spaces/YOUR_USERNAME/NetWokie-AI`
2. Wait for the build to complete (usually 2-5 minutes)
3. The Streamlit app should load automatically

## Features in Deployed Space

### Demo Mode ★ Recommended
- Generate synthetic network traffic samples
- Visualize packet distributions
- Analyze device types and protocols
- No real network access needed

### Analysis Tab
- Comprehensive network statistics
- Device threat analysis
- Anomaly detection results

### AI Insights Tab
- Ollama integration (if available)
- Automated security recommendations
- Network vulnerability assessment

### Statistics Tab
- Protocol statistics
- Bandwidth usage trends
- Threat score correlations

## Important Notes

### Large Files
- Model files (.pkl) should be kept under 100MB
- If models exceed size limits, consider using Hugging Face Model Hub
- Reference models via Hub API instead of uploading directly

### GPU/Computational Requirements
- Standard Streamlit spaces are CPU-based
- For GPU support, upgrade to a paid Space tier
- Demo mode works well on free tier

### Data Privacy
- Sample data is generated synthetically
- No real network traffic is captured on HF servers
- All processing happens in the browser/server

## Customization

### Add Your Own Models

1. Train your ensemble locally:
   ```bash
   python ml_models/train_ensemble.py
   ```

2. Place trained models in `ml_models/` directory

3. Update `streamlit_app.py` to load your models:
   ```python
   model = joblib.load("ml_models/your_model.pkl")
   ```

### Modify Dashboard Theme

Edit `.streamlit/config.toml`:

```toml
[theme]
primaryColor = "#YOUR_COLOR"
backgroundColor = "#YOUR_COLOR"
...
```

### Add Custom Analysis

Extend `streamlit_app.py` with additional analysis sections:

```python
elif mode == "Your Custom Mode":
    st.subheader("Custom Analysis")
    # Your code here
```

## Troubleshooting

### Build Fails
- Check `requirements.txt` for incompatible versions
- Verify all imports are available in specified packages
- Check Space logs for error details

### App Crashes
- Monitor Streamlit app logs in HF Space settings
- Reduce data generation size if memory issues occur
- Check for missing dependencies

### Performance Issues
- Reduce sample data size in demo mode
- Optimize visualizations
- Cache expensive computations using `@st.cache_resource`

## Updating Your Space

1. Make changes locally
2. Add and commit files:
   ```bash
   git add .
   git commit -m "Update: description of changes"
   ```
3. Push to Hugging Face:
   ```bash
   git push
   ```

The space will automatically rebuild.

## Support & Resources

- Hugging Face Spaces Docs: https://huggingface.co/docs/hub/spaces
- Streamlit Documentation: https://docs.streamlit.io
- NetWokie AI Repository: [Your repo link]

## License

This project is licensed under [Your License]. See LICENSE file for details.
