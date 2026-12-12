#!/usr/bin/env python3
"""Add or rebuild a Millslagle Method article page, the /articles/ index, and sitemap.xml.

Example (daily routine, after Joe approves a SWFL group post):

  python3 tools/new_article.py \\
    --title "How to Warm Up in 5 Minutes Before You Lift" \\
    --slug how-to-warm-up-in-5-minutes \\
    --date 2026-11-24 \\
    --summary "Five focused minutes before your first working set." \\
    --description "A simple 5-minute lifting warm-up from IFBB Pro Joe Millslagle: easy cardio, joint moves, a bodyweight rehearsal, and light ramp-up sets." \\
    --hero /path/to/swfl-info-2026-11-24-warm-up.png \\
    --body /path/to/body.html

The body file is the article HTML only (paragraphs, h2s, lists). Do not include the
H1, byline, hero, doctor note, or group CTA; those are added automatically.

  python3 tools/new_article.py --rebuild
      Regenerates /articles/index.html, sitemap.xml, and robots.txt from the manifest.

  python3 tools/new_article.py --list
      Prints the current manifest (newest first).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import shutil
import sys
from pathlib import Path

SITE_ORIGIN = "https://millslaglemethod.com"
AUTHOR_NAME = "Joe Millslagle"
AUTHOR_BYLINE = "IFBB PRO JOE MILLSLAGLE"
PUBLISHER = "The Millslagle Method"
DEFAULT_OG = "/og.png"
DISCLAIMER = (
    "This article is for education, not a personal plan or medical advice. "
    "If you have an injury, a health condition, or questions about how this fits you, "
    "check with your doctor before you change how you train or eat."
)
CTA_HEAD = "Join your local SWFL Strength &amp; Recovery group"
CTA_BODY = (
    "Six free Facebook groups for lifters around Southwest Florida. "
    "Pick the one in your city and get daily training and nutrition tips like this one."
)

NAV_PAGES = ("Apply", "Contest Prep", "Guides", "Articles", "Groups")
NAV_HREFS = {"Apply": "/", "Contest Prep": "/contest-prep-coaching/", "Guides": "/guides/", "Articles": "/articles/", "Groups": "/groups/"}
# External resource, kept beside Contest Prep. Not a current-page candidate.
HORMONE_HEALTH_HREF = "https://thehormonehealthnetwork.com/"
HORMONE_HEALTH_LINK = (
    f'<a href="{HORMONE_HEALTH_HREF}" target="_blank" rel="noopener">Hormone Health</a>'
)
# Person and Organization ids shared by every page's schema
PERSON_ID = "https://millslaglemethod.com/#joe"
ORG_ID = "https://millslaglemethod.com/#org"
COACHING_LINK = '<a href="/contest-prep-coaching/">Contest Prep</a>'

STATIC_SITEMAP = [
    ("/", "1.0", "weekly"),
    ("/contest-prep-coaching/", "0.9", "monthly"),
    ("/guides/", "0.8", "weekly"),
    ("/guides/train-anywhere/", "0.7", "weekly"),
    ("/guides/simple-strength-starter/", "0.7", "weekly"),
    ("/guides/8-week-holiday-game-plan/", "0.7", "weekly"),
    ("/guides/8-week-cut-meal-plan/", "0.7", "weekly"),
    ("/guides/contest-prep/", "0.8", "monthly"),
    ("/guides/offseason-reverse-dieting/", "0.8", "monthly"),
    ("/guides/training/", "0.8", "monthly"),
    ("/guides/nutrition-macros/", "0.8", "monthly"),
    ("/guides/supplements/", "0.6", "monthly"),
    ("/guides/recovery-sleep/", "0.8", "monthly"),
    ("/guides/daily-habits/", "0.8", "monthly"),
    ("/guides/divisions/", "0.7", "monthly"),
    ("/articles/", "0.8", "daily"),
    ("/groups/", "0.7", "monthly"),
]


def site_root() -> Path:
    return Path(__file__).resolve().parent.parent


def manifest_path(root: Path) -> Path:
    return root / "articles" / "manifest.json"


def load_manifest(root: Path) -> list[dict]:
    p = manifest_path(root)
    if not p.exists():
        return []
    data = json.loads(p.read_text())
    if isinstance(data, dict):
        data = data.get("articles", [])
    return data


def save_manifest(root: Path, articles: list[dict]) -> None:
    articles = sorted(articles, key=lambda a: a["date"], reverse=True)
    path = manifest_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"articles": articles}, indent=2) + "\n")


def slugify(text: str) -> str:
    s = text.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def format_date(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return d.strftime("%B %-d, %Y")


def word_count(html_text: str) -> int:
    text = re.sub(r"<[^>]+>", " ", html_text)
    text = html.unescape(text)
    return len(re.findall(r"[A-Za-z0-9']+", text))


def nav_html(current: str) -> str:
    links = []
    for name in NAV_PAGES:
        href = NAV_HREFS[name]
        cur = ' aria-current="page"' if name == current else ""
        links.append(f'<a href="{href}"{cur}>{name}</a>')
        if name == "Contest Prep":
            links.append(HORMONE_HEALTH_LINK)
    return (
        '  <nav class="site-nav" aria-label="Site">\n    '
        + "\n    ".join(links)
        + "\n  </nav>"
    )


def head_icons() -> str:
    return """<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230b0b0c'/%3E%3Cpath d='M9 23V9l7 9 7-9v14' fill='none' stroke='%23e5252d' stroke-width='3.4' stroke-linecap='square'/%3E%3C/svg%3E">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/site.css">"""


