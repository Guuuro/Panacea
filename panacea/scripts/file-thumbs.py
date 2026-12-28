#!/usr/bin/env python3
"""
Fast cached image & video thumbnail generator for Panacea FilesView.
Streams "<filename>\t<thumb_path>" lines to stdout as thumbnails are ready.
"""

import concurrent.futures
import hashlib
import os
import signal
import subprocess
import sys
from pathlib import Path

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp",
    ".tif", ".tiff", ".avif", ".heic", ".heif",
}
VIDEO_EXTS = {
    ".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi",
    ".flv", ".ts", ".wmv", ".ogv", ".3gp",
}

CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME") or (Path.home() / ".cache")) / "panacea" / "file-thumbs"
MAX_DIM = 240
MAX_CACHE_FILES = 2500


def cache_path_for(entry: os.DirEntry, st: os.stat_result) -> Path:
    key = f"{entry.path}|{st.st_mtime_ns}|{st.st_size}".encode("utf-8", "surrogateescape")
    digest = hashlib.sha1(key).hexdigest()[:20]
    return CACHE_DIR / f"{digest}.jpg"


def make_image_thumb(src: Path, dst: Path) -> bool:
    tmp = dst.with_suffix(".tmp.jpg")
    try:
        from PIL import Image, ImageOps
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode not in ("RGB", "L"):
                if im.mode in ("RGBA", "LA") or ("transparency" in im.info):
                    bg = Image.new("RGB", im.size, (14, 14, 18))
                    rgba = im.convert("RGBA")
                    bg.paste(rgba, mask=rgba.split()[3])
                    im = bg
                else:
                    im = im.convert("RGB")
            elif im.mode == "L":
                im = im.convert("RGB")
            im.thumbnail((MAX_DIM, MAX_DIM), Image.Resampling.BILINEAR)
            im.save(tmp, format="JPEG", quality=82, optimize=False)
        os.replace(tmp, dst)
        return True
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
        # Fallback to ffmpeg for formats Pillow cannot decode (e.g. AVIF/HEIC)
        return make_ffmpeg_thumb(src, dst, seek=False)


def make_ffmpeg_thumb(src: Path, dst: Path, seek: bool = True) -> bool:
    tmp = dst.with_suffix(".tmp.jpg")
    attempts = (["-ss", "00:00:01"], []) if seek else ([],)
    for seek_args in attempts:
        cmd = [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            *seek_args,
            "-i", str(src),
            "-an", "-sn", "-dn",
            "-vframes", "1",
            "-vf", f"scale='min({MAX_DIM},iw)':-2",
            "-q:v", "6",
            str(tmp),
        ]
        try:
            r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
            if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 0:
                os.replace(tmp, dst)
                return True
        except Exception:
            pass
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
    return False


def prune_cache() -> None:
    try:
        files = [e for e in os.scandir(CACHE_DIR) if e.name.endswith(".jpg") and not e.name.endswith(".tmp.jpg")]
        if len(files) <= MAX_CACHE_FILES:
            return
        files.sort(key=lambda e: e.stat().st_mtime)
        for old in files[: len(files) - int(MAX_CACHE_FILES * 0.8)]:
            try:
                os.unlink(old.path)
            except OSError:
                pass
    except Exception:
        pass


def main() -> int:
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    if len(sys.argv) < 2:
        return 0
    target = Path(sys.argv[1])
    if not target.is_dir():
        return 0

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    pending = []
    try:
        with os.scandir(target) as it:
            for entry in it:
                try:
                    if not entry.is_file(follow_symlinks=True):
                        continue
                    ext = Path(entry.name).suffix.lower()
                    if ext in IMAGE_EXTS:
                        kind = "img"
                    elif ext in VIDEO_EXTS:
                        kind = "vid"
                    else:
                        continue
                    st = entry.stat(follow_symlinks=True)
                    dst = cache_path_for(entry, st)
                    if dst.exists() and dst.stat().st_size > 0:
                        sys.stdout.write(f"{entry.name}\t{dst}\n")
                    else:
                        pending.append((entry.name, Path(entry.path), dst, kind))
                except OSError:
                    continue
    except OSError:
        return 0

    sys.stdout.flush()
    if not pending:
        return 0

    # Generate uncached thumbnails in parallel and stream results live
    def worker(item):
        name, src, dst, kind = item
        ok = make_image_thumb(src, dst) if kind == "img" else make_ffmpeg_thumb(src, dst, seek=True)
        return (name, dst) if ok else None

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for res in pool.map(worker, pending):
            if res:
                name, dst = res
                sys.stdout.write(f"{name}\t{dst}\n")
                sys.stdout.flush()

    prune_cache()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
