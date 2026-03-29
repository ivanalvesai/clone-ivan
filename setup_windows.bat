@echo off
echo ============================================================
echo   Clone-Ivan - Windows Setup
echo   Requires: Python 3.10+, Git, NVIDIA GPU with CUDA
echo ============================================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install from https://python.org
    echo         Make sure to check "Add Python to PATH"
    pause
    exit /b 1
)

:: Check Git
git --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Git not found. Install from https://git-scm.com
    pause
    exit /b 1
)

:: Check ffmpeg
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo [WARNING] ffmpeg not found. Installing via winget...
    winget install FFmpeg
    echo Please restart this script after ffmpeg is installed.
    pause
    exit /b 1
)

:: Create virtual environment
echo [1/5] Creating virtual environment...
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat

:: Install PyTorch with CUDA
echo.
echo [2/5] Installing PyTorch with CUDA support...
pip install torch torchaudio torchvision --index-url https://download.pytorch.org/whl/cu121

:: Install requirements
echo.
echo [3/5] Installing dependencies...
pip install -r requirements.txt

:: Setup SadTalker
echo.
echo [4/5] Setting up SadTalker...
if not exist external\SadTalker (
    git clone --depth 1 https://github.com/OpenTalker/SadTalker.git external\SadTalker
    pip install -r external\SadTalker\requirements.txt
)

:: Create directories
echo.
echo [5/5] Creating directories...
if not exist input\scripts mkdir input\scripts
if not exist output mkdir output
if not exist models mkdir models

echo.
echo ============================================================
echo   Setup complete!
echo.
echo   Next steps:
echo   1. Add your face photo:  input\reference_face.jpg
echo   2. Record voice sample:  input\voice_reference.wav (10-30s)
echo   3. Run: python pipeline.py --script "Ola, teste!"
echo ============================================================
pause
