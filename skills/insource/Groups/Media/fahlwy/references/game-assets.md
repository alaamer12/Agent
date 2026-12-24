# Game & 3D asset sources

Depth reference for the `3d-texture`, `3d-model`, `game-audio`, and
`game-component` categories. Every pattern below was byte-proven
(2026-12-17 sweep, 22/22 downloads deep-validated — ffprobe durations,
GLB mesh counts, ZIP namelists — files kept under `%TEMP%\fahlwy-proof`).

## 3d-texture — PBR sets, HDRIs

- **Poly Haven** (`dl.polyhaven.org`, CC0) — the most predictable layout:
  - Maps: `/file/ph-assets/Textures/jpg/<res>/<id>/<id>_<channel>_<res>.jpg`
    — `<res>` is `1k|2k|4k`, channel is `diff|rough|disp|arm|ao`.
  - Normal/disp EXR maps: `/file/ph-assets/Textures/exr/<res>/<id>/<id>_nor_gl_<res>.exr`
    (EXR magic `76 2F 31 01`, not a JPEG — verify as `hdr`).
  - HDRIs: `/file/ph-assets/HDRIs/hdr/<res>/<id>_<res>.hdr` (Radiance,
    `#?RADIANCE`/`#?RGBE`); tonemapped JPG previews at
    `/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/<id>.jpg` — the space MUST
    stay `%20`, a literal space 404s.
- **ambientCG** (`ambientCG.com`, CC0) — one zip per material:
  `https://ambientCG.com/get?file=<ID>_<Res>-<FMT>.zip` → 302 → ZIP.
  `Res` = `1K|2K|4K`, `FMT` = `JPG|PNG|EXR`. v3 API at `/api/v3/assets?include=downloads`
  returns the same links with metadata. Verify as `archive` (PK zip).

## 3d-model — glTF/FBX/OBJ/STL

- **Poly Pizza** (`static.poly.pizza`, mixed per-model licence) —
  `https://static.poly.pizza/<uuid>.glb` works keyless once you have the
  uuid (site search or `api.poly.pizza/v1.1`, which needs `x-auth-token`).
  `<uuid>.zip` also resolves. ⚠ The CDN Cloudflare-challenges some
  datacenter IPs (403 HTML) — a browser-UA may not save it; treat as
  `degraded` for that host, not dead.
- **NASA-3D-Resources** (`raw.githubusercontent.com`, NASA media guidelines —
  NOT CC0) — GitHub mirror of the whole catalogue:
  `https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/3D%20Models/<path>.<ext>`
  `.glb`/`.fbx`/`.blend`/`.stl` all verified; enumerate paths via the git
  trees API (`257 glb + 342 stl` at sweep time).
- **KayKit** (`raw.githubusercontent.com`, CC0) — itch.io packs mirrored on
  GitHub: `KayKit-Game-Assets/KayKit-<Pack>/main/addons/<pack>/Assets/gltf/<name>.gltf.glb`
  (411 GLBs in Dungeon-Remastered alone); FBX variants under `Assets/fbx/`.
- **Kenney** (`kenney.nl`, CC0) — ⚠ no stable direct URL. Flow:
  1. `GET kenney.nl/assets/<slug>` → extract `data-download-id` (hex).
  2. `GET kenney.nl/download-link/<hexid>` **with Referer** → JSON `{url: signed}`.
  3. Fetch the signed URL before it expires. Verified end-to-end for `ui-pack`.
  Catalog row is `site-only`/`index-required` for exactly this reason.
- **Quaternius / generic itch.io packs** — `site-only` + `manual-download`:
  itch exposes `/packs/<slug>.html` pages, never a keyless file URL; the
  download is behind the claim flow. Do not invent `*.itch.zone` URLs.

## game-audio

- **Freesound previews** (`cdn.freesound.org`, per-sound licence, `mixed`) —
  KEYLESS previews, originals need OAuth2:
  `https://cdn.freesound.org/previews/<a>/<id>_<uid>-<lq|hq>.<mp3|ogg>`
  (`lq` ≈96 kbps, `hq` ≈192 kbps). Same path also answers on
  `freesound.org/data/previews/`. `<a>` is the id's first digits bucket.
- **incompetech** (`incompetech.com`, CC-BY 4.0 — credit required) —
  `https://incompetech.com/music/royalty-free/mp3-royaltyfree/<Name>.mp3`,
  full tracks (~5 MB, minutes long — great for game music beds).
- **OpenGameArt audio** (`opengameart.org`, per-asset) — file names live on
  `/content/<slug>` pages; direct files under `/sites/default/files/`
  (`.mp3`/`.ogg`/`.wav` verified). Licence is per-asset — read the page.

## game-component — sprites, icons, tiles, UI

- **game-icons.net** (`CC-BY 3.0`) — two proven routes:
  - CDN: `https://game-icons.net/icons/<fg>/<bg>/<dim>/1x1/<author>/<name>.<svg|png>`
    — fg/bg are 6-hex colours, `<dim>` a size bucket; `lorc/ace` proven in
    both svg and png.
  - GitHub mirror (cheaper for bulk):
    `https://raw.githubusercontent.com/game-icons/icons/master/<author>/<name>.svg`
- **OpenGameArt 2D** (`opengameart.org`, per-asset) — tilesets, sprite
  sheets, atlases as `.png` under `/sites/default/files/`; zip packs via the
  `opengameart-packs` row (LPC atlas, 8-Bit SFX library — 129 files — both
  verified).
- **Kenney 2D/UI packs** — same `site-only` download-link flow as above;
  the packs are CC0 and cover buttons, tiles, UI kits, audio.

## Cross-cutting gotchas

- **itch.io is not a direct-download host.** Quaternius, KayKit originals,
  and most itch asset pages only expose the claim flow — always look for a
  GitHub mirror first (KayKit has one; Quaternius content is largely
  repackaged elsewhere).
- **Binary kinds verify on magic, not Content-Type.** GLB starts `glTF`,
  FBX `Kaydara FBX Bin`, EXR `76 2F 31 01`, Radiance `#?RADIANCE`, ZIP `PK`.
  Hosts happily serve `application/octet-stream` or wrong vendor types —
  `verify_sources.py model3d|hdr|archive` already encodes this.
- **"Deep verify" beats header checks for game assets.** A GLB with zero
  meshes or a 3-second "music" file passes magic sniffing but is useless —
  when a source will feed a real build, download it and check structure
  (mesh count, duration, zip namelist) before stamping `verified`.