def page_shell(title: str, description: str, canonical: str, current_nav: str, body: str, extra_head: str = "") -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0b101a">
<meta name="color-scheme" content="dark">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{html.escape(canonical)}">
{extra_head}{head_icons()}
</head>
<body>
<header class="top">
  <div class="hrow"><a class="brand" href="/">The Millslagle <b>Method</b></a></div>
{nav_html(current_nav)}
</header>
{body}
</body>
</html>
"""


def og_and_jsonld(article: dict, origin: str) -> str:
    url = f"{origin}/articles/{article['slug']}/"
    title = article["title"]
    desc = article["description"]
    image = article.get("image") or DEFAULT_OG
    if not image.startswith("http"):
        image_abs = origin + image
    else:
        image_abs = image
    published = article["date"]
    jsonld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": desc,
        "datePublished": published,
        "dateModified": article.get("dateModified", published),
        "author": {
            "@type": "Person",
            "@id": PERSON_ID,
            "name": AUTHOR_NAME,
            "alternateName": AUTHOR_BYLINE,
            "url": f"{origin}/contest-prep-coaching/",
            "sameAs": ["https://www.instagram.com/joe.millslagle/"],
        },
        "publisher": {
            "@type": "Organization",
            "name": PUBLISHER,
            "logo": {"@type": "ImageObject", "url": f"{origin}/icon-512.png"},
        },
        "image": image_abs,
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
    }
    return f"""<meta property="og:type" content="article">
<meta property="og:site_name" content="{html.escape(PUBLISHER)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{html.escape(url)}">
<meta property="og:image" content="{html.escape(image_abs)}">
<meta property="og:image:alt" content="{html.escape(title)}">
<meta property="article:published_time" content="{published}">
<meta property="article:author" content="{html.escape(AUTHOR_BYLINE)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(desc)}">
<meta name="twitter:image" content="{html.escape(image_abs)}">
<script type="application/ld+json">
{json.dumps(jsonld, indent=2)}
</script>
"""


def render_article_page(article: dict, body_html: str, origin: str) -> str:
    url = f"{origin}/articles/{article['slug']}/"
    hero = ""
    if article.get("image"):
        alt = html.escape(article.get("image_alt") or article["title"])
        hero = f'  <figure class="hero"><img src="{html.escape(article["image"])}" alt="{alt}" width="1080" height="1080"></figure>\n'
    story = f"""<main class="page article-page">
<article class="story">
  <p class="eyebrow">SWFL Strength &amp; Recovery</p>
  <h1>{html.escape(article["title"])}</h1>
  <p class="byline">{html.escape(AUTHOR_BYLINE)} <span aria-hidden="true">·</span> <time datetime="{article["date"]}">{format_date(article["date"])}</time></p>
{hero}  {body_html.strip()}
  <p class="disclaimer">{DISCLAIMER}</p>
  <div class="cta-box">
    <h2>{CTA_HEAD}</h2>
    <p>{CTA_BODY}</p>
    <a class="btn primary" href="/groups/">Find your group</a>
  </div>
