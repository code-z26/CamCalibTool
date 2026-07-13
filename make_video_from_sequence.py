import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image


DEFAULT_DATASET = Path(r"D:\bupt\P2\Camera\output\dataset_helmet_8cam_0001")


def find_ffmpeg(explicit_path=None):
    if explicit_path:
        path = Path(explicit_path)
        if path.exists():
            return str(path)

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg

    search_roots = []
    for env_name in ["LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"]:
        value = os.environ.get(env_name)
        if value:
            search_roots.append(Path(value))

    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / "ffmpeg.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WindowsApps" / "ffmpeg.exe",
    ]

    for root in search_roots:
        candidates.extend(root.glob("Microsoft/WinGet/Packages/**/ffmpeg.exe"))
        candidates.extend(root.glob("**/ffmpeg*/bin/ffmpeg.exe"))

    for candidate in candidates:
        if candidate.exists():
            return str(candidate)

    return None


def load_fps(dataset_dir):
    config_path = dataset_dir / "scene_config.json"
    if not config_path.exists():
        return 30

    with config_path.open("r", encoding="utf-8") as f:
        config = json.load(f)

    return int(config.get("fps", 30))


def list_camera_dirs(dataset_dir):
    image_dir = dataset_dir / "images"
    if not image_dir.exists():
        raise FileNotFoundError("Image directory not found: %s" % image_dir)

    return sorted([p for p in image_dir.iterdir() if p.is_dir()])


def list_frames(camera_dir):
    frames = sorted(camera_dir.glob("frame_*.png"))
    if not frames:
        raise FileNotFoundError("No frame_*.png files found in: %s" % camera_dir)

    return frames


def write_gif(frames, output_path, fps):
    duration_ms = int(round(1000.0 / fps))
    images = []

    for frame in frames:
        with Image.open(frame) as img:
            images.append(img.convert("P", palette=Image.Palette.ADAPTIVE))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(
        output_path,
        save_all=True,
        append_images=images[1:],
        duration=duration_ms,
        loop=0,
    )


def write_mp4_with_ffmpeg(camera_dir, output_path, fps, ffmpeg_path=None):
    ffmpeg = find_ffmpeg(ffmpeg_path)
    if not ffmpeg:
        return False

    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame_pattern = str(camera_dir / "frame_%04d.png")

    cmd = [
        ffmpeg,
        "-y",
        "-framerate",
        str(fps),
        "-i",
        frame_pattern,
        "-pix_fmt",
        "yuv420p",
        "-vcodec",
        "libx264",
        str(output_path),
    ]
    subprocess.run(cmd, check=True)
    return True


def convert_dataset(dataset_dir, make_mp4, ffmpeg_path=None):
    dataset_dir = Path(dataset_dir)
    fps = load_fps(dataset_dir)
    videos_dir = dataset_dir / "videos"
    results = []

    for camera_dir in list_camera_dirs(dataset_dir):
        frames = list_frames(camera_dir)
        camera_name = camera_dir.name

        gif_path = videos_dir / ("%s.gif" % camera_name)
        write_gif(frames, gif_path, fps)
        results.append(str(gif_path))

        if make_mp4:
            mp4_path = videos_dir / ("%s.mp4" % camera_name)
            if write_mp4_with_ffmpeg(camera_dir, mp4_path, fps, ffmpeg_path):
                results.append(str(mp4_path))
            else:
                print("ffmpeg not found, skipped MP4 for", camera_name)

    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset",
        default=str(DEFAULT_DATASET),
        help="Dataset directory containing images/<camera>/frame_*.png",
    )
    parser.add_argument(
        "--mp4",
        action="store_true",
        help="Also create MP4 files when ffmpeg is installed.",
    )
    parser.add_argument(
        "--ffmpeg",
        default=None,
        help="Explicit path to ffmpeg.exe, used when PATH has not refreshed.",
    )
    args = parser.parse_args()

    outputs = convert_dataset(args.dataset, args.mp4, args.ffmpeg)

    print("Video outputs:")
    for output in outputs:
        print("  " + output)


if __name__ == "__main__":
    main()
