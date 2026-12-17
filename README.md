# Video Review Renderer

A Python command-line tool for preparing review copies of video files. It can watermark a clip, add black frames at either end, export a thumbnail, and save the rendered video's technical metadata for QA.

## Project requirements

- Clean up input filenames and name each final render `Title_YYYYMMDD_v01.mp4` using the run date.
- Watermark the picture with the cleaned title and date.
- Add 24 black frames before the video, after it, or at both ends.
- Capture a 1280 × 720 thumbnail from the source and export FFprobe metadata as JSON.
- Pass the processed video through Blender for an optional grayscale render.

## Run a review pass

Use Python 3.14 with `ffmpeg` and `ffprobe` on your PATH. The watermark needs an FFmpeg build with `drawtext`. The second command generates an eight-second test pattern with audio.

```sh
python -m pip install -r requirements.txt
ffmpeg -f lavfi -i testsrc2=size=640x360:rate=24 -f lavfi -i sine=frequency=440 -t 8 -c:v libx264 -c:a aac sample.mp4
python main.py sample.mp4 --watermark --add-to-video both --thumbnail --render --metadata
```

The script writes to `output/`. Runs with the same title and date overwrite the corresponding outputs. The thumbnail comes from one second into the original. The metadata describes the last processing stage.

## QA checks

| File suffix | What to check |
| --- | --- |
| `_watermark.mp4` | The lower-right label includes the date. The clip still has 192 frames. |
| `_blacked.mp4` | The first and last 24 frames are black. |
| `_v01.mp4` | The final video has 240 frames at 24 fps, or 10 seconds. |
| `.json` | The video stream's `nb_frames` matches the final frame count. |
| `.jpg` | The image shows the test pattern at 1280 × 720. |

Watermarking and padding process the video stream only. Use these outputs for picture review.

## Optional grayscale pass

Install Blender with the video sequence editor API used by [blender_grayscale.py](blender_grayscale.py). Add `--blender-path` with the executable path if Blender is outside your PATH.

```sh
python main.py sample.mp4 --watermark --add-to-video both --external --render --metadata
```

Blender runs in the background after padding and before the final render.
