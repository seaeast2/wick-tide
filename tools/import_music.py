"""Convert the five 48-second Wick Tide WAV masters into 22.05 kHz mono Ogg Vorbis."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets/music"
TRACKS = ["salt_quay", "moss_garden", "ember_kiln", "glass_reef", "boss_duel"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=DEST)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    manifest = ROOT / "project.json"
    project = json.loads(manifest.read_text())
    DEST.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST) as scratch:
        outputs = []
        for name in TRACKS:
            target = Path(scratch) / (name + ".ogg")
            subprocess.run([
                args.ffmpeg, "-nostdin", "-v", "error", "-xerror", "-i", str(args.folder/(name+".wav")),
                "-map_metadata", "-1", "-vn", "-t", "48", "-ac", "1", "-ar", "22050",
                "-af", "aformat=channel_layouts=mono,loudnorm=I=-17:TP=-2:LRA=9,aresample=22050,"
                       "afade=t=in:d=0.005,afade=t=out:st=47.985:d=0.015",
                "-c:a", "libvorbis", "-q:a", "5", str(target)
            ], check=True)
            outputs.append(target)
        project["music"] = ["assets/music/" + p.name for p in outputs]
        for path in outputs:
            path.replace(DEST / path.name)
        manifest.write_text(json.dumps(project, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
