import os
import torch
from pathlib import Path


class XTTSEngine:
    """Text-to-Speech using Coqui XTTS v2 (local, free)."""

    def __init__(self, config: dict):
        self.config = config["tts"]["xtts"]
        self.language = config["tts"]["language"]
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    def load(self):
        """Load XTTS model (downloads on first run ~1.8GB)."""
        from TTS.api import TTS

        print(f"[TTS] Loading XTTS v2 on {self.device}...")
        self.model = TTS(self.config["model"]).to(self.device)
        print("[TTS] Model loaded.")

    def synthesize(self, text: str, output_path: str) -> str:
        """Generate speech from text using voice cloning.

        Args:
            text: Text to speak.
            output_path: Path to save the .wav file.

        Returns:
            Path to the generated audio file.
        """
        if self.model is None:
            self.load()

        ref_audio = self.config["reference_audio"]
        if not Path(ref_audio).exists():
            raise FileNotFoundError(
                f"Voice reference audio not found: {ref_audio}\n"
                "Record 10-30 seconds of your voice and save as input/voice_reference.wav"
            )

        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        self.model.tts_to_file(
            text=text,
            file_path=output_path,
            speaker_wav=ref_audio,
            language=self.language,
            speed=self.config.get("speed", 1.0),
        )

        print(f"[TTS] Audio saved: {output_path}")
        return output_path

    def synthesize_long(self, text: str, output_path: str, max_chars: int = 250) -> str:
        """Synthesize long text by splitting into sentences and concatenating.

        Args:
            text: Long text to speak.
            output_path: Path to save the final .wav file.
            max_chars: Max characters per chunk.

        Returns:
            Path to the generated audio file.
        """
        import re
        from src.utils.video import get_ffmpeg_path
        import subprocess

        # Split by sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)
        chunks = []
        current_chunk = ""

        for sentence in sentences:
            if len(current_chunk) + len(sentence) > max_chars and current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = sentence
            else:
                current_chunk += " " + sentence

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        if not chunks:
            chunks = [text]

        temp_dir = Path(output_path).parent / "tts_chunks"
        temp_dir.mkdir(parents=True, exist_ok=True)

        chunk_files = []
        for i, chunk in enumerate(chunks):
            chunk_path = str(temp_dir / f"chunk_{i:04d}.wav")
            print(f"[TTS] Generating chunk {i + 1}/{len(chunks)}: {chunk[:50]}...")
            self.synthesize(chunk, chunk_path)
            chunk_files.append(chunk_path)

        # Concatenate all chunks
        if len(chunk_files) == 1:
            import shutil
            shutil.copy2(chunk_files[0], output_path)
        else:
            list_file = temp_dir / "concat.txt"
            with open(list_file, "w") as f:
                for cf in chunk_files:
                    f.write(f"file '{Path(cf).resolve()}'\n")

            subprocess.run(
                [
                    get_ffmpeg_path(),
                    "-f", "concat", "-safe", "0",
                    "-i", str(list_file),
                    "-c", "copy",
                    "-y", output_path,
                ],
                check=True, capture_output=True,
            )

        # Cleanup temp chunks
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

        print(f"[TTS] Final audio saved: {output_path}")
        return output_path
