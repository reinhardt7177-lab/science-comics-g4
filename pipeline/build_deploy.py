from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


def sync_file(src: Path, dst: Path) -> bool:
    if dst.exists():
        ss = src.stat()
        ds = dst.stat()
        if ss.st_size == ds.st_size and int(ss.st_mtime) == int(ds.st_mtime):
            return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def sync_tree(src_dir: Path, dst_dir: Path, expected: set[Path]) -> int:
    copied = 0
    for src in src_dir.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(src_dir)
        dst = dst_dir / rel
        expected.add(dst)
        if sync_file(src, dst):
            copied += 1
    return copied


def build_dist() -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    expected: set[Path] = set()
    copied = 0

    for name in ("library.html", "index.html", "og-cover.webp"):
        src = ROOT / name
        if src.exists():
            dst = DIST / name
            expected.add(dst)
            if sync_file(src, dst):
                copied += 1

    episodes_dir = ROOT / "episodes"
    copied_eps = 0
    for ep_dir in sorted(episodes_dir.iterdir()):
        if not ep_dir.is_dir():
            continue
        ebook_src = ep_dir / "ebook"
        if not (ebook_src / "index.html").exists():
            continue
        ep_dst = DIST / "episodes" / ep_dir.name
        copied += sync_tree(ebook_src, ep_dst / "ebook", expected)

        comic_src = ep_dir / "comic_out"
        if comic_src.exists():
            comic_dst = ep_dst / "comic_out"
            for print_html in comic_src.glob("*_print.html"):
                dst = comic_dst / print_html.name
                expected.add(dst)
                if sync_file(print_html, dst):
                    copied += 1
            panels_src = comic_src / "panels"
            if panels_src.exists():
                copied += sync_tree(panels_src, comic_dst / "panels", expected)
        copied_eps += 1

    # Remove stale files no longer in source
    removed = 0
    for existing in list(DIST.rglob("*")):
        if existing.is_file() and existing not in expected:
            existing.unlink()
            removed += 1

    all_files = [p for p in DIST.rglob("*") if p.is_file()]
    total_mb = sum(p.stat().st_size for p in all_files) / (1024 * 1024)
    print(f"Built clean Cloudflare Pages dist -> {DIST} (incremental: +{copied} copied, -{removed} removed)")
    print(f"Episodes: {copied_eps}, Files: {len(all_files)}, Total size: {total_mb:.2f} MB")


if __name__ == "__main__":
    build_dist()
