#!/usr/bin/env python3
"""Baseline environment audit for any language or stack.

This is a heuristic map of the problem, not the enforcement gate. It scans common source and
configuration files, groups hits by category, and writes a report you can compare against the real
gate's baseline. Extend the tables below for a stack it does not know yet.

Usage:
  python audit_env.py <repo-root> [--domains a.com b.com] [--emails x@a.com] [--app-ids com.a.app]
                      [--ports 3000 4000 5173] [--ext .ex .exs] [--out report.md] [--json]

Examples:
  python audit_env.py . --domains example.com --emails support@example.com
  python audit_env.py . --ext .kt .kts --ports 4200 8080

Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict

SKIP_DIRS = {
    "node_modules", ".git", "dist", "build", "out", "target", "bin", "obj", "vendor",
    ".next", ".nuxt", ".output", ".turbo", "coverage", ".venv", "venv", "__pycache__",
    "android", "ios", ".gradle", "Pods", "DerivedData", ".dart_tool", ".idea", ".vscode",
    "tmp", "temp", "logs",
}
EXTS = {
    # web / JS / TS
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro",
    # data / config
    ".json", ".json5", ".toml", ".yaml", ".yml", ".xml", ".properties", ".conf", ".ini",
    # docs / templates
    ".md", ".html", ".cshtml", ".razor",
    # backend languages
    ".py", ".go", ".rs", ".java", ".kt", ".kts", ".cs", ".fs", ".rb", ".php", ".swift",
    ".dart", ".c", ".h", ".cpp", ".hpp", ".scala", ".ex", ".exs", ".erl", ".clj",
    # build / infra
    ".gradle", ".tf", ".hcl", ".dockerfile", ".sh", ".ps1", ".bat",
}
SKIP_FILES = {
    "package-lock.json", "bun.lock", "bun.lockb", "yarn.lock", "pnpm-lock.yaml",
    "Cargo.lock", "go.sum", "poetry.lock", "Pipfile.lock", "composer.lock", "Gemfile.lock",
    "packages.lock.json", "gradle.lockfile",
}
SPECIAL_FILES = {
    "Dockerfile", "Makefile", "Procfile", "Vagrantfile", "Cargo.toml", "go.mod", "go.work",
    "pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts",
    "appsettings.json", "appsettings.Development.json", "appsettings.Staging.json",
    "application.yml", "application.yaml", "application.properties", "application-dev.yml",
    "application-staging.yml", "application-prod.yml", "pubspec.yaml", "wrangler.toml",
    "serverless.yml", "serverless.yaml", "vercel.json", "netlify.toml", "fly.toml",
    "render.yaml", "tauri.conf.json", "electron-builder.yml", "electron-builder.yaml",
    ".envrc", "requirements.txt", "pyproject.toml", "setup.cfg", "tox.ini",
}
MAX_BYTES = 1_000_000

SURFACE_HINTS = [
    ("nuxt.config", "SSR app (Nuxt)"),
    ("next.config", "SSR app (Next)"),
    ("svelte.config", "SSR/static app (SvelteKit)"),
    ("astro.config", "SSR/static app (Astro)"),
    ("angular.json", "browser app (Angular)"),
    ("vite.config", "browser app (Vite)"),
    ("webpack.config", "browser app (webpack)"),
    ("capacitor.config", "mobile shell (Capacitor)"),
    ("app.json", "mobile app (Expo/React Native)"),
    ("pubspec.yaml", "mobile/desktop app (Flutter)"),
    ("tauri.conf", "desktop shell (Tauri)"),
    ("electron-builder", "desktop shell (Electron)"),
    ("wrangler.toml", "edge (Cloudflare Worker)"),
    ("serverless.", "serverless/FaaS"),
    ("vercel.json", "hosting (Vercel)"),
    ("netlify.toml", "hosting (Netlify)"),
    ("fly.toml", "hosting (Fly.io)"),
    ("turbo.json", "orchestrator (Turbo)"),
    ("nx.json", "orchestrator (Nx)"),
    ("bazel", "orchestrator (Bazel)"),
    ("pom.xml", "JVM build (Maven)"),
    ("build.gradle", "JVM/Android build (Gradle)"),
    ("manage.py", "Python app (Django)"),
    ("settings.py", "Python app settings"),
    ("pyproject.toml", "Python project"),
    ("go.mod", "Go module"),
    ("Cargo.toml", "Rust crate"),
    ("appsettings.json", ".NET app settings"),
    ("docker-compose", "containers"),
    ("Dockerfile", "containers"),
    ("Program.cs", ".NET app"),
    ("Startup.cs", ".NET app"),
]

ENV_ACCESS = [
    ("process.env", re.compile(r"\bprocess\.env\b")),
    ("import.meta.env", re.compile(r"\bimport\.meta\.env\b")),
    ("dynamic import.meta access", re.compile(r"Reflect\.get\(\s*import\.meta|import\.meta\.env\s*\?*\.?\[")),
    ("Bun.env", re.compile(r"\bBun\.env\b")),
    ("Deno.env", re.compile(r"\bDeno\.env\b")),
    ("useRuntimeConfig", re.compile(r"\buseRuntimeConfig\s*\(")),
    ("python os.environ", re.compile(r"\bos\.environ\b|\bos\.environ\.get\s*\(")),
    ("python os.getenv", re.compile(r"\bos\.getenv\s*\(")),
    ("go os.Getenv/LookupEnv", re.compile(r"\bos\.(?:Getenv|LookupEnv|Environ)\b")),
    ("jvm System.getenv/getProperty", re.compile(r"\bSystem\.(?:getenv|getProperty)\b")),
    (".NET Environment.GetEnvironmentVariable", re.compile(r"\bEnvironment\.GetEnvironmentVariable\b")),
    (".NET IConfiguration", re.compile(r"\bIConfiguration\b|\bConfigurationManager\b")),
    ("rust env::var", re.compile(r"\benv::(?:var|var_os)\b|\boption_env!\b|\benv!\b")),
    ("ruby ENV", re.compile(r"\bENV(?:\[|\.fetch\b)")),
    ("php getenv/superglobals", re.compile(r"(?<![\w.])getenv\s*\(|\$_ENV\b|\$_SERVER\b")),
    ("swift/dart platform environment", re.compile(r"ProcessInfo\.processInfo\.environment|\bPlatform\.environment\b|\bString\.fromEnvironment\b")),
    ("dotenv/import", re.compile(
        r"""from\s+["']dotenv|require\(\s*["']dotenv|python-dotenv|from\s+dotenv\s+import|"""
        r"""godotenv|dotenv-java|DotNetEnv|dotenvy|dotenv::|dotenv\."""
    )),
    ("defensive process check", re.compile(r"globalThis\.process|typeof\s+process\b")),
]
MODE_VARS = re.compile(
    r"\b(?:NODE_ENV|APP_ENV|APP_MODE|APP_ENVIRONMENT|RAILS_ENV|RACK_ENV|FLASK_ENV|"
    r"ASPNETCORE_ENVIRONMENT|DOTNET_ENVIRONMENT|SPRING_PROFILES_ACTIVE|DEPLOY_ENV|ENVIRONMENT_NAME)\b"
)
LOOPBACK = re.compile(r"127\.0\.0\.1|\blocalhost\b|\[::1\]|0\.0\.0\.0")
RISKY_HOOKS = re.compile(
    r"dev[-_]?login|dev[-_]?mode|test[-_]?outbox|__[A-Z_]*TEST[A-Z_]*__|"
    r"test[-_]?google[-_]?id[-_]?token|fixture|purge[-_]?cache|seed[-_]?data|"
    r"mock[-_]?upstream|ab[-_]?bell|snduk", re.I)
