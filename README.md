# PiDreams website

The static site behind **pifleet.pidreams.xyz**: the PiFleet product page, a demo of the
dashboard, and the PiDreams studio page. Plain HTML and one stylesheet — no build step, no
dependencies, no JavaScript framework.

```
index.html          PiFleet landing: what it is, how it works, install steps, specs
demo/index.html     static demo of the dashboard (sample data, nothing runs)
studio/index.html   PiDreams studio: projects, team, activity, donate
assets/site.css     the whole theme
404.html            not-found page
CNAME               pifleet.pidreams.xyz
```

## Look and feel

The palette, type and components are lifted from the PiFleet app itself, so the site and
the product match: paper `#f3f2ec`, ink `#16150f`, hairlines, one burnt-orange accent
`#b03a15`, serif headings, and monospace for anything numeric or labelled. All of it lives
in `assets/site.css` as CSS variables at the top of the file — change those and the whole
site follows.

System fonts only (system-ui, Georgia, ui-monospace), so there is nothing to download and
the pages stay under 30 KB each.

## Publishing (GitHub Pages)

Settings → Pages → Source: **Deploy from a branch**, branch `main`, folder `/ (root)`.
Custom domain: `pifleet.pidreams.xyz`, then tick **Enforce HTTPS** once the certificate is
ready.

DNS at your provider:

| Type | Name | Value |
| --- | --- | --- |
| CNAME | `pifleet` | `pidreams.github.io` |

The site uses relative links, so it also works at `https://pidreams.github.io/pidreams/`
before the domain is pointed (only `404.html` uses root-absolute paths, and it is only
reached once the custom domain is live).

## Editing

Open `index.html` and edit the markup — there is no templating. The install steps, prices,
host names in the demo and team names are all literal text; search for the string you see
on the page.

To preview locally:

```bash
cd pidreams
python3 -m http.server 8090
# http://127.0.0.1:8090/
```
