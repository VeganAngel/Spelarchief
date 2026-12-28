"""Builds the website from the files in games/ and pages/.

    python build.py           build the site into the folder site/
    python build.py --serve   build it and open it on http://localhost:8000
"""
import datetime as dt
import functools
import http.server
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site"
MAX_FILE = 25 * 1024 * 1024  # Cloudflare Pages refuses larger files
MONTHS = ("januari februari maart april mei juni juli augustus "
          "september oktober november december").split()
SECTIONS = {
    "videobank": {"name": "Videobank", "part": "video", "thing": "video"},
    "archief": {"name": "Archief", "part": "archive", "thing": "scan"},
}
problems = []


# ---------- small helpers ----------

def slugify(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def sort_key(text):
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def nl_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def to_html(text):
    return Markup(markdown.markdown(str(text or ""), extensions=["nl2br", "sane_lists"]))


def read_date(value, where):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except ValueError:
        problems.append(f"{where}: the date is missing or not written as 2026-12-31.")
        return dt.date.today()


def youtube_id(link, where):
    link = str(link or "").strip()
    if not link:
        return ""
    if re.fullmatch(r"[\w-]{11}", link):
        return link
    url = urlparse(link if "://" in link else "https://" + link)
    parts = [p for p in url.path.split("/") if p]
    found = parse_qs(url.query).get("v", [""])[0]
    if not found and parts:
        found = parts[-1]
    if re.fullmatch(r"[\w-]{11}", found):
        return found
    problems.append(f"{where}: I can't read the YouTube link '{link}'.")
    return ""


def vimeo_embed(link, where):
    """Returns the player address for a Vimeo link, or '' when there is none."""
    link = str(link or "").strip()
    if not link:
        return ""
    found = re.search(r"(?:^|/)(\d{6,})(?:/([0-9a-f]+))?", link)
    if not found:
        problems.append(f"{where}: I can't read the Vimeo link '{link}'.")
        return ""
    extra = f"&h={found[2]}" if found[2] else ""
    return f"https://player.vimeo.com/video/{found[1]}?dnt=1&autoplay=1{extra}"


def local_file(path, where):
    """Turns /files/pdf/x.pdf into a file on disk and checks that it is there."""
    file = ROOT / str(path).lstrip("/")
    if not file.is_file():
        problems.append(f"{where}: the file {path} does not exist.")
        return None
    return file


# ---------- reading the games ----------

def render_preview(pdf, target):
    """Saves the first page of a PDF as a picture. Returns the number of pages."""
    import pypdfium2
    doc = pypdfium2.PdfDocument(pdf)
    page = doc[0]
    image = page.render(scale=900 / page.get_width()).to_pil().convert("RGB")
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, quality=82)
    size = image.size
    count = len(doc)
    doc.close()
    return count, size


def load_game(file):
    where = file.name
    data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    if data.get("draft"):
        return None
    for field in ("title", "category"):
        if not data.get(field):
            problems.append(f"{where}: '{field}' is not filled in.")
            return None
    game = {k: data.get(k) for k in ("title", "category", "year", "publisher", "intro")}
    game["title"] = str(game["title"]).strip()
    game["slug"] = slugify(file.stem)
    first = sort_key(game["title"])[:1].upper()
    game["letter"] = first if first.isalpha() else "0-9"

    video = data.get("video") or {}
    if video.get("youtube") or video.get("vimeo"):
        yt = youtube_id(video.get("youtube"), where)
        vm = vimeo_embed(video.get("vimeo"), where)
        thumb = video.get("thumbnail")
        if thumb:
            local_file(thumb, where)
        elif yt:
            thumb = f"https://i.ytimg.com/vi/{yt}/hqdefault.jpg"
        link = str(video.get("vimeo") or "").strip()
        game["video"] = {
            "date": read_date(video.get("date"), where + " (video)"),
            "url": f"/videobank/{game['slug']}/",
            # YouTube is the default player. Vimeo is only used when there is no YouTube link.
            "embed": f"https://www.youtube-nocookie.com/embed/{yt}?autoplay=1&rel=0" if yt else vm,
            "youtube": f"https://www.youtube.com/watch?v={yt}" if yt else "",
            "vimeo": link if not link or "://" in link else "https://" + link,
            "thumbnail": thumb,
            "summary": video.get("summary") or "",
            "transcript": video.get("transcript") or "",
        }

    archive = data.get("archive") or {}
    if archive.get("pdf"):
        pdf = local_file(archive["pdf"], where)
        if pdf:
            size = pdf.stat().st_size
            if size > MAX_FILE:
                problems.append(f"{where}: {pdf.name} is {size / 1048576:.0f} MB. The limit is 25 MB, "
                                f"so make it smaller with tools/shrink_pdf.py.")
            preview = f"/previews/{game['slug']}.jpg"
            count, dims = render_preview(pdf, OUT / preview.lstrip("/"))
            mb = size / 1048576
            game["archive"] = {
                "date": read_date(archive.get("date"), where + " (archive)"),
                "url": f"/archief/{game['slug']}/",
                "pdf": "/files/pdf/" + pdf.name,
                "filename": pdf.name,
                "size": f"{mb:.1f} MB".replace(".", ",") if mb >= 1 else f"{max(1, round(size / 1024))} kB",
                "pages": count,
                "preview": preview,
                "dims": dims,
                "summary": archive.get("summary") or "",
                "history": archive.get("history") or "",
                "transcript": archive.get("transcript") or "",
            }
    return game


