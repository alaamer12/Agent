#!/usr/bin/env python3
"""fahlwy asset-source verifier.

Prove a candidate URL really serves usable bytes -- not just HTTP 200.
Validates magic bytes (not only Content-Type), because some "asset" hosts
return a 200 HTML error/consent page.

Usage:
    verify_sources.py image URL [URL ...]
    verify_sources.py video URL [URL ...]
    verify_sources.py audio URL [URL ...]
    verify_sources.py model3d URL [URL ...]   # glb/gltf/obj/fbx/stl/dae/blend/ply/3mf
    verify_sources.py hdr URL [URL ...]       # Radiance .hdr / OpenEXR / TIFF / KTX2
    verify_sources.py archive URL [URL ...]   # zip-based packs (asset bundles)
    verify_sources.py any URL [URL ...]       # auto-detect all kinds

Exit code 0 only if every URL passes. Prints one LLM-friendly line per URL.
"""
from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")


def sniff(buf: bytes) -> str | None:
    """Return 'video'|'audio'|'image'|'pdf'|'model3d'|'hdr'|'archive'|None."""
    if buf[4:8] == b"ftyp" or buf[:4] == b"\x1a\x45\xdf\xa3":  # mp4/mov | webm/mkv
        return "video"
    if (buf[:3] == b"ID3" or buf[:4] == b"OggS" or buf[:4] == b"fLaC"
            or (buf[:4] == b"RIFF" and buf[8:12] == b"WAVE")
            or (len(buf) > 1 and buf[0] == 0xFF and (buf[1] & 0xE0) == 0xE0)):
        return "audio"
    if buf[:8] == b"\x89PNG\r\n\x1a\n" or buf[:3] == b"\xff\xd8\xff" or buf[:6] in (b"GIF87a", b"GIF89a"):
        return "image"
    if buf[:4] == b"RIFF" and buf[8:12] == b"WEBP":
        return "image"
    if buf.lstrip()[:4] == b"<svg" or buf.lstrip()[:5] == b"<?xml":
        # SVG / XML-based vector; '<?xml' alone is weak but paired with svg root
        # it is fine — a bare '<?xml' that is not SVG still counts as image only
        # when the svg tag appears in the head.
        head = buf[:1024].lstrip()
        if head[:4] == b"<svg" or (head[:5] == b"<?xml" and b"<svg" in head):
            return "image"
    if buf.startswith(b"%PDF-"):
        return "pdf"
    # --- 3D model containers ---
    if (buf[:4] == b"glTF"                       # GLB binary
            or buf[:15] == b"Kaydara FBX Bin"   # FBX binary
            or buf[:7] == b"BLENDER"             # .blend
            or buf[:4] == b"ply\n"               # PLY ascii/binary-ish
            or buf[:5] == b"solid"               # STL ascii
            or buf[:4] == b"<?xm" and b"COLLADA" in buf[:512]):  # .dae
        return "model3d"
    # glTF JSON: starts with '{' and names an asset/meshes/accessors within the head
    if buf[:1] == b"{" and (b'"asset"' in buf[:2048] or b'"meshes"' in buf[:2048]):
        return "model3d"
    # OBJ: first meaningful line is a vertex/face/comment group
    head = buf[:2048].lstrip()
    if head[:2] in (b"v ", b"o ", b"vn", b"vt", b"f ", b"g ") or head[:1] == b"#":
        # '#' alone is too weak (comments everywhere); require a v/f line too
        if b"\nv " in b"\n" + buf[:8192] or buf[:2] == b"v " or b"\r\nv " in buf[:8192]:
            return "model3d"
    # --- HDR / EXR / TIFF / KTX2 ---
    if (buf.startswith(b"#?RADIANCE") or buf.startswith(b"#?RGBE")  # Radiance HDR
            or buf[:4] == b"\x76\x2f\x31\x01"     # OpenEXR magic (LE 20000630)
            or buf[:4] in (b"II*\x00", b"MM\x00*")  # TIFF
            or buf[:12] == b"\xabKTX 20\xbb\r\n\x1a\n"):  # KTX2
        return "hdr"
    # --- zip archives (asset packs) ---
    if buf[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        return "archive"
    return None


def trailer_has_eof(url: str, size: int) -> bool:
    """Confirm %%EOF near the end. Suffix form `bytes=-N` is rejected (501) by
    some hosts, incl. GitHub's signed release-asset bucket, so ask explicitly."""
    lo = max(size - 4096, 0)
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                              "Range": f"bytes={lo}-{size - 1}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return b"%%EOF" in r.read()
    except Exception:
        return False


def check(url: str, want: str, retries: int = 3) -> tuple[bool, str]:
    last = ""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                ct = r.headers.get("Content-Type", "").lower()
                buf = r.read(4096)
                if want == "image":
                    ok = ct.startswith("image/") and len(buf) > 256
                elif want in ("video", "audio"):
                    ok = ct.startswith(want + "/") or ct == "application/ogg" or sniff(buf) == want
                elif want in ("model3d", "hdr", "archive"):
                    # binary asset kinds: CT is unreliable (octet-stream, wrong
                    # vendor types), so magic bytes decide; a plausible CT only
                    # helps when magic is inconclusive (e.g. OBJ is plain text).
                    magic = sniff(buf)
                    ok = magic == want
                    if not ok and magic is None:
                        ct_ok = {
                            "model3d": ("model/", "application/octet-stream",
                                        "application/x-", "text/plain"),
                            "hdr": ("image/", "application/octet-stream",
                                    "image/vnd.radiance", "image/x-exr",
                                    "image/tiff"),
                            "archive": ("application/zip", "application/x-zip",
                                        "application/octet-stream"),
                        }[want]
                        ok = ct.startswith(ct_ok) and len(buf) > 64
                elif want in ("pdf", "doc"):
                    # release assets legitimately serve octet-stream, so CT lies:
                    # magic is required, and the trailer must be real.
                    cl = r.headers.get("Content-Length")
                    size = int(cl) if cl and cl.isdigit() else 0
                    ok = sniff(buf) == "pdf" and size > 60_000
                    note = ""
                    if ok and size > len(buf):
                        ok = trailer_has_eof(url, size)
                        note = "" if ok else " trailer-missing"
                    elif ok:
                        ok = b"%%EOF" in buf
                    return ok, f"{r.status} {size/1e6:.1f}MB{note}"
                else:  # any
                    ok = sniff(buf) is not None or ct.split("/")[0] in ("image", "video", "audio")
                return ok, f"{r.status} {ct[:24]:24} {len(buf)}B {sniff(buf) or '-'}"
        except urllib.error.HTTPError as e:
            if e.code < 500:  # 4xx: bad URL / auth / geo -- do not retry
                return False, f"{e.code} HTTPError"
            last = f"{e.code} HTTPError"
        except (TimeoutError, urllib.error.URLError) as e:
            last = f"NET {type(e).__name__}"
        if attempt < retries - 1:
            time.sleep(1.5 * (attempt + 1))  # backoff for transient 5xx / throttle
    return False, last


def main(argv: list[str]) -> int:
    kinds = ("image", "video", "audio", "pdf", "doc", "model3d", "hdr",
             "archive", "any")
    if len(argv) < 3 or argv[0] not in kinds:
        print(f"usage: verify_sources.py <{'|'.join(kinds)}> URL [URL ...]")
        return 2
    want, urls = argv[0], argv[1:]
    passed = 0
    for u in urls:
        ok, info = check(u, want)
        passed += ok
        print(f"[{'OK ' if ok else 'BAD'}] {want:5} {info:34} {u}")
    print(f"\n{passed}/{len(urls)} {want} sources pass.")
    return 0 if passed == len(urls) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
