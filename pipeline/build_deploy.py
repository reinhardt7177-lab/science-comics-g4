from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
MAX_CF_FILE_BYTES = 24 * 1024 * 1024  # Cloudflare Pages 25 MiB hard per-file limit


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


def sync_math_comics(expected: set[Path]) -> tuple[int, int, int]:
    """Sync NotebookLM Math comics into dist/math_g4/comics/ keeping files under 25 MiB.

    - JPG pages: resized gently (max width 2000px, quality 86) for fast web/mobile loading.
    - PDFs: copied directly if <= 24 MiB, otherwise rebuilt lossily from resized JPGs so
      every book PDF also works directly on Cloudflare Pages!
    """
    math_src = ROOT / "math_g4" / "comics"
    if not math_src.exists():
        return 0, 0, 0

    copied = 0
    books = 0
    pdfs = 0
    for book_dir in sorted(math_src.iterdir()):
        if not book_dir.is_dir():
            continue
        pages = sorted(book_dir.glob("page_*.jpg"))
        if not pages:
            continue
        dst_dir = DIST / "math_g4" / "comics" / book_dir.name
        dst_dir.mkdir(parents=True, exist_ok=True)

        # Sync optimized JPG pages
        web_pages: list[Path] = []
        for src in pages:
            dst = dst_dir / src.name
            expected.add(dst)
            web_pages.append(dst)
            if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
                continue
            with Image.open(src) as im:
                rgb = im.convert("RGB")
                if rgb.width > 2000:
                    new_h = int(rgb.height * (2000 / rgb.width))
                    rgb = rgb.resize((2000, new_h), Image.Resampling.LANCZOS)
                rgb.save(dst, "JPEG", quality=86, optimize=True, progressive=True)
            copied += 1

        # Build Cloudflare-safe PDF (< 24 MiB) from optimized pages
        pdf_dst = dst_dir / f"{book_dir.name}.pdf"
        expected.add(pdf_dst)
        newest_src_mtime = max(p.stat().st_mtime for p in pages)
        orig_pdf = book_dir / f"{book_dir.name}.pdf"
        if orig_pdf.exists():
            newest_src_mtime = max(newest_src_mtime, orig_pdf.stat().st_mtime)

        if not (pdf_dst.exists() and pdf_dst.stat().st_mtime >= newest_src_mtime and pdf_dst.stat().st_size <= MAX_CF_FILE_BYTES):
            if orig_pdf.exists() and orig_pdf.stat().st_size <= MAX_CF_FILE_BYTES:
                shutil.copy2(orig_pdf, pdf_dst)
            else:
                imgs = [Image.open(p).convert("RGB") for p in web_pages]
                imgs[0].save(pdf_dst, "PDF", resolution=150.0, save_all=True, append_images=imgs[1:])
                for im in imgs:
                    im.close()
                # If still over limit, lower resolution slightly
                if pdf_dst.stat().st_size > MAX_CF_FILE_BYTES:
                    imgs2 = []
                    for p in web_pages:
                        im = Image.open(p).convert("RGB")
                        imgs2.append(im.resize((1600, int(im.height * 1600 / im.width)), Image.Resampling.LANCZOS))
                    imgs2[0].save(pdf_dst, "PDF", resolution=120.0, save_all=True, append_images=imgs2[1:])
                    for im in imgs2:
                        im.close()
            copied += 1
        pdfs += 1
        books += 1

    return copied, books, pdfs


def sync_engine_v2_books(expected: set[Path]) -> tuple[int, int]:
    """Sync ENGINE v2 unified unit books (70p+ graphic novels + exam) and character portraits."""
    copied = 0
    books_count = 0
    books_root = ROOT / "math_g4" / "books"
    if not books_root.exists():
        return 0, 0

    # Sync canonical trio portraits referenced by book cover hero
    for name in ("haru_styleB.png", "seoyun_styleB.png", "komi_styleB.png"):
        src = ROOT / "bible" / "characters" / name
        if src.exists():
            dst = DIST / "bible" / "characters" / name
            expected.add(dst)
            if sync_file(src, dst):
                copied += 1

    for book_dir in sorted(books_root.iterdir()):
        if not book_dir.is_dir():
            continue
        idx_html = book_dir / "index.html"
        if not idx_html.exists():
            continue
        dst_html = DIST / "math_g4" / "books" / book_dir.name / "index.html"
        expected.add(dst_html)
        if sync_file(idx_html, dst_html):
            copied += 1

        # Optimize all episode JPG pages (max 1800px, q=84) for super fast web loading!
        comics_src = ROOT / "math_g4" / "engine" / "units" / book_dir.name / "comics"
        if comics_src.exists():
            for ep_dir in sorted(comics_src.iterdir()):
                if not ep_dir.is_dir():
                    continue
                for src in sorted(ep_dir.glob("page_*.jpg")):
                    dst = DIST / "math_g4" / "engine" / "units" / book_dir.name / "comics" / ep_dir.name / src.name
                    expected.add(dst)
                    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
                        continue
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with Image.open(src) as im:
                        rgb = im.convert("RGB")
                        if rgb.width > 1800:
                            new_h = int(rgb.height * (1800 / rgb.width))
                            rgb = rgb.resize((1800, new_h), Image.Resampling.LANCZOS)
                        rgb.save(dst, "JPEG", quality=84, optimize=True, progressive=True)
                    copied += 1
        books_count += 1
    return copied, books_count


def build_dist() -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    expected: set[Path] = set()
    copied = 0

    for name in ("library.html", "index.html", "og-cover.webp", "og-cover.jpg"):
        src = ROOT / name
        if src.exists():
            dst = DIST / name
            expected.add(dst)
            if sync_file(src, dst):
                copied += 1

    episodes_dir = ROOT / "episodes"
    # Math shelf intentionally disabled while focusing on completing Science EP01~EP34.
    # (Markdown scripts/assessments remain archived locally in math_g4/engine/ for future Style-B rebuild.)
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

    # Remove stale files no longer in source (also clears previously deployed math_g4/ files)
    removed = 0
    for existing in list(DIST.rglob("*")):
        if existing.is_file() and existing not in expected:
            existing.unlink()
            removed += 1

    all_files = [p for p in DIST.rglob("*") if p.is_file()]
    total_mb = sum(p.stat().st_size for p in all_files) / (1024 * 1024)
    oversized = [p for p in all_files if p.stat().st_size > MAX_CF_FILE_BYTES]
    print(f"Built clean Cloudflare Pages dist -> {DIST} (incremental: +{copied} copied, -{removed} removed)")
    print(f"Science episodes: {copied_eps}")
    print(f"Files: {len(all_files)}, Total size: {total_mb:.2f} MB, >24MiB: {len(oversized)}")
    if oversized:
        for p in oversized:
            print("  OVERSIZED:", p, f"{p.stat().st_size / (1024*1024):.2f} MB")


if __name__ == "__main__":
    build_dist()
