import os
import yaml
from pathlib import Path


def load_config(config_path: str = "config.yaml") -> dict:
    """Load and validate pipeline configuration."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # Override ElevenLabs API key from env var
    env_key = os.environ.get("ELEVENLABS_API_KEY")
    if env_key:
        config["tts"]["elevenlabs"]["api_key"] = env_key

    # Ensure directories exist
    for dir_key in ["output_dir", "temp_dir"]:
        dir_path = Path(config["pipeline"].get(dir_key, dir_key))
        dir_path.mkdir(parents=True, exist_ok=True)

    return config