ENV_FILE_RE = re.compile(r"^\.env(\..+)?$")


def iter_files(root: str, extra_exts: set[str]):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn in SKIP_FILES:
                continue
            p = os.path.join(dp, fn)
            ext = os.path.splitext(fn)[1].lower()
            if ext in EXTS or ext in extra_exts or fn in SPECIAL_FILES or ENV_FILE_RE.match(fn) or fn.startswith(".env"):
                try:
                    if os.path.getsize(p) <= MAX_BYTES:
                        yield p
                except OSError:
                    pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--domains", nargs="*", default=[])
    ap.add_argument("--emails", nargs="*", default=[])
    ap.add_argument("--app-ids", nargs="*", default=[])
    ap.add_argument("--ports", nargs="*", default=["3000", "3001", "4200", "4000", "5000", "5173", "8000", "8080", "8090", "9000", "9229"])
    ap.add_argument("--ext", nargs="*", default=[], help="extra extensions to scan, e.g. .ex .exs")
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    root = os.path.abspath(a.root)
    extra_exts = {e if e.startswith(".") else "." + e for e in a.ext}
    literals = [re.escape(x) for x in (a.domains + a.emails + a.app_ids)]
    lit_re = re.compile("|".join(literals)) if literals else None
    port_re = re.compile(
        r"(?:localhost|127\.0\.0\.1|\[?::1\]?|0\.0\.0\.0|\b)\s*:("
        + "|".join(map(re.escape, a.ports))
        + r")\b"
    )

    hits = defaultdict(list)       # category -> [(rel, line, text, is_test)]
    surfaces = defaultdict(set)
    env_files, example_vars = [], defaultdict(set)
    files_scanned = 0
    by_extension = defaultdict(int)

    for p in iter_files(root, extra_exts):
        rel = os.path.relpath(p, root).replace("\\", "/")
        base = os.path.basename(p)
        files_scanned += 1
        by_extension[os.path.splitext(base)[1].lower() or base] += 1
        for needle, label in SURFACE_HINTS:
            if base.lower().startswith(needle.lower()) or needle.lower() in rel.lower():
                surfaces[label].add(os.path.dirname(rel) or ".")
        if ENV_FILE_RE.match(base) or base.startswith(".env"):
            env_files.append(rel)
            try:
                for line in open(p, encoding="utf-8", errors="ignore"):
                    m = re.match(r"\s*#?\s*([A-Z][A-Z0-9_]+)\s*=", line)
                    if m:
                        example_vars[rel].add(m.group(1))
            except OSError:
                pass
            continue
        is_test = (
            "/tests/" in f"/{rel}" or "/test/" in f"/{rel}" or "/__tests__/" in f"/{rel}"
            or "/fixtures/" in f"/{rel}" or ".test." in rel or ".spec." in rel
            or "_test." in rel or rel.endswith("Test.java") or rel.endswith("Tests.cs")
        )
        try:
            lines = open(p, encoding="utf-8", errors="ignore").read().splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            s = line.strip()
            for name, rx in ENV_ACCESS:
                if rx.search(line):
                    hits[f"env-access: {name}"].append((rel, i, s[:140], is_test))
            if MODE_VARS.search(line):
                hits["mode/toolchain flag"].append((rel, i, s[:140], is_test))
            if LOOPBACK.search(line) or port_re.search(line):
                hits["loopback/port literal"].append((rel, i, s[:140], is_test))
            if lit_re and lit_re.search(line):
                hits["business literal (domain/email/app id)"].append((rel, i, s[:140], is_test))
            if RISKY_HOOKS.search(line):
                hits["non-prod hook/route (verify guarded)"].append((rel, i, s[:140], is_test))

    # drift: vars present in some env files but not others
    all_vars = set().union(*example_vars.values()) if example_vars else set()
    drift = {f: sorted(all_vars - v) for f, v in example_vars.items() if len(example_vars) > 1}

    result = {
        "root": root,
        "files_scanned": files_scanned,
        "by_extension": dict(sorted(by_extension.items())),
        "surfaces": {k: sorted(v) for k, v in surfaces.items()},
        "env_files": sorted(env_files),
        "counts": {k: len(v) for k, v in hits.items()},
        "files_per_category": {k: len({h[0] for h in v}) for k, v in hits.items()},
        "hits": {k: v for k, v in hits.items()},
        "vars_missing_per_env_file": drift,
    }

    if a.json:
        out = json.dumps(result, indent=2)
    else:
        L = ["# Environment baseline audit", f"Root: `{root}`", f"Files scanned: {files_scanned}", ""]
        L.append("> Heuristic map only, not the enforcement gate. Extend `EXTS`, `ENV_ACCESS`, "
                 "`SURFACE_HINTS` and `RISKY_HOOKS` for this repo's stack.")
        L.append("")
        L.append("## Surfaces detected")
        for k, v in sorted(result["surfaces"].items()):
            L.append(f"- **{k}**: {', '.join(v)}")
        env_lines = [f"- {f}" for f in result["env_files"]] or ["- none"]
        L += ["", "## Env files", *env_lines, ""]
        L.append("## Counts (non-test hits / total)")
        for k, v in sorted(hits.items()):
            nt = sum(1 for h in v if not h[3])
            L.append(f"- {k}: {nt} / {len(v)} in {result['files_per_category'][k]} files")
        for k, v in sorted(hits.items()):
            L += ["", f"## {k}"]
            by = defaultdict(list)
            for rel, i, t, is_test in v:
                by[rel].append((i, t, is_test))
            for rel in sorted(by):
                L.append(f"- `{rel}`" + (" (test)" if by[rel][0][2] else ""))
                for i, t, _ in by[rel][:6]:
                    L.append(f"    - L{i}: `{t}`")
                if len(by[rel]) > 6:
                    L.append(f"    - ... +{len(by[rel]) - 6} more")
        if drift:
            L += ["", "## Variables missing per env template (drift hint)"]
            for f, miss in drift.items():
                if miss:
                    L.append(f"- `{f}` lacks: {', '.join(miss)}")
        out = "\n".join(L)

    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(out)
        print(f"wrote {a.out}")
        print("\n".join(f"{k}: {v}" for k, v in sorted(result["counts"].items())))
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
