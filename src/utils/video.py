import subprocess
import shutil
from pathlib import Path


def get_ffmpeg_path() -> str:
    """Find ffmpeg binary."""
    path = shutil.which("ffmpeg")
    if not path:
        raise RuntimeError(
            "ffmpeg not found. Install from https://ffmpeg.org/download.html\n"
            "Windows: winget install FFmpeg"
        )
    return path


def get_video_duration(video_path: str) -> float:
    """Get video duration in seconds."""
    result = subprocess.run(
        [
            get_ffmpeg_path().replace("ffmpeg", "ffprobe"),
            "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_path,
        ],
        capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def concatenate_videos(video_paths: list[str], output_path: str):
    """Concatenate multiple video files into one."""
    if len(video_paths) == 1:
        shutil.copy2(video_paths[0], output_path)
        return

    list_file = Path(output_path).parent / "concat_list.txt"
    with open(list_file, "w") as f:
        for vp in video_paths:
            f.write(f"file '{Path(vp).resolve()}'\n")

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
    list_file.unlink(missing_ok=True)


def merge_audio_video(video_path: str, audio_path: str, output_path: str):
    """Replace video audio track with a new audio file."""
    subprocess.run(
        [
            get_ffmpeg_path(),
            "-i", video_path,
            "-i", audio_path,
            "-c:v", "copy",
            "-c:a", "aac",
            "-map", "0:v:0", "-map", "1:a:0",
            "-shortest",
            "-y", output_path,
        ],
        check=True, capture_output=True,
    )


def extract_audio(video_path: str, output_path: str):
    """Extract audio from video file."""
    subprocess.run(
        [
            get_ffmpeg_path(),
            "-i", video_path,
            "-vn", "-acodec", "pcm_s16le",
            "-ar", "16000", "-ac", "1",
            "-y", output_path,
        ],
        check=True, capture_output=True,
    )


def split_audio_chunks(audio_path: str, chunk_seconds: int, output_dir: str) -> list[str]:
    """Split audio into fixed-length chunks."""
    duration = get_video_duration(audio_path)
    chunks = []
    output_dir_path = Path(output_dir)
    output_dir_path.mkdir(parents=True, exist_ok=True)

    start = 0.0
    idx = 0
    while start < duration:
        chunk_path = str(output_dir_path / f"chunk_{idx:04d}.wav")
        subprocess.run(
            [
                get_ffmpeg_path(),
                "-i", audio_path,
                "-ss", str(start),
                "-t", str(chunk_seconds),
                "-y", chunk_path,
            ],
            check=True, capture_output=True,
        )
        chunks.append(chunk_path)
        start += chunk_seconds
        idx += 1

    return chunks