</article>
</main>
"""
    title = f"{article['title']} | The Millslagle Method"
    extra = og_and_jsonld({**article, "title": article["title"]}, origin)
    # og title should be the article title, page title includes the site name
    return page_shell(title, article["description"], url, "Articles", story, extra)


def render_index(articles: list[dict], origin: str) -> str:
    cards = []
    for a in articles:
        img = ""
        if a.get("image"):
            alt = html.escape(a.get("image_alt") or a["title"])
            img = f'      <img src="{html.escape(a["image"])}" alt="{alt}" width="108" height="108">\n'
        else:
            img = '      <div class="card-ph" aria-hidden="true"></div>\n'
        cls = "card article-card" + ("" if a.get("image") else " no-img")
        cards.append(
            f'''    <a class="{cls}" href="/articles/{html.escape(a["slug"])}/">
{img}      <div class="card-body">
        <p class="card-kicker"><time datetime="{a["date"]}">{format_date(a["date"])}</time></p>
        <h2>{html.escape(a["title"])}</h2>
        <p>{html.escape(a["summary"])}</p>
      </div>
    </a>'''
        )
    body = f"""<main class="page">
  <p class="eyebrow">SWFL Strength &amp; Recovery</p>
  <h1>Training and nutrition <em>articles</em></h1>
  <p class="lead">Short, practical articles from the daily posts in the local groups. Written by IFBB PRO JOE MILLSLAGLE.</p>
  <div class="cards article-cards">
{chr(10).join(cards)}
  </div>
</main>
"""
    url = f"{origin}/articles/"
    desc = "Practical training and nutrition articles from Joe Millslagle for the SWFL Strength & Recovery groups."
    extra = f"""<meta property="og:type" content="website">
