# pidreams.xyz

The PiDreams site. Static HTML, served by GitHub Pages from this branch.

```
index.html              the studio: hero, what we make, projects, people, support
pifleet/index.html      PiFleet: hero panel, docs, install, agents, commands, specs
pifleet/demo/index.html the dashboard on sample data (filter, command sheet)
assets/site.css         the whole theme: type, hairlines, cards, wave dividers
assets/fonts/           Polysans, Cormorant Garamond, Poppins — self-hosted, no CDN
404.html                themed not-found page
CNAME                   pidreams.xyz
```

Nothing is built. Edit the HTML or the stylesheet and reload.

## Preview

```sh
python -m http.server 8090 --bind 127.0.0.1
# http://127.0.0.1:8090/
```

Links are root-absolute (`/assets/site.css`, `/pifleet/`), so serve from this
directory rather than opening the files directly.

## Fonts

PolysansBulky and PolysansSlimItalic are the display faces. Cormorant Garamond
(headline accents, wordmark) and Poppins (body) are the OFL fonts, downloaded as
latin-subset `woff2` into `assets/fonts/`; nothing is fetched from Google at
runtime.
