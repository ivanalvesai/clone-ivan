import os
import subprocess
import sys
from pathlib import Path


SADTALKER_REPO = "https://github.com/OpenTalker/SadTalker.git"
SADTALKER_DIR = Path("external/SadTalker")


class SadTalkerEngine:
    """Lip-sync video generation using SadTalker (open-source)."""

    def __init__(self, config: dict):
        self.config = config["lipsync"]["sadtalker"]
        self.installed = False

    def setup(self):
        """Clone and setup SadTalker if not already installed."""
        if SADTALKER_DIR.exists() and (SADTALKER_DIR / "inference.py").exists():
            self.installed = True
            return

        print("[LipSync] Setting up SadTalker...")
        SADTALKER_DIR.parent.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            ["git", "clone", "--depth", "1", SADTALKER_REPO, str(SADTALKER_DIR)],
            check=True,
        )

        # Install SadTalker dependencies
        subprocess.run(
            [sys.executable, "-m", "pip", "install",
             "-r", str(SADTALKER_DIR / "requirements.txt")],
            check=True,
        )

        self.installed = True
        print("[LipSync] SadTalker setup complete.")

    def download_models(self):
        """Download pretrained models for SadTalker."""
        checkpoints_dir = SADTALKER_DIR / "checkpoints"
        if checkpoints_dir.exists() and any(checkpoints_dir.iterdir()):
            return

        print("[LipSync] Downloading SadTalker models...")
        download_script = SADTALKER_DIR / "scripts" / "download_models.sh"

        if download_script.exists():
            # Use the provided download script
            subprocess.run(["bash", str(download_script)], cwd=str(SADTALKER_DIR), check=True)
        else:
            # Manual download via Python
            self._download_models_manual(checkpoints_dir)

        print("[LipSync] Models downloaded.")

    def _download_models_manual(self, checkpoints_dir: Path):
        """Download models manually using gdown/wget."""
        checkpoints_dir.mkdir(parents=True, exist_ok=True)

        model_urls = {
            "SadTalker_V0.0.2_256.safetensors": "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/SadTalker_V0.0.2_256.safetensors",
            "SadTalker_V0.0.2_512.safetensors": "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/SadTalker_V0.0.2_512.safetensors",
            "mapping_00109-model.pth.tar": "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/mapping_00109-model.pth.tar",
            "mapping_00229-model.pth.tar": "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/mapping_00229-model.pth.tar",
            "BFM_Fitting.zip": "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/BFM_Fitting.zip",
        }

        try:
            import requests
        except ImportError:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "requests"],
                check=True,
            )
            import requests

        for filename, url in model_urls.items():
            dest = checkpoints_dir / filename
            if dest.exists():
                continue
            print(f"  Downloading {filename}...")
            response = requests.get(url, stream=True)
            response.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

    def generate(self, audio_path: str, output_path: str) -> str:
        """Generate lip-synced video from audio and reference face.

        Args:
            audio_path: Path to audio file (.wav).
            output_path: Path to save the output video.

        Returns:
            Path to the generated video.
        """
        if not self.installed:
            self.setup()
        self.download_models()

        face_path = self.config["reference_face"]
        if not Path(face_path).exists():
            raise FileNotFoundError(
                f"Reference face not found: {face_path}\n"
                "Add your face photo as input/reference_face.jpg"
            )

        result_dir = Path(output_path).parent / "sadtalker_results"
        result_dir.mkdir(parents=True, exist_ok=True)

        size = self.config.get("size", 256)
        preprocess = self.config.get("preprocess", "crop")
        still = self.config.get("still_mode", False)
        expression_scale = self.config.get("expression_scale", 1.0)
        enhancer = self.config.get("enhancer", "gfpgan")

        cmd = [
            sys.executable, str(SADTALKER_DIR / "inference.py"),
            "--driven_audio", str(Path(audio_path).resolve()),
            "--source_image", str(Path(face_path).resolve()),
            "--result_dir", str(result_dir.resolve()),
            "--size", str(size),
            "--preprocess", preprocess,
            "--expression_scale", str(expression_scale),
            "--enhancer", enhancer,
        ]

        if still:
            cmd.append("--still")

        print(f"[LipSync] Generating video (size={size}, preprocess={preprocess})...")
        subprocess.run(cmd, check=True, cwd=str(SADTALKER_DIR))

        # Find the generated video
        generated = sorted(result_dir.rglob("*.mp4"), key=lambda p: p.stat().st_mtime)
        if not generated:
            raise RuntimeError("SadTalker did not produce any output video.")

        latest = generated[-1]
        import shutil
        shutil.copy2(str(latest), output_path)

        # Cleanup
        shutil.rmtree(result_dir, ignore_errors=True)

        print(f"[LipSync] Video saved: {output_path}")
        return output_path
