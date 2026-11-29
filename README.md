# PiDreams website

The static site for **pidreams.xyz** and the PiFleet docs. Plain HTML, one stylesheet, no
build step, no dependencies.

```
index.html            PiDreams studio: what we build, people, elsewhere, support
pifleet/index.html    PiFleet documentation: what it is, install, hosts, agents, security
pifleet/demo/         the dashboard with sample hosts (static, nothing runs)
assets/site.css       the whole theme
404.html              not found
CNAME                 pidreams.xyz
```

`pifleet.pidreams.xyz` is meant to land on `pidreams.xyz/pifleet/`. GitHub Pages gives a
repository one custom domain, so that subdomain needs either a Cloudflare redirect rule
(`pifleet.pidreams.xyz/*` → `https://pidreams.xyz/pifleet/$1`) or a second repository with
its own Pages site.

## Publishing

Settings → Pages → Source: **Deploy from a branch**, branch `main`, folder `/ (root)`.
The domain `pidreams.xyz` is already in `CNAME`; add the DNS records at your provider:

| Type | Name | Value |
| --- | --- | --- |
| A | `@` | `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` |
| CNAME | `www` | `pidreams.github.io` |

Then tick **Enforce HTTPS** once the certificate is ready.

Links are relative, so the site also works at `https://pidreams.github.io/pidreams/`
before the domain is live.

## Look and feel

Palette, type and components come from the PiFleet app: paper `#f4f3ee`, ink `#17160f`,
hairlines, one burnt-orange accent `#a83a15`, serif headings, monospace only for data and
code. Everything is a CSS variable at the top of `assets/site.css` — change those and the
whole site follows.

Pages are plain text with a contents column, tables and code blocks: no cards, no hero
image, no JavaScript on the docs page.

## Editing

There is no templating. Open the file for the page and edit the markup; the words on the
page are the words in the file.

```bash
cd pidreams
python3 -m http.server 8090
# http://127.0.0.1:8090/           studio
# http://127.0.0.1:8090/pifleet/   docs
```
