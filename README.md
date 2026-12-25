# Angel's Spelarchief

A Python script (`build.py`) which turns the files in `games/` and `pages/` into the website https://www.spelarchief.nl/

## Adding a game

Simplified way to add a game using PagesCMS linked with Github.
1. Go to app.pagescms.org
2. Login and link with GitHub
3. Press **Games > Add an entry**
4. Fill in the form and save. The site itself updates in a minute or two.

- Paste the normal YouTube and Vimeo links. YouTube will become embedded, Vimeo becomes a link.
- If you don't have a scan or video you can keep either empty.
- For a scan with multiple pages, start the transcript of each page with `### Pagina 1`, `###Pagina 2` etc.
- **Draft** keeps the game off the website.
- Adding a game auto-updates game pages and links, Home, Nieuws, sidebar, A-Z, categories, search and the preview of the PDF.


## Scans

To have the games be accessible scans in **.pdf** form are added to the website.
1. The pages can be scanned at a chosen dpi, and keep that as a master copy. This master copy can be put in `originals/` for example.
2. If the page is above 24 MB you can shrink it using a python tool. Run `python tools/shrink_pdf.py originals/xxx.pdf`.
3. The website version appears in `files/pdf/`, upload that one.
4. If a large PDF fails to upload in Pages CMS, upload it on github.com instead: open `files/pdf`, then **Add file > Upload files**. After that you can pick it in the form.

## Changing things

| What | Where |
|---|---|
| Style: `speeltafel` or `mix` | `settings.yml` |
| Channel links, start year, form key | `settings.yml` |
| Colours and layout | `static/stijl.css` (colours are at the top) |
| Page structure | `templates/` |
| Categories | the `values` list in `.pages.yml` |
