#!/usr/bin/env python3
"""
Clone-Ivan Pipeline — Video Cloning System

Generates realistic talking-head videos from text scripts using:
- XTTS v2 or ElevenLabs for voice cloning
- SadTalker for lip-sync video generation
- FaceFusion for face swapping (optional)
- Real-ESRGAN for video upscaling

Usage:
    python pipeline.py --script "Olá, este é um teste." --face input/reference_face.jpg
    python pipeline.py --script-file input/scripts/roteiro.txt
    python pipeline.py --steps tts              # Run only TTS
    python pipeline.py --steps tts,lipsync      # Run TTS + Lip-sync
"""

import argparse
import shutil
import time
from datetime import datetime
from pathlib import Path

from src.utils.config import load_config


def create_tts_engine(config: dict):
    engine_name = config["tts"]["engine"]
    if engine_name == "xtts":
        from src.tts.xtts_engine import XTTSEngine
        return XTTSEngine(config)
    elif engine_name == "elevenlabs":
        from src.tts.elevenlabs_engine import ElevenLabsEngine
        return ElevenLabsEngine(config)
    else:
        raise ValueError(f"Unknown TTS engine: {engine_name}")


def create_lipsync_engine(config: dict):
    from src.lipsync.sadtalker_engine import SadTalkerEngine
    return SadTalkerEngine(config)


def create_faceswap_engine(config: dict):
    from src.faceswap.facefusion_engine import FaceFusionEngine
    return FaceFusionEngine(config)


def create_upscale_engine(config: dict):
    from src.upscale.realesrgan_engine import RealESRGANEngine
    return RealESRGANEngine(config)


def run_pipeline(args):
    config = load_config(args.config)

    # Parse steps
    all_steps = ["tts", "lipsync", "faceswap", "upscale"]
    if args.steps:
        steps = [s.strip() for s in args.steps.split(",")]
    else:
        steps = all_steps

    # Get script text
    if args.script:
        script_text = args.script
    elif args.script_file:
        script_path = Path(args.script_file)
        if not script_path.exists():
            raise FileNotFoundError(f"Script file not found: {args.script_file}")
        script_text = script_path.read_text(encoding="utf-8").strip()
    else:
        raise ValueError("Provide --script or --script-file")

    # Override face image if provided
    if args.face:
        config["lipsync"]["sadtalker"]["reference_face"] = args.face

    # Setup output paths
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(config["pipeline"]["output_dir"])
    temp_dir = Path(config["pipeline"]["temp_dir"])
    temp_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_name = args.output or f"video_{timestamp}.mp4"
    final_output = str(output_dir / output_name)

    start_time = time.time()
    current_artifact = None

    print("=" * 60)
    print(f"  CLONE-IVAN PIPELINE")
    print(f"  Steps: {', '.join(steps)}")
    print(f"  Script: {script_text[:80]}{'...' if len(script_text) > 80 else ''}")
    print("=" * 60)

    # Step 1: TTS
    if "tts" in steps:
        print("\n[1/4] TEXT-TO-SPEECH")
        print("-" * 40)
        tts = create_tts_engine(config)
        audio_path = str(temp_dir / f"audio_{timestamp}.wav")
        tts.synthesize_long(script_text, audio_path)
        current_artifact = audio_path
        print(f"  Audio generated: {audio_path}")
    elif args.audio:
        current_artifact = args.audio
        print(f"\n[1/4] TTS SKIPPED — Using audio: {args.audio}")
    else:
        print("\n[1/4] TTS SKIPPED")

    # Step 2: Lip-sync
    if "lipsync" in steps:
        if current_artifact is None:
            raise ValueError("Lip-sync requires audio. Run TTS first or provide --audio")
        print("\n[2/4] LIP-SYNC VIDEO GENERATION")
        print("-" * 40)
        lipsync = create_lipsync_engine(config)
        video_path = str(temp_dir / f"lipsync_{timestamp}.mp4")
        lipsync.generate(current_artifact, video_path)
        current_artifact = video_path
        print(f"  Video generated: {video_path}")
    else:
        print("\n[2/4] LIP-SYNC SKIPPED")

    # Step 3: Face Swap
    if "faceswap" in steps and config["faceswap"].get("enabled", False):
        if current_artifact is None or not current_artifact.endswith(".mp4"):
            raise ValueError("Face swap requires a video. Run lip-sync first.")
        print("\n[3/4] FACE SWAP")
        print("-" * 40)
        faceswap = create_faceswap_engine(config)
        swapped_path = str(temp_dir / f"swapped_{timestamp}.mp4")
        faceswap.swap(current_artifact, swapped_path)
        current_artifact = swapped_path
        print(f"  Face swap complete: {swapped_path}")
    else:
        print("\n[3/4] FACE SWAP SKIPPED")

    # Step 4: Upscale
    if "upscale" in steps and config["upscale"].get("enabled", True):
        if current_artifact is None or not current_artifact.endswith(".mp4"):
            raise ValueError("Upscale requires a video.")
        print("\n[4/4] VIDEO UPSCALING")
        print("-" * 40)
        upscaler = create_upscale_engine(config)
        upscaler.upscale_video(current_artifact, final_output)
        current_artifact = final_output
        print(f"  Upscaled video: {final_output}")
    else:
        # Copy last artifact as final output
        if current_artifact and current_artifact != final_output:
            shutil.copy2(current_artifact, final_output)
        print("\n[4/4] UPSCALE SKIPPED")

    # Cleanup temp
    if not config["pipeline"].get("keep_intermediate", False):
        shutil.rmtree(temp_dir, ignore_errors=True)

    elapsed = time.time() - start_time
    minutes = int(elapsed // 60)
    seconds = int(elapsed % 60)

    print("\n" + "=" * 60)
    print(f"  DONE! ({minutes}m {seconds}s)")
    print(f"  Output: {final_output}")
    print("=" * 60)

    return final_output


def main():
    parser = argparse.ArgumentParser(
        description="Clone-Ivan: AI Video Cloning Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full pipeline from text
  python pipeline.py --script "Olá, este é um teste de clonagem."

  # From a script file
  python pipeline.py --script-file input/scripts/roteiro.txt

  # Only generate audio
  python pipeline.py --script "Teste" --steps tts

  # Generate video from existing audio
  python pipeline.py --audio temp/audio.wav --steps lipsync

  # Custom face image
  python pipeline.py --script "Teste" --face photos/minha_foto.jpg

  # Custom output name
  python pipeline.py --script "Teste" --output meu_video.mp4
        """,
    )

    parser.add_argument("--script", "-s", type=str, help="Text script to speak")
    parser.add_argument("--script-file", "-f", type=str, help="Path to text file with script")
    parser.add_argument("--audio", "-a", type=str, help="Pre-recorded audio (skip TTS)")
    parser.add_argument("--face", type=str, help="Reference face image (overrides config)")
    parser.add_argument("--output", "-o", type=str, help="Output filename")
    parser.add_argument("--config", "-c", type=str, default="config.yaml", help="Config file path")
    parser.add_argument("--steps", type=str, help="Comma-separated steps: tts,lipsync,faceswap,upscale")
    parser.add_argument("--setup-only", action="store_true", help="Only download/setup dependencies")

    args = parser.parse_args()

    if args.setup_only:
        print("Setting up all dependencies...")
        config = load_config(args.config)
        create_lipsync_engine(config).setup()
        print("Setup complete!")
        return

    if not args.script and not args.script_file and not args.audio:
        parser.print_help()
        return

    run_pipeline(args)


if __name__ == "__main__":
    main()
