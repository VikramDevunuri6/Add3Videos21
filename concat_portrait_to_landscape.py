import os
import sys
import random
import subprocess
import tempfile

VIDEO_EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".webm", ".m4v", ".mpg", ".mpeg", ".ts"
}

OUTPUT_WIDTH = 1920
OUTPUT_HEIGHT = 1080


def list_video_files(folder: str) -> list[str]:
    """Return full paths of all video files in the given folder."""
    files = []
    for fname in os.listdir(folder):
        if os.path.splitext(fname)[1].lower() in VIDEO_EXTENSIONS:
            files.append(os.path.join(folder, fname))
    return sorted(files)


def pillarbox_video(input_path: str, output_path: str) -> None:
    """
    Resize a 9:16 portrait video to fit inside a 16:9 (1920x1080) landscape
    frame with black bars on the sides.
    """
    # scale to fit height=1080 while keeping aspect ratio, then pad to 1920x1080
    vf = (
        f"scale={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"setsar=1"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-ac", "2",
        "-r", "30",
        "-movflags", "+faststart",
        output_path,
    ]

    print(f"Processing: {os.path.basename(input_path)} -> {os.path.basename(output_path)}")
    subprocess.run(cmd, check=True)


def concatenate_videos(video_paths: list[str], output_path: str) -> None:
    """Concatenate videos using FFmpeg's concat demuxer."""
    # Create a temporary concat list file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        for vpath in video_paths:
            # Escape single quotes in file paths for FFmpeg concat format
            escaped = vpath.replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")
        concat_list_path = f.name

    try:
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", concat_list_path,
            "-c", "copy",
            "-movflags", "+faststart",
            output_path,
        ]
        print(f"Concatenating {len(video_paths)} videos -> {output_path}")
        subprocess.run(cmd, check=True)
    finally:
        os.unlink(concat_list_path)


def main():
    if len(sys.argv) < 2:
        print(f"Usage: python {sys.argv[0]} <input_folder> [output_file]")
        sys.exit(1)

    input_folder = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) >= 3 else "output_landscape.mp4"

    if not os.path.isdir(input_folder):
        print(f"Error: '{input_folder}' is not a valid directory.")
        sys.exit(1)

    # Step 1: List video files
    videos = list_video_files(input_folder)
    print(f"Found {len(videos)} video file(s) in '{input_folder}'.")

    if len(videos) < 3:
        print("Error: Need at least 3 video files in the folder.")
        sys.exit(1)

    # Step 2: Randomly select 3
    selected = random.sample(videos, 3)
    print("Selected videos:")
    for v in selected:
        print(f"  - {os.path.basename(v)}")

    # Step 3: Pillarbox each video (portrait 9:16 -> landscape 16:9 with black bars)
    temp_dir = tempfile.mkdtemp(prefix="pillarbox_")
    processed_paths = []

    try:
        for i, video_path in enumerate(selected):
            out_name = f"processed_{i}.mp4"
            out_path = os.path.join(temp_dir, out_name)
            pillarbox_video(video_path, out_path)
            processed_paths.append(out_path)

        # Step 4: Concatenate
        concatenate_videos(processed_paths, output_file)
        print(f"\nDone! Output saved to: {output_file}")

    finally:
        # Clean up temp files
        for p in processed_paths:
            if os.path.exists(p):
                os.unlink(p)
        os.rmdir(temp_dir)


if __name__ == "__main__":
    main()