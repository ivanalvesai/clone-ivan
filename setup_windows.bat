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
    winget install Gyan.FFmpeg
    echo.
    echo ffmpeg installed! Please close and reopen this terminal,
    echo then run setup_windows.bat again.
    pause
    exit /b 1
)

:: Check NVIDIA GPU
nvidia-smi >nul 2>&1
if errorlevel 1 (
    echo [ERROR] NVIDIA GPU not detected. Install drivers from:
    echo         https://www.nvidia.com/drivers
    pause
    exit /b 1
)

:: Create virtual environment
echo [1/7] Creating virtual environment...
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat

:: Install PyTorch with CUDA
echo.
echo [2/7] Installing PyTorch with CUDA support...
pip install torch torchaudio torchvision --index-url https://download.pytorch.org/whl/cu121

:: Install requirements
echo.
echo [3/7] Installing dependencies...
pip install -r requirements.txt

:: Install Hugging Face CLI
echo.
echo [4/7] Installing Hugging Face CLI...
pip install huggingface_hub[cli]

:: Hugging Face login
echo.
echo [5/7] Hugging Face login (needed to download AI models)
echo.
echo ============================================================
echo   IMPORTANT: You need a free Hugging Face account.
echo.
echo   1. Create account at: https://huggingface.co/join
echo   2. Go to: https://huggingface.co/settings/tokens
echo   3. Create a token (Read access is enough)
echo   4. Accept XTTS license at:
echo      https://huggingface.co/coqui/XTTS-v2
echo ============================================================
echo.
huggingface-cli login

:: Setup SadTalker
echo.
echo [6/7] Setting up SadTalker...
if not exist external\SadTalker (
    git clone --depth 1 https://github.com/OpenTalker/SadTalker.git external\SadTalker
    pip install -r external\SadTalker\requirements.txt
)

:: Create directories
echo.
echo [7/7] Creating directories...
if not exist input\scripts mkdir input\scripts
if not exist output mkdir output
if not exist models mkdir models

echo.
echo ============================================================
echo   Setup complete!
echo.
echo   CHECKLIST before running:
echo   [1] Hugging Face login done (step 5 above)
echo   [2] XTTS license accepted on Hugging Face
echo   [3] Face photo added:   input\reference_face.jpg
echo   [4] Voice sample added: input\voice_reference.wav (10-30s)
echo.
echo   Then run:
echo   venv\Scripts\activate
echo   python pipeline.py --script "Ola, este e um teste!"
echo ============================================================
pause
