"""Render a grayscale MP4 using Blender's Video Sequence Editor."""

import sys

import bpy


def main():
    source, destination, has_audio = sys.argv[sys.argv.index("--") + 1 :]
    scene = bpy.context.scene
    strips = scene.sequence_editor_create().strips
    movie = strips.new_movie("Video", source, 1, 1)
    movie.color_saturation = 0.0

    render = scene.render
    render.use_sequencer = True
    render.resolution_x = movie.elements[0].orig_width
    render.resolution_y = movie.elements[0].orig_height
    render.resolution_percentage = 100
    render.fps = max(1, round(movie.fps))
    render.fps_base = render.fps / movie.fps
    scene.frame_start = int(movie.frame_final_start)
    # A strip's end is exclusive, while the render's last frame is inclusive.
    scene.frame_end = int(movie.frame_final_end) - 1
    scene.view_settings.view_transform = "Standard"

    if hasattr(render.image_settings, "media_type"):
        render.image_settings.media_type = "VIDEO"
    render.image_settings.file_format = "FFMPEG"
    render.ffmpeg.format = "MPEG4"
    render.ffmpeg.codec = "H264"
    render.filepath = destination

    if has_audio == "1":
        strips.new_sound("Audio", source, 2, scene.frame_start)
        render.ffmpeg.audio_codec = "AAC"

    if bpy.ops.render.render(animation=True) != {"FINISHED"}:
        raise RuntimeError("Blender could not render the grayscale video.")


if __name__ == "__main__":
    main()
