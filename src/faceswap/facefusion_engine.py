import subprocess
import sys
import shutil
from pathlib import Path


FACEFUSION_REPO = "https://github.com/facefusion/facefusion.git"
FACEFUSION_DIR = Path("external/facefusion")


class FaceFusionEngine:
    """Face swap using FaceFusion (open-source)."""

    def __init__(self, config: dict):
        self.config = config["faceswap"]["facefusion"]
        self.installed = False

    def setup(self):
        """Clone and setup FaceFusion if not already installed."""
        if FACEFUSION_DIR.exists() and (FACEFUSION_DIR / "facefusion.py").exists():
            self.installed = True
            return

        print("[FaceSwap] Setting up FaceFusion...")
        FACEFUSION_DIR.parent.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            ["git", "clone", "--depth", "1", FACEFUSION_REPO, str(FACEFUSION_DIR)],
            check=True,
        )

        # Install dependencies
        requirements = FACEFUSION_DIR / "requirements.txt"
        if requirements.exists():
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", str(requirements)],
                check=True,
            )

        self.installed = True
        print("[FaceSwap] FaceFusion setup complete.")

    def swap(self, video_path: str, output_path: str) -> str:
        """Apply face swap to a video.

        Args:
            video_path: Path to input video.
            output_path: Path to save the output video.

        Returns:
            Path to the face-swapped video.
        """
        if not self.installed:
            self.setup()

        source_face = self.config["source_face"]
        if not Path(source_face).exists():
            raise FileNotFoundError(
                f"Source face for swap not found: {source_face}\n"
                "Add the face image as input/swap_face.jpg"
            )

        print("[FaceSwap] Processing face swap...")

        cmd = [
            sys.executable, str(FACEFUSION_DIR / "facefusion.py"),
            "headless-run",
            "--source-paths", str(Path(source_face).resolve()),
            "--target-path", str(Path(video_path).resolve()),
            "--output-path", str(Path(output_path).resolve()),
            "--face-swapper-model", "inswapper_128_fp16",
            "--execution-providers", "cuda",
        ]

        enhancer = self.config.get("face_enhancer")
        if enhancer:
            cmd.extend(["--face-enhancer-model", enhancer])

        subprocess.run(cmd, check=True, cwd=str(FACEFUSION_DIR))

        if not Path(output_path).exists():
            raise RuntimeError("FaceFusion did not produce output.")

        print(f"[FaceSwap] Video saved: {output_path}")
        return output_path
