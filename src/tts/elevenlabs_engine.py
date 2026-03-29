import os
from pathlib import Path


class ElevenLabsEngine:
    """Text-to-Speech using ElevenLabs API (paid, premium quality)."""

    def __init__(self, config: dict):
        self.config = config["tts"]["elevenlabs"]
        self.client = None

    def load(self):
        """Initialize ElevenLabs client."""
        from elevenlabs.client import ElevenLabs

        api_key = self.config.get("api_key") or os.environ.get("ELEVENLABS_API_KEY")
        if not api_key:
            raise ValueError(
                "ElevenLabs API key required.\n"
                "Set ELEVENLABS_API_KEY env var or add to config.yaml"
            )

        self.client = ElevenLabs(api_key=api_key)
        print("[TTS] ElevenLabs client initialized.")

    def synthesize(self, text: str, output_path: str) -> str:
        """Generate speech using ElevenLabs API.

        Args:
            text: Text to speak.
            output_path: Path to save the .wav file.

        Returns:
            Path to the generated audio file.
        """
        if self.client is None:
            self.load()

        voice_id = self.config.get("voice_id")
        if not voice_id:
            raise ValueError(
                "ElevenLabs voice_id required.\n"
                "Clone your voice at https://elevenlabs.io and set voice_id in config.yaml"
            )

        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        audio = self.client.text_to_speech.convert(
            text=text,
            voice_id=voice_id,
            model_id=self.config.get("model", "eleven_multilingual_v2"),
            voice_settings={
                "stability": self.config.get("stability", 0.5),
                "similarity_boost": self.config.get("similarity_boost", 0.75),
            },
        )

        with open(output_path, "wb") as f:
            for chunk in audio:
                f.write(chunk)

        print(f"[TTS] Audio saved: {output_path}")
        return output_path

    def synthesize_long(self, text: str, output_path: str, max_chars: int = 5000) -> str:
        """Synthesize long text (ElevenLabs handles up to 5000 chars per request).

        Args:
            text: Long text to speak.
            output_path: Path to save the final audio file.
            max_chars: Max characters per API call.

        Returns:
            Path to the generated audio file.
        """
        import re
        import subprocess
        from src.utils.video import get_ffmpeg_path

        if len(text) <= max_chars:
            return self.synthesize(text, output_path)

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

        temp_dir = Path(output_path).parent / "tts_chunks"
        temp_dir.mkdir(parents=True, exist_ok=True)

        chunk_files = []
        for i, chunk in enumerate(chunks):
            chunk_path = str(temp_dir / f"chunk_{i:04d}.mp3")
            print(f"[TTS] Generating chunk {i + 1}/{len(chunks)}...")
            self.synthesize(chunk, chunk_path)
            chunk_files.append(chunk_path)

        # Concatenate
        list_file = temp_dir / "concat.txt"
        with open(list_file, "w") as f:
            for cf in chunk_files:
                f.write(f"file '{Path(cf).resolve()}'\n")

        subprocess.run(
            [
                get_ffmpeg_path(),
                "-f", "concat", "-safe", "0",
                "-i", str(list_file),
                "-y", output_path,
            ],
            check=True, capture_output=True,
        )

        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

        print(f"[TTS] Final audio saved: {output_path}")
        return output_path
