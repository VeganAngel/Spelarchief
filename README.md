# Angel's Spelarchief

A Python script (`build.py`) turns the files in `games/` and `pages/` into the website.

## Adding a game

In Pages CMS: **Games > Add an entry**, fill in the form, save. The site updates itself a minute or two later.

- Paste the normal YouTube and Vimeo links. YouTube is the player; Vimeo becomes a link below it.
- No scan yet? Leave the archive part empty. No video yet? Leave the video part empty.
- For a scan with several pages, start each page of the transcript with `### Pagina 1`, `### Pagina 2` and so on.
- **Draft** keeps a game off the website.

These update by themselves: both game pages and the links between them, Home, Nieuws, the sidebar, A-Z, categories, search and the preview picture of the PDF.

## Scans

1. Scan at 600 dpi and keep that file as your master copy (for example in `originals/`, which is never uploaded).
2. Run `python tools/shrink_pdf.py originals/vogelkwartet.pdf`. A folder with one picture per page works too.
3. The website version, always under 24 MB, appears in `files/pdf/`. Upload that one.

If a large PDF fails to upload in Pages CMS, upload it on github.com instead: open `files/pdf`, then **Add file > Upload files**. After that you can pick it in the form.

## Trying it on your own computer

    pip install -r requirements.txt
    python build.py --serve

Open http://localhost:8000. If something is wrong with a game, the script says which file and what to fix.

## Putting it online (once)

1. **GitHub**: make a new repository and upload everything in this folder. Include `.pages.yml`, `.python-version` and `.gitignore`: some computers hide names that start with a dot.
2. **Cloudflare**: go to Workers & Pages, create a **Pages** project and connect the repository.
   - Build command: `pip install -r requirements.txt && python build.py`
   - Build output directory: `site`
3. **Your domain**: in the Pages project, open **Custom domains** and add it.
4. **Pages CMS**: sign in at app.pagescms.org with GitHub and open the repository.
5. **Contact form**: get a free key at web3forms.com with your email address, and put it in `settings.yml` after `web3forms_key:`.

If a build fails, Cloudflare keeps the last working version online. The build log lists what to fix.

## Changing things

| What | Where |
|---|---|
| Style: `speeltafel` or `mix` | `settings.yml` |
| Channel links, start year, form key | `settings.yml` |
| Colours and layout | `static/stijl.css` (colours are at the top) |
| Page structure | `templates/` |
| Categories | the `values` list in `.pages.yml` |

## Before you go live

Delete the six sample games in `games/`, with their files in `files/images/` and `files/pdf/`. Rewrite the texts in `pages/`.

Fonts: TeX Gyre Bonum (GUST Font License) and OpenDyslexic (SIL Open Font License). Both may be used on websites.

OpenDyslexic loads from jsDelivr, a free font host, and only when a visitor turns on the toggle. To host it yourself, download the two `.woff2` files from the addresses at the top of `static/stijl.css`, put them in `static/fonts/` and change those addresses to `fonts/<file name>`.
