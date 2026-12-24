"""Makes a website version of a large scan. Your original is never changed.

    python tools/shrink_pdf.py originals/vogelkwartet.pdf
    python tools/shrink_pdf.py originals/vogelkwartet/      (a folder with one picture per page)

The result goes to files/pdf/ and stays under 24 MB. It starts at 300 dpi in good
quality and only goes lower when the file would still be too large.
"""
import io
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 24 * 1024 * 1024
STEPS = [(300, 88), (300, 80), (300, 72), (300, 62), (250, 62), (200, 65), (150, 60), (120, 50)]
PICTURES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
Image.MAX_IMAGE_PIXELS = 400_000_000  # an A3 page at 600 dpi is about 70 million


def pages(source, dpi):
    """Yields every page as a picture at the wanted dpi."""
    if source.is_dir():
        for file in sorted(f for f in source.iterdir() if f.suffix.lower() in PICTURES):
            with Image.open(file) as image:
                scanned = float(image.info.get("dpi", (600, 600))[0]) or 600
                factor = min(1, dpi / scanned)
                size = (max(1, round(image.width * factor)), max(1, round(image.height * factor)))
                yield image.convert("RGB").resize(size, Image.LANCZOS), dpi if factor < 1 else scanned
    else:
        import pypdfium2
        doc = pypdfium2.PdfDocument(source)
        for page in doc:
            yield page.render(scale=dpi / 72).to_pil().convert("RGB"), dpi
        doc.close()


def make(source, dpi, quality):
    """Builds the PDF in memory, one page at a time."""
    out, first = io.BytesIO(), True
    for image, real_dpi in pages(source, dpi):
        image.save(out, "PDF", resolution=real_dpi, quality=quality, append=not first)
        first = False
        if out.tell() > LIMIT * 1.2:
            return None
    return None if first else out.getvalue()


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    source = Path(sys.argv[1])
    if not source.exists():
        sys.exit(f"I can't find {source}.")
    if source.is_dir() and not any(f.suffix.lower() in PICTURES for f in source.iterdir()):
        sys.exit(f"There are no pictures in {source}.")
    target = ROOT / "files" / "pdf" / (source.stem.lower().replace(" ", "-") + ".pdf")
    if target.resolve() == source.resolve():
        sys.exit("Keep the original outside files/pdf/, for example in originals/.")
    for dpi, quality in STEPS:
        print(f"Trying {dpi} dpi, quality {quality}...")
        data = make(source, dpi, quality)
        if data and len(data) <= LIMIT:
            target.write_bytes(data)
            print(f"Done: {target.relative_to(ROOT)} is {len(data) / 1048576:.1f} MB.")
            return
    sys.exit("This scan has too many pages for one file. Split it into two parts.")


if __name__ == "__main__":
    main()