<meta property="og:site_name" content="{html.escape(PUBLISHER)}">
<meta property="og:title" content="Articles | The Millslagle Method">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{origin}{DEFAULT_OG}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Articles | The Millslagle Method">
<meta name="twitter:description" content="{html.escape(desc)}">
"""
    return page_shell("Articles | The Millslagle Method", desc, url, "Articles", body, extra)


def today_et() -> str:
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    except Exception:
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date().isoformat()


def write_sitemap(root: Path, articles: list[dict], origin: str) -> None:
    today = today_et()
    urls = []
    for path, prio, freq in STATIC_SITEMAP:
        last = today
        if path.startswith("/articles/") and path != "/articles/" and False:
            last = today
        urls.append((path, last, freq, prio))
    # insert each article after the articles index (STATIC already has /articles/)
    article_entries = []
    for a in articles:
        article_entries.append((f"/articles/{a['slug']}/", a.get("dateModified", a["date"]), "monthly", "0.6"))
    # rebuild in a stable order: static, but splice articles after /articles/
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    inserted = False
    for path, last, freq, prio in urls:
        out += [
            "  <url>",
            f"    <loc>{origin}{path}</loc>",
            f"    <lastmod>{last}</lastmod>",
            f"    <changefreq>{freq}</changefreq>",
            f"    <priority>{prio}</priority>",
            "  </url>",
        ]
        if path == "/articles/" and not inserted:
            for p, lastmod, f, pr in article_entries:
                out += [
                    "  <url>",
                    f"    <loc>{origin}{p}</loc>",
                    f"    <lastmod>{lastmod}</lastmod>",
                    f"    <changefreq>{f}</changefreq>",
                    f"    <priority>{pr}</priority>",
                    "  </url>",
                ]
            inserted = True
    # Sponsored supplements section (built by tools/build_supplements.py)
    supp = root / "supplements" / "manifest.json"
    if supp.exists():
        sm = json.loads(supp.read_text())
        entries = [("/supplements/", "weekly", "0.6")] + [
            (f"/supplements/{x['slug']}/", "monthly", "0.5") for x in sm.get("products", [])]
        for path, freq, prio in entries:
            out += [
                "  <url>",
                f"    <loc>{origin}{path}</loc>",
                f"    <lastmod>{sm.get('published', today)}</lastmod>",
                f"    <changefreq>{freq}</changefreq>",
                f"    <priority>{prio}</priority>",
                "  </url>",
            ]
    out.append("</urlset>")
    out.append("")
    (root / "sitemap.xml").write_text("\n".join(out))


def write_robots(root: Path, origin: str) -> None:
    (root / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n"
    )


def copy_hero(root: Path, slug: str, hero: Path) -> str:
    ext = hero.suffix.lower() or ".png"
    if ext not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        raise SystemExit(f"Unsupported hero image type: {ext}")
    dest_name = f"{slug}{ext}"
    dest = root / "articles" / "images" / dest_name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(hero, dest)
    return f"/articles/images/{dest_name}"


def upsert_article(articles: list[dict], rec: dict) -> list[dict]:
    others = [a for a in articles if a["slug"] != rec["slug"]]
    others.append(rec)
    return sorted(others, key=lambda a: a["date"], reverse=True)


def rebuild(root: Path, origin: str) -> None:
    articles = load_manifest(root)
    (root / "articles" / "index.html").write_text(render_index(articles, origin))
    write_sitemap(root, articles, origin)
    write_robots(root, origin)


def add_article(args: argparse.Namespace) -> None:
    root = Path(args.site).resolve() if args.site else site_root()
    origin = args.origin.rstrip("/")
    slug = args.slug or slugify(args.title)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise SystemExit(f"Invalid slug: {slug}")
    dt.date.fromisoformat(args.date)
    body_path = Path(args.body)
    if not body_path.is_file():
        raise SystemExit(f"Body file not found: {body_path}")
    body_html = body_path.read_text().strip()
    if not body_html:
        raise SystemExit("Body file is empty")

    image = None
    image_alt = args.image_alt or args.title
    if args.hero:
        hero = Path(args.hero)
        if not hero.is_file():
            raise SystemExit(f"Hero image not found: {hero}")
        image = copy_hero(root, slug, hero)

    rec = {
        "title": args.title,
        "slug": slug,
        "date": args.date,
        "dateModified": args.date,
        "summary": args.summary,
        "description": args.description or args.summary,
        "image": image,
        "image_alt": image_alt,
        "body_file": f"tools/bodies/{slug}.html",
    }

    # Keep a copy of the body next to the tool so the page can be rebuilt later.
    body_store = root / "tools" / "bodies" / f"{slug}.html"
    body_store.parent.mkdir(parents=True, exist_ok=True)
    if body_path.resolve() != body_store.resolve():
        body_store.write_text(body_html + "\n")

    page_dir = root / "articles" / slug
    page_dir.mkdir(parents=True, exist_ok=True)
    (page_dir / "index.html").write_text(render_article_page(rec, body_html, origin))

    articles = upsert_article(load_manifest(root), rec)
    save_manifest(root, articles)
    rebuild(root, origin)

    wrapped = (page_dir / "index.html").read_text()
    # Count only the story body + disclaimer + CTA, not chrome
    wc = word_count(body_html + " " + DISCLAIMER + " " + CTA_HEAD + " " + CTA_BODY)
    print(f"Wrote /articles/{slug}/  ({wc} words in article body + closer)")
    if wc < 400 or wc > 700:
        print(f"WARNING: word count {wc} is outside the 400-700 target.", file=sys.stderr)
    print(f"Index and sitemap updated. Manifest: {manifest_path(root)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--site", help="Site root (defaults to the parent of tools/)")
    p.add_argument("--origin", default=SITE_ORIGIN, help="Canonical origin, no trailing slash")
    p.add_argument("--rebuild", action="store_true", help="Regenerate index, sitemap, and robots.txt")
    p.add_argument("--list", action="store_true")
    p.add_argument("--title")
    p.add_argument("--slug")
    p.add_argument("--date", help="YYYY-MM-DD, usually the day the group post went live")
    p.add_argument("--summary", help="One-line card summary")
    p.add_argument("--description", help="Meta description")
    p.add_argument("--hero", help="Path to the post's code-made graphic")
    p.add_argument("--image-alt")
    p.add_argument("--body", help="HTML file with the article body (p, h2, lists)")
    args = p.parse_args()
    root = Path(args.site).resolve() if args.site else site_root()

    if args.list:
        arts = load_manifest(root)
        if not arts:
            print("No articles in the manifest yet.")
            return
        for a in arts:
            print(f"{a['date']}  /articles/{a['slug']}/  {a['title']}")
        return
    if args.rebuild:
        rebuild(root, args.origin.rstrip("/"))
        print(f"Rebuilt index, sitemap, and robots.txt ({len(load_manifest(root))} articles).")
        return
    missing = [n for n in ("title", "date", "summary", "body") if not getattr(args, n)]
    if missing:
        p.error("Missing required arguments: " + ", ".join("--" + m for m in missing))
    if not args.description:
        args.description = args.summary
    add_article(args)


if __name__ == "__main__":
    main()
