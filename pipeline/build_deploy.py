from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


def build_dist() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True, exist_ok=True)

    # Root hub HTML (index.html + library.html so both / and /library.html work seamlessly)
    for name in ("library.html", "index.html"):
        src = ROOT / name
        if src.exists():
            shutil.copy2(src, DIST / name)

    # Copy only web-served episode artifacts (ebook/** + comic_out/*_print.html + comic_out/panels/*)
    episodes_dir = ROOT / "episodes"
    copied_eps = 0
    for ep_dir in sorted(episodes_dir.iterdir()):
        if not ep_dir.is_dir():
            continue
        ebook_src = ep_dir / "ebook"
        if not (ebook_src / "index.html").exists():
            continue
        ep_dst = DIST / "episodes" / ep_dir.name
        shutil.copytree(ebook_src, ep_dst / "ebook")

        comic_src = ep_dir / "comic_out"
        if comic_src.exists():
            comic_dst = ep_dst / "comic_out"
            comic_dst.mkdir(parents=True, exist_ok=True)
            for print_html in comic_src.glob("*_print.html"):
                shutil.copy2(print_html, comic_dst / print_html.name)
            panels_src = comic_src / "panels"
            if panels_src.exists():
                shutil.copytree(panels_src, comic_dst / "panels")
        copied_eps += 1

    all_files = [p for p in DIST.rglob("*") if p.is_file()]
    total_mb = sum(p.stat().st_size for p in all_files) / (1024 * 1024)
    print(f"Built clean Cloudflare Pages dist -> {DIST}")
    print(f"Episodes: {copied_eps}, Files: {len(all_files)}, Total size: {total_mb:.2f} MB")


if __name__ == "__main__":
    build_dist()
