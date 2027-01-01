"""Import the reviewed static output of a private project into the public hub."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil

import render as R

ROOT = Path(__file__).resolve().parent
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
CHUNK = re.compile(r"""[/"']([A-Za-z0-9_$.-]+-[A-Za-z0-9_-]{8}\.(?:js|css))["']""")
SHOT = re.compile(r'(?:src|href)="(shots/[a-zA-Z0-9_-]+\.png)"')


def collect(site: Path, project: dict) -> dict[str, bytes]:
    """Follow demo chunk references and screenshot paths, never copy an entire tree."""
    files = {}
    slug = project["slug"]
    if not SLUG.fullmatch(slug) or R.source_is_public(project):
        raise R.PageError("Expected a private showcase slug")
    repo = project.get("repo", f"{R.OWNER}/{slug}")
    pending = ["index.html", "logo.svg", "favicon.svg", "styles.css", "lang.js",
               "app.js", "demo/index.html"]
    while pending:
        name = pending.pop()
        if name in files:
            continue
        path = site / name
        if site.is_symlink() or path.resolve() != site.resolve() / name or not path.is_file():
            raise R.PageError(f"Missing or linked showcase asset: {name}")
        data = files[name] = path.read_bytes()
        if name.endswith(".png"):
            if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                raise R.PageError(f"Expected a PNG: {name}")
            continue
        text = data.decode()
        if (f"github.com/{repo}".lower() in text.lower() or "sourceMappingURL=" in text
                or "-----BEGIN PRIVATE KEY" in text):
            raise R.PageError(f"Unpublishable reference in {name}")
        if name == "index.html":
            if ('"codeRepository"' in text or "Private source" not in text
                    or f"/{slug}/" not in text or 'href="./demo/"' not in text):
                raise R.PageError("Re-render the public introduction with private source visibility")
            pending.extend(SHOT.findall(text))
            if 'src="flow.js"' in text:
                pending.extend(["flow.js", "flow.css"])
        elif name.startswith("demo/"):
            if name == "demo/index.html" and not (
                    "connect-src 'none'" in text and "form-action 'none'" in text
                    and CHUNK.search(text)):
                raise R.PageError("Expected an offline demo with a local entry point")
            pending.extend("demo/assets/" + item for item in CHUNK.findall(text))
    return files


def write(dest: Path, files: dict[str, bytes]) -> None:
    if dest.is_symlink() or dest.parent.is_symlink():
        raise R.PageError("Refusing to overwrite a symlink")
    if dest.is_dir():
        shutil.rmtree(dest)
    for name, content in files.items():
        path = dest / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(content)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    site = args.project / "site"
    page = json.loads((site / "page.json").read_text())
    hub = json.loads((ROOT.parent / "hub.json").read_text())
    entry = next((p for group in hub["groups"] for p in group["projects"]
                  if p.get("hosted") and p["slug"] == page["slug"]), None)
    if (not entry or R.source_is_public(page)
            or page["repo"] != entry.get("repo", f"{R.OWNER}/{entry['slug']}")):
        parser.error("No matching private hosted project in hub.json")
    files = collect(site, entry)
    output = ROOT / "showcases" / entry["slug"]
    write(output, files)
    print(f"Prepared {len(files)} static files in {output}. Review the diff before publishing.")


if __name__ == "__main__":
    main()
