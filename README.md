# pidreams.xyz

The PiDreams site. Static HTML, served by GitHub Pages from this branch.

```
index.html              the studio: hero, what we make, projects, people, support
pifleet/index.html      PiFleet: hero panel, docs, install, agents, commands, specs
pifleet/demo/index.html the dashboard on sample data (filter, command sheet)
assets/site.css         the whole theme: type, hairlines, cards, wave dividers
assets/fonts/           Bricolage Grotesque, Cormorant Garamond, Poppins (self-hosted)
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

Three faces, all OFL and all self-hosted as latin-subset `woff2` in
`assets/fonts/` — nothing is fetched from Google at runtime:

- **Bricolage Grotesque 700** — display headings (`.display`, `.prose h2`)
- **Cormorant Garamond** — serif italic accents and the wordmark
- **Poppins 400/500** — body text

The earlier build used PolySans Bulky; that is a paid typeface by Gradient whose
free downloads are personal-use trials that forbid redistribution, so it was
replaced.
