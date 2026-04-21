@echo off
REM NetWokie AI - Hugging Face Spaces Deployment Helper (Windows)
REM This script helps automate the deployment process

setlocal enabledelayedexpansion

echo.
echo ==========================================
echo NetWokie AI - HF Spaces Deployment Setup
echo ==========================================
echo.

REM Check if git is installed
git --version >nul 2>&1
if errorlevel 1 (
    echo X Git is not installed. Please install Git first.
    exit /b 1
)

echo Pre-deployment Checklist:
echo + Streamlit app created (streamlit_app.py)
echo + Requirements.txt optimized for HF
echo + Streamlit configuration created (.streamlit/config.toml)
echo + .gitignore configured
echo.

set /p SPACE_URL="Enter your HF Space URL (e.g., https://huggingface.co/spaces/username/NetWokie-AI): "

if "!SPACE_URL!"=="" (
    echo X Space URL is required
    exit /b 1
)

echo.
echo Preparing for deployment...

REM Create deployment directory
set DEPLOY_DIR=hf_space_temp
if exist "!DEPLOY_DIR!" (
    echo Removing existing deployment directory...
    rmdir /s /q "!DEPLOY_DIR!"
)

mkdir "!DEPLOY_DIR!"

echo Copying project files...

REM Copy essential files
copy streamlit_app.py "!DEPLOY_DIR!\" >nul
copy requirements.txt "!DEPLOY_DIR!\" >nul
copy README.md "!DEPLOY_DIR!\" >nul
copy .gitignore "!DEPLOY_DIR!\" >nul
xcopy .streamlit "!DEPLOY_DIR!\.streamlit\" /E /I /Y >nul

REM Copy optional directories
if exist ml_models (xcopy ml_models "!DEPLOY_DIR!\ml_models" /E /I /Y >nul) else (echo Note: ml_models not found [optional])
if exist data_pipeline (xcopy data_pipeline "!DEPLOY_DIR!\data_pipeline" /E /I /Y >nul) else (echo Note: data_pipeline not found [optional])
if exist ollama_ai (xcopy ollama_ai "!DEPLOY_DIR!\ollama_ai" /E /I /Y >nul) else (echo Note: ollama_ai not found [optional])

echo.
echo Cloning HF Space repository...
cd "!DEPLOY_DIR!"
git clone "!SPACE_URL!" space_repo

echo.
echo Copying project files to Space...
copy streamlit_app.py space_repo\ >nul
copy requirements.txt space_repo\ >nul
copy README.md space_repo\ >nul
copy .gitignore space_repo\ >nul
xcopy .streamlit space_repo\.streamlit\ /E /I /Y >nul
xcopy ..\ml_models space_repo\ml_models /E /I /Y >nul 2>nul
xcopy ..\data_pipeline space_repo\data_pipeline /E /I /Y >nul 2>nul
xcopy ..\ollama_ai space_repo\ollama_ai /E /I /Y >nul 2>nul

echo.
echo Pushing to Hugging Face...
cd space_repo
git config user.email "netwokie@example.com"
git config user.name "NetWokie AI Bot"
git add .
git commit -m "Deploy NetWokie AI - Automated deployment"
git push

echo.
echo ✓ Deployment complete!
echo.
echo Your Space is deploying at: !SPACE_URL!
echo This usually takes 2-5 minutes.
echo.
echo Check the Space settings to monitor the build status.
echo.
echo Cleaning up temporary files...
cd ..\..\
rmdir /s /q "!DEPLOY_DIR!"

echo ✓ Done!
echo.
