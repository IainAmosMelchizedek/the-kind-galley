"""Generate display-sized WebP copies without modifying source photos."""

import io
from pathlib import Path
import sys

from PIL import Image, ImageOps

MAX_BYTES = 400_000
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def build_images(source, destination):
    images = Path(source) / "images"
    output = Path(destination) / "images" / "web"
    for path in sorted(images.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        relative = path.relative_to(images)
        if relative.parts[0] == "web":
            continue
        target = output / (str(relative) + ".webp")
        target.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(path) as original:
            image = ImageOps.exif_transpose(original)
            if image.width > 1600:
                image = image.resize((1600, max(1, round(image.height * 1600 / image.width))), Image.Resampling.LANCZOS)
            while True:
                encoded = io.BytesIO()
                image.save(encoded, format="WEBP", quality=80, method=6)
                if encoded.tell() <= MAX_BYTES:
                    target.write_bytes(encoded.getvalue())
                    break
                width = max(1, int(image.width * 0.9))
                height = max(1, int(image.height * 0.9))
                if (width, height) == image.size:
                    raise ValueError(f"Cannot compress image within {MAX_BYTES} bytes: {path}")
                image = image.resize((width, height), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    build_images(sys.argv[1], sys.argv[2])
