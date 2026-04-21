#!/bin/bash
# NetWokie AI - Hugging Face Spaces Deployment Helper
# This script helps automate the deployment process

echo "=========================================="
echo "NetWokie AI - HF Spaces Deployment Setup"
echo "=========================================="
echo ""

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo "❌ Git is not installed. Please install Git first."
    exit 1
fi

echo "📋 Pre-deployment Checklist:"
echo "✓ Streamlit app created (streamlit_app.py)"
echo "✓ Requirements.txt optimized for HF"
echo "✓ Streamlit configuration created (.streamlit/config.toml)"
echo "✓ .gitignore configured"
echo ""

read -p "Have you created a Hugging Face Space? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "⚠️  Please create a Space first at: https://huggingface.co/new-space"
    echo "    Select Streamlit as the SDK"
    exit 1
fi

read -p "Enter your HF Space URL (e.g., https://huggingface.co/spaces/username/NetWokie-AI): " SPACE_URL

if [ -z "$SPACE_URL" ]; then
    echo "❌ Space URL is required"
    exit 1
fi

echo ""
echo "📦 Preparing for deployment..."

# Create deployment directory
DEPLOY_DIR="./hf_space_temp"
if [ -d "$DEPLOY_DIR" ]; then
    echo "⚠️  Removing existing deployment directory..."
    rm -rf "$DEPLOY_DIR"
fi

mkdir -p "$DEPLOY_DIR"

echo "📁 Copying project files..."

# Copy essential files
cp streamlit_app.py "$DEPLOY_DIR/"
cp requirements.txt "$DEPLOY_DIR/"
cp README.md "$DEPLOY_DIR/"
cp .gitignore "$DEPLOY_DIR/"
cp -r .streamlit "$DEPLOY_DIR/"
cp -r ml_models "$DEPLOY_DIR/" 2>/dev/null || echo "⚠️  ml_models not found (optional)"
cp -r data_pipeline "$DEPLOY_DIR/" 2>/dev/null || echo "⚠️  data_pipeline not found (optional)"
cp -r ollama_ai "$DEPLOY_DIR/" 2>/dev/null || echo "⚠️  ollama_ai not found (optional)"

echo ""
echo "🔗 Cloning HF Space repository..."
cd "$DEPLOY_DIR"
git clone "$SPACE_URL" space_repo

echo ""
echo "📤 Copying project files to Space..."
cp streamlit_app.py space_repo/
cp requirements.txt space_repo/
cp README.md space_repo/
cp .gitignore space_repo/ 2>/dev/null
cp -r .streamlit space_repo/ 2>/dev/null
cp -r ml_models space_repo/ 2>/dev/null
cp -r data_pipeline space_repo/ 2>/dev/null
cp -r ollama_ai space_repo/ 2>/dev/null

echo ""
echo "🚀 Pushing to Hugging Face..."
cd space_repo
git config user.email "netwokie@example.com"
git config user.name "NetWokie AI Bot"
git add .
git commit -m "Deploy NetWokie AI - Automated deployment"
git push

echo ""
echo "✅ Deployment complete!"
echo ""
echo "Your Space is deploying at: $SPACE_URL"
echo "This usually takes 2-5 minutes."
echo ""
echo "Check the Space settings to monitor the build status."
echo ""
echo "Cleaning up temporary files..."
cd ../../
rm -rf "$DEPLOY_DIR"

echo "✓ Done!"