# ---------- writing the site ----------

def build():
    problems.clear()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "static", OUT / "static")
    shutil.copytree(ROOT / "files", OUT / "files")

    settings = yaml.safe_load((ROOT / "settings.yml").read_text(encoding="utf-8"))
    games = [g for f in sorted((ROOT / "games").glob("*.yml")) if (g := load_game(f))]
    games.sort(key=lambda g: sort_key(g["title"]))

    def newest(part):
        return sorted((g for g in games if part in g), key=lambda g: g[part]["date"], reverse=True)

    videos, scans = newest("video"), newest("archive")
    recent = [dict(kind="video", game=g, **g["video"]) for g in videos]
    recent += [dict(kind="archive", game=g, **g["archive"]) for g in scans]
    recent.sort(key=lambda r: r["date"], reverse=True)

    env = Environment(loader=FileSystemLoader(ROOT / "templates"),
                      autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    env.filters.update(nl_date=nl_date, md=to_html, slug=slugify)
    env.globals.update(site=settings, recent=recent[:5], this_year=dt.date.today().year,
                       menu=[("Home", "/"), ("Nieuws", "/nieuws/"), ("Videobank", "/videobank/"),
                             ("Archief", "/archief/"), ("Over", "/over/"), ("Contact", "/contact/"),
                             ("Changelog", "/changelog/")])

    def write(url, template, **values):
        target = OUT / url.lstrip("/")
        if not target.suffix:
            target = target / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(env.get_template(template).render(url=url, **values), encoding="utf-8")

    def text(name):
        return to_html((ROOT / "pages" / f"{name}.md").read_text(encoding="utf-8"))

    write("/", "home.html", text=text("home"), video=videos[:1], scan=scans[:1])
    write("/nieuws/", "nieuws.html", title="Nieuws", videos=videos[:5], scans=scans[:5])
    write("/over/", "tekst.html", title="Over", text=text("over"))
    write("/changelog/", "tekst.html", title="Changelog", text=text("changelog"))
    write("/contact/", "contact.html", title="Contact", text=text("contact"))
    write("/zoeken/", "zoeken.html", title="Zoeken")
    write("/404.html", "404.html", title="Pagina niet gevonden")

    for key, sec in SECTIONS.items():
        part = sec["part"]
        here = [g for g in games if part in g]
        letters = [*"ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0-9"]
        used = {g["letter"] for g in here}
        cats = sorted({g["category"] for g in here}, key=sort_key)
        shared = dict(key=key, sec=sec, letters=letters, used=used, cats=cats, part=part,
                      counts={c: sum(g["category"] == c for g in here) for c in cats})
        write(f"/{key}/", "index.html", title=sec["name"], games=newest(part), **shared)
        for letter in used:
            write(f"/{key}/letter/{letter.lower()}/", "lijst.html", title=f"{sec['name']}: {letter}",
                  games=[g for g in here if g["letter"] == letter], current=letter, **shared)
        for cat in cats:
            write(f"/{key}/categorie/{slugify(cat)}/", "lijst.html", title=f"{sec['name']}: {cat}",
                  games=[g for g in here if g["category"] == cat], current=cat, **shared)
        for g in here:
            write(g[part]["url"], f"{part}.html", title=g["title"], game=g)

    index = []
    for g in games:
        words = [g["title"], g["category"], g["year"], g["publisher"], g["intro"]]
        for part in ("video", "archive"):
            if part in g:
                words += [g[part]["summary"], g[part]["transcript"], g[part].get("history")]
        index.append({"title": g["title"], "category": g["category"],
                      "video": g.get("video", {}).get("url", ""),
                      "archive": g.get("archive", {}).get("url", ""),
                      "text": re.sub(r"[#*\s]+", " ", " ".join(str(w) for w in words if w))})
    (OUT / "zoekindex.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")

    if problems:
        print("\nThe site was NOT published. Please fix this first:")
        for p in problems:
            print("  -", p)
        return False
    print(f"Done: {len(games)} games, {len(videos)} videos, {len(scans)} scans.")
    return True


if __name__ == "__main__":
    ok = build()
    if "--serve" in sys.argv:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        print("Open http://localhost:8000 (stop with Ctrl+C)")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()
    sys.exit(0 if ok else 1)
