import argparse
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path
from pprint import pprint
from tempfile import TemporaryDirectory

import ffmpeg

parser = argparse.ArgumentParser()

parser.add_argument("file")

parser.add_argument("--watermark", action="store_true")
parser.add_argument("--add-to-video", choices=["before", "after", "both"])
parser.add_argument("--thumbnail", action="store_true")
parser.add_argument("--metadata", action="store_true")
parser.add_argument("--render", action="store_true")
parser.add_argument(
    "--external", action="store_true", help="Render a grayscale video with Blender"
)
parser.add_argument(
    "--blender-path", default="blender", help="Path to Blender's executable"
)

parser.add_argument("--v", action="store_true")
args = parser.parse_args()


ffmpeg_path = "ffmpeg"
ffmpeg_probe_path = "ffprobe"


def filerename(path):
    title = Path(path).stem.split("(", 1)[0]
    title = title.replace("_", " ")
    title = "".join(c for c in title if c.isalnum() or c.isspace())

    if title.islower():
        title = title.title()

    cleaned_title = "_".join(title.split()) + "_" + date.today().strftime("%Y%m%d")
    return cleaned_title


def watermark(path):
    watermark = ffmpeg.input(str(path))

    file_name = filerename(str(Path(args.file).name))

    watermark = ffmpeg.filter(
        watermark,
        "drawtext",
        text=file_name,
        x="w-tw-10",
        y="h-th-10",
        fontsize=24,
        fontcolor="white",
        alpha=0.5,
    )

    output_path = Path("output") / f"{file_name}_watermark.mp4"
    output = ffmpeg.output(watermark, str(output_path))

    ffmpeg.run(output, cmd=ffmpeg_path, overwrite_output=True)
    return output_path


def add_to_video(path):
    try:
        file_name = filerename(str(Path(args.file).name))
        output_path = Path("output") / f"{file_name}_blacked.mp4"

        if args.add_to_video == "before":
            video = ffmpeg.input(str(path)).video
            padded = video.filter("tpad", start=24, stop=0, color="black")
            ffmpeg.output(padded, str(output_path)).overwrite_output().run(
                cmd=ffmpeg_path
            )
        elif args.add_to_video == "after":
            video = ffmpeg.input(str(path)).video
            padded = video.filter("tpad", start=0, stop=24, color="black")
            ffmpeg.output(padded, str(output_path)).overwrite_output().run(
                cmd=ffmpeg_path
            )
        elif args.add_to_video == "both":
            video = ffmpeg.input(str(path)).video
            padded = video.filter("tpad", start=24, stop=24, color="black")
            ffmpeg.output(padded, str(output_path)).overwrite_output().run(
                cmd=ffmpeg_path
            )

        return output_path
    except (ffmpeg.Error, OSError, ValueError) as e:
        parser.error(str(e))


def thumbnail(path):
    try:
        video = ffmpeg.input(str(path), ss=1).video
        scale = video.filter("scale", 1280, 720)
        frame = scale.filter("pad", 1280, 720, "(ow-iw)/2", "(oh-ih)/2")

        output_path = Path("output") / f"{filerename(str(Path(args.file).name))}.jpg"
        output = ffmpeg.output(frame, str(output_path), vframes=1, update=1)
        output.overwrite_output().run(cmd=ffmpeg_path)

    except (ffmpeg.Error, OSError, ValueError) as e:
        parser.error(str(e))


def metadata(path):
    try:
        metadata = ffmpeg.probe(
            str(path),
            cmd=ffmpeg_probe_path,
        )
        if args.v:
            print(path)
            pprint(metadata)

        output_path = Path("output") / f"{filerename(str(Path(args.file).name))}.json"
        with open(output_path, "w") as jfile:
            json.dump(metadata, jfile, indent=4)

    except (ffmpeg.Error, OSError, ValueError) as e:
        parser.error(str(e))


def render(path):
    output_path = Path("output") / f"{filerename(args.file)}_v01.mp4"

    input = ffmpeg.input(str(path))
    output = ffmpeg.output(input, str(output_path))

    output.run(cmd=ffmpeg_path, overwrite_output=True)

    return output_path


def external(path, blender_path):
    output_path = Path("output") / f"{filerename(args.file)}_blackscale.mp4"
    script_path = Path(__file__).resolve().with_name("blender_grayscale.py")
    source_path = Path(path).resolve()
    streams = ffmpeg.probe(str(source_path), cmd=ffmpeg_probe_path)["streams"]
    has_audio = any(stream["codec_type"] == "audio" for stream in streams)

    with TemporaryDirectory(dir=output_path.parent) as temp_dir:
        rendered = Path(temp_dir).resolve() / output_path.name
        subprocess.run(
            [
                blender_path,
                "--background",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "--python",
                str(script_path),
                "--",
                str(source_path),
                str(rendered),
                str(int(has_audio)),
            ],
            check=True,
        )
        if not rendered.is_file() or rendered.stat().st_size == 0:
            raise RuntimeError("Blender did not produce a video.")
        rendered.replace(output_path)

    return output_path


if args.external:
    blender_path = shutil.which(args.blender_path)
    if not blender_path:
        parser.error(
            "Blender was not found. Supply its executable with --blender-path."
        )

Path("output").mkdir(exist_ok=True)

if args.thumbnail:
    thumbnail(args.file)


current_path = args.file
if args.watermark:
    current_path = watermark(current_path)

if args.add_to_video:
    current_path = add_to_video(current_path)

if args.external:
    current_path = external(current_path, blender_path)

if args.render:
    current_path = render(current_path)

if args.metadata:
    metadata(current_path)
