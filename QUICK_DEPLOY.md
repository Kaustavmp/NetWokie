# 🚀 NetWokie AI - HF Spaces Quick Deploy Guide

## One-Minute Setup

### Prerequisites
- ✓ Hugging Face account (free)
- ✓ Git installed
- ✓ Already have NetWokie AI files

### Step 1: Create Space (2 min)
Visit: https://huggingface.co/new-space
```
Name: NetWokie-AI
License: MIT (or your choice)
SDK: Docker
Visibility: Public
```
→ Click "Create Space" → Copy the HTTPS URL

### Step 2: Deploy Files (3 min)

**On Windows:**
```cmd
deploy_to_hf_spaces.bat
```
Paste your Space URL when prompted

**On Mac/Linux:**
```bash
chmod +x deploy_to_hf_spaces.sh
./deploy_to_hf_spaces.sh
```
Paste your Space URL when prompted

### Step 3: Wait & Access (2-5 min)
- Space builds automatically
- Check build status in Space settings
- Once done, app opens at your Space URL

**Your Space URL:** `https://huggingface.co/spaces/YOUR_USERNAME/NetWokie-AI`

---

## What You Get

✓ Interactive network analysis dashboard
✓ Real-time data visualization (Plotly)
✓ ML-powered threat detection
✓ AI insights (Ollama optional)
✓ Demo mode with sample data
✓ Multiple analysis views
✓ Zero configuration needed

---

## Dashboard Tabs

1. **🎬 Demo Mode** - Synthetic network data
2. **📊 Analysis** - Network statistics
3. **🤖 AI Insights** - Security recommendations
4. **📈 Statistics** - Trends & correlations

---

## Need Help?

📖 Full Guide: Read `HF_SPACES_DEPLOYMENT.md`
🆘 Troubleshoot: See `HF_SPACES_DEPLOYMENT.md#Troubleshooting`
📝 Details: See `HF_SPACES_DEPLOYMENT_SUMMARY.md`

---

## Manual Alternative (No Scripts)

```bash
# 1. Clone your Space
git clone https://huggingface.co/spaces/YOUR_USERNAME/NetWokie-AI
cd NetWokie-AI

# 2. Copy files from NetWokie-AI project
cp /path/to/NetWokie-AI/streamlit_app.py .
cp /path/to/NetWokie-AI/requirements.txt .
cp -r /path/to/NetWokie-AI/.streamlit .
cp -r /path/to/NetWokie-AI/ml_models .

# 3. Push to HF
git add .
git commit -m "Deploy NetWokie AI"
git push
```

---

## Files Ready for Deployment ✅

- ✅ `streamlit_app.py` - Main app
- ✅ `Dockerfile` - Launches Streamlit in the container
- ✅ `requirements.txt` - Dependencies
- ✅ `.streamlit/config.toml` - Config
- ✅ `ml_models/` - ML models
- ✅ `data_pipeline/` - Data tools
- ✅ `ollama_ai/` - AI integration
- ✅ `.gitignore` - Exclusions
- ✅ Deployment scripts ready

---

## Verify Deployment

After space builds, check:
1. Dashboard loads with no errors
2. Demo mode generates data
3. Visualizations display correctly
4. All tabs are clickable

---

That's it! 🎉 You're live on Hugging Face Spaces!

Share your Space URL with others to let them explore NetWokie AI.
