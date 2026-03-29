import subprocess
import sys
import shutil
from pathlib import Path


class RealESRGANEngine:
    """Video upscaling using Real-ESRGAN (open-source)."""

    def __init__(self, config: dict):
        self.config = config["upscale"]["realesrgan"]

    def setup(self):
        """Install Real-ESRGAN via pip."""
        try:
            import realesrgan
        except ImportError:
            print("[Upscale] Installing Real-ESRGAN...")
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "realesrgan", "basicsr", "gfpgan"],
                check=True,
            )
            print("[Upscale] Real-ESRGAN installed.")

    def upscale_video(self, video_path: str, output_path: str) -> str:
        """Upscale a video using Real-ESRGAN frame by frame.

        Args:
            video_path: Path to input video.
            output_path: Path to save the upscaled video.

        Returns:
            Path to the upscaled video.
        """
        self.setup()

        from src.utils.video import get_ffmpeg_path

        scale = self.config.get("scale", 2)
        model_name = self.config.get("model", "RealESRGAN_x2plus")
        face_enhance = self.config.get("face_enhance", True)

        temp_dir = Path(output_path).parent / "upscale_temp"
        frames_in = temp_dir / "frames_in"
        frames_out = temp_dir / "frames_out"
        frames_in.mkdir(parents=True, exist_ok=True)
        frames_out.mkdir(parents=True, exist_ok=True)

        ffmpeg = get_ffmpeg_path()

        # Extract frames
        print("[Upscale] Extracting frames...")
        subprocess.run(
            [ffmpeg, "-i", video_path, "-qscale:v", "2",
             str(frames_in / "frame_%06d.png")],
            check=True, capture_output=True,
        )

        # Get FPS
        result = subprocess.run(
            [ffmpeg.replace("ffmpeg", "ffprobe"),
             "-v", "quiet", "-select_streams", "v",
             "-show_entries", "stream=r_frame_rate",
             "-of", "default=noprint_wrappers=1:nokey=1",
             video_path],
            capture_output=True, text=True,
        )
        fps_str = result.stdout.strip().split("\n")[0]
        if "/" in fps_str:
            num, den = fps_str.split("/")
            fps = float(num) / float(den)
        else:
            fps = float(fps_str)

        # Upscale frames with Real-ESRGAN
        print(f"[Upscale] Upscaling frames ({scale}x, model={model_name})...")
        cmd = [
            sys.executable, "-m", "realesrgan",
            "-i", str(frames_in),
            "-o", str(frames_out),
            "-n", model_name,
            "-s", str(scale),
        ]
        if face_enhance:
            cmd.append("--face_enhance")

        try:
            subprocess.run(cmd, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            # Fallback: use inference_realesrgan.py script
            print("[Upscale] Falling back to script-based upscaling...")
            self._upscale_frames_python(frames_in, frames_out, scale, model_name, face_enhance)

        # Reassemble video
        print("[Upscale] Reassembling video...")
        # Check output frame naming pattern
        out_frames = sorted(frames_out.glob("*.png"))
        if not out_frames:
            raise RuntimeError("Real-ESRGAN produced no output frames.")

        # Detect naming pattern
        first_frame = out_frames[0].name
        if "_out" in first_frame:
            pattern = str(frames_out / "frame_%06d_out.png")
        else:
            pattern = str(frames_out / "frame_%06d.png")

        subprocess.run(
            [ffmpeg, "-framerate", str(fps),
             "-i", pattern,
             "-i", video_path,
             "-map", "0:v", "-map", "1:a?",
             "-c:v", "libx264", "-crf", "18", "-preset", "slow",
             "-c:a", "aac",
             "-pix_fmt", "yuv420p",
             "-y", output_path],
            check=True, capture_output=True,
        )

        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)

        print(f"[Upscale] Video saved: {output_path}")
        return output_path

    def _upscale_frames_python(self, input_dir: Path, output_dir: Path,
                                scale: int, model_name: str, face_enhance: bool):
        """Upscale frames using Python API directly."""
        import cv2
        import glob
        from basicsr.archs.rrdbnet_arch import RRDBNet
        from realesrgan import RealESRGANer

        if scale == 2:
            model = RRDBNet(num_in_ch=3, num_out_ch=3, num_feat=64,
                            num_block=23, num_grow_ch=32, scale=2)
        else:
            model = RRDBNet(num_in_ch=3, num_out_ch=3, num_feat=64,
                            num_block=23, num_grow_ch=32, scale=4)

        upsampler = RealESRGANer(
            scale=scale, model_path=None, dni_weight=None,
            model=model, tile=400, tile_pad=10, pre_pad=0, half=True,
        )

        face_enhancer = None
        if face_enhance:
            from gfpgan import GFPGANer
            face_enhancer = GFPGANer(
                model_path="https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.3.pth",
                upscale=scale, arch="clean", channel_multiplier=2,
                bg_upsampler=upsampler,
            )

        frames = sorted(glob.glob(str(input_dir / "*.png")))
        total = len(frames)
        for i, frame_path in enumerate(frames):
            img = cv2.imread(frame_path, cv2.IMREAD_UNCHANGED)
            if face_enhancer:
                _, _, output = face_enhancer.enhance(
                    img, has_aligned=False, only_center_face=False, paste_back=True
                )
            else:
                output, _ = upsampler.enhance(img, outscale=scale)

            out_path = str(output_dir / Path(frame_path).name)
            cv2.imwrite(out_path, output)

            if (i + 1) % 50 == 0:
                print(f"  [{i + 1}/{total}] frames upscaled")

        print(f"  [{total}/{total}] frames upscaled")
