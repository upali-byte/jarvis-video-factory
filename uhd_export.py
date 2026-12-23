"""Optional 4K upscale of a reviewed portrait cut; not native 4K."""
import json
import subprocess
import sys
from pathlib import Path

def export(source, destination):
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve() or destination.exists():
        raise ValueError("Choose a new destination")
    if destination.suffix.lower() != ".mp4":
        raise ValueError("Destination must be MP4")
    temporary = destination.with_name(destination.stem + ".partial.mp4")
    if temporary.exists():
        raise FileExistsError(temporary)
    try:
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(source),
                        "-map", "0:v:0", "-map", "0:a:0?",
                        "-vf", "scale=2160:3840:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,pad=2160:3840:(ow-iw)/2:(oh-ih)/2,setsar=1",
                        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(temporary)], check=True)
        result = json.loads(subprocess.check_output(["ffprobe", "-v", "error",
                    "-select_streams", "v:0", "-show_entries", "stream=width,height",
                    "-of", "json", str(temporary)]))
        stream = result["streams"][0]
        if (stream["width"], stream["height"]) != (2160, 3840):
            raise ValueError("Unexpected export dimensions")
        temporary.rename(destination)
        return stream
    finally:
        temporary.unlink(missing_ok=True)

if __name__ == "__main__":
    print(json.dumps(export(sys.argv[1], sys.argv[2])))
