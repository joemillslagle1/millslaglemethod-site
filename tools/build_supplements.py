#!/usr/bin/env python3
"""Build the sponsored /supplements/ section (index + one page per product).

Run from anywhere:  python3 tools/build_supplements.py
Data lives in tools/supplements_data.py. Output: supplements/index.html,
supplements/<slug>/index.html, supplements/manifest.json. Images live in supplements/images/.
This section is separate from the free coaching articles and is not linked from them.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import new_article as na  # noqa: E402
from supplements_data import PRODUCTS  # noqa: E402

ROOT = HERE.parent
ORIGIN = na.SITE_ORIGIN
PUBLISHED = "2026-12-02"
AFF_HOME = "https://dragonpharmalabs.com/?dt_id=3270072"
AFF_PRODUCT = "https://dragonpharmalabs.com/products/{handle}?dt_id=3270072"
CODE = "JOE"
DISCLOSURE = ("Disclosure: I'm a sponsored Dragon Pharma athlete and may earn a commission from purchases "
              "through my link. Using code JOE supports me the same way.")
BRAND_NOTE = ("These are Dragon Pharma Labs supplements, sold at dragonpharmalabs.com.")
FDA = ("These statements have not been evaluated by the Food and Drug Administration. This product is not "
       "intended to diagnose, treat, cure, or prevent any disease. This page is general information and a "
       "sponsored product spotlight, not medical advice. Talk to your doctor before you start any supplement, "
       "especially if you are pregnant, nursing, taking medication, or have a medical condition. Read the full "
       "label and directions on the Dragon Pharma Labs product page.")
SUPP_NAV = ('  <nav class="site-nav" aria-label="Site">\n'
            '    <a href="/">Home</a>\n'
            '    <a href="/supplements/" aria-current="page">Supplements</a>\n'
            f'    {na.COACHING_LINK}\n'
            f'    {na.HORMONE_HEALTH_LINK}\n'
            '  </nav>')
EXTRA_CSS = '<link rel="stylesheet" href="/supplements/supplements.css">\n'
E_ = html.escape


def shell(title, desc, canonical, body, extra_head):
    page = na.page_shell(title, desc, canonical, "Articles", body, extra_head)
    css = '<link rel="stylesheet" href="/site.css">'
    page = page.replace(css, css + "\n" + EXTRA_CSS.strip(), 1)
    start = page.index('  <nav class="site-nav"')
    end = page.index("</nav>", start) + len("</nav>")
    return page[:start] + SUPP_NAV + page[end:]


def disclosure():
    return f'<p class="disclosure"><strong>Disclosure:</strong> {E_(DISCLOSURE[len("Disclosure: "):])}</p>'


def btn(href, text, primary=False):
    cls = "btn primary" if primary else "btn"
    return f'<a class="{cls}" href="{E_(href)}" rel="sponsored noopener" target="_blank">{text}</a>'


def og(url, title, desc, image_abs, kind):
    return (f'<meta property="og:type" content="{kind}">\n'
            f'<meta property="og:site_name" content="{E_(na.PUBLISHER)}">\n'
            f'<meta property="og:title" content="{E_(title)}">\n'
            f'<meta property="og:description" content="{E_(desc)}">\n'
            f'<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{image_abs}">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n'
            f'<meta name="twitter:title" content="{E_(title)}">\n'
            f'<meta name="twitter:description" content="{E_(desc)}">\n'
            f'<meta name="twitter:image" content="{image_abs}">\n')


def product_page(i, p):
    slug = p["slug"]
    url = f"{ORIGIN}/supplements/{slug}/"
    title = f"Dragon Pharma Labs {p['name']}: what it is and what is in it"
    img = f"/supplements/images/{slug}.jpg"
    aff = AFF_PRODUCT.format(handle=p["handle"])
    paras = "\n  ".join(f"<p>{E_(t)}</p>" for t in p["intro"])
    lis = "\n    ".join(f"<li>{E_(t)}</li>" for t in p["label"])
    after = "\n  ".join(f"<p>{E_(t)}</p>" for t in p["label_after"])
    fit = "\n  ".join(f"<p>{E_(t)}</p>" for t in p["fit"])
    others = [PRODUCTS[(i + 1) % len(PRODUCTS)], PRODUCTS[(i - 1) % len(PRODUCTS)]]
    more = "\n    ".join(f'<a href="/supplements/{o["slug"]}/">Dragon Pharma Labs {E_(o["name"])}</a>' for o in others)
    body = f"""<main class="page article-page supp-page">
<article class="story">
  <p class="eyebrow">Sponsored supplement spotlight</p>
  <h1>Dragon Pharma Labs {E_(p['name'])}</h1>
  <p class="byline">{E_(na.AUTHOR_BYLINE)} <span aria-hidden="true">·</span> <time datetime="{PUBLISHED}">{na.format_date(PUBLISHED)}</time></p>
  {disclosure()}
  <p class="brand-note">{E_(BRAND_NOTE)}</p>
  <figure class="supp-hero"><img src="{img}" alt="Dragon Pharma Labs {E_(p['name'])}, {E_(p['size'].lower())}" width="900" height="900"></figure>
  <div class="supp-chips"><span class="chip">Dragon Pharma Labs</span><span class="chip">{E_(p['size'])}</span></div>
  <div class="supp-btns">
    {btn(aff, f"See {E_(p['name'])} at Dragon Pharma Labs", True)}
    {btn(AFF_HOME, "Shop Dragon Pharma Labs")}
  </div>
  <p class="code-note">Use my link, or enter code <b>{CODE}</b> at checkout.</p>
  <h2>What it is</h2>
  {paras}
  <h2>What is on the label</h2>
  <p>{E_(p['label_intro'])}</p>
  <ul class="label-list">
    {lis}
  </ul>
  {after}
  <h2>How it can fit a training day</h2>
  {fit}
  <div class="cta-box">
    <h2>Get it with my link</h2>
    <p>Use my link or code <b>{CODE}</b> at checkout on the Dragon Pharma Labs site.</p>
    {btn(aff, f"Shop {E_(p['name'])}", True)}
  </div>
  <p class="fda">{E_(FDA)}</p>
  <p class="fda">{E_(DISCLOSURE)}</p>
  <div class="more-supp">
    <h2>More from the supplements section</h2>
    {more}
    <a href="/supplements/">All sponsored supplement spotlights</a>
  </div>
</article>
</main>
"""
    ld = {
        "@context": "https://schema.org", "@type": "Article", "headline": title,
        "description": p["desc"], "datePublished": PUBLISHED, "dateModified": PUBLISHED,
        "author": {"@type": "Person", "@id": na.PERSON_ID, "name": na.AUTHOR_NAME, "alternateName": na.AUTHOR_BYLINE},
        "publisher": {"@type": "Organization", "name": na.PUBLISHER,
                      "logo": {"@type": "ImageObject", "url": f"{ORIGIN}/icon-512.png"}},
        "image": ORIGIN + img, "mainEntityOfPage": {"@type": "WebPage", "@id": url},
    }
    extra = og(url, title, p["desc"], ORIGIN + img, "article")
    extra += '<script type="application/ld+json">\n' + json.dumps(ld, indent=2) + "\n</script>\n"
    return shell(f"{title} | The Millslagle Method", p["desc"], url, body, extra)


def index_page():
    url = f"{ORIGIN}/supplements/"
    desc = ("Sponsored Dragon Pharma Labs supplement spotlights from Joe Millslagle: what each product is, what is "
            "on the label, and how it can fit a training day.")
    cards = []
    for p in PRODUCTS:
        cards.append(f'''    <a class="card article-card" href="/supplements/{p["slug"]}/">
      <img src="/supplements/images/{p["slug"]}-thumb.jpg" alt="Dragon Pharma Labs {E_(p["name"])}" width="96" height="96" loading="lazy">
      <div class="card-body">
        <p class="card-kicker">{E_(p["size"])}</p>
        <h2>{E_(p["name"])}</h2>
        <p>{E_(p["summary"])}</p>
      </div>
    </a>''')
    body = f"""<main class="page supp-page">
  <p class="eyebrow">Sponsored</p>
  <h1>Dragon Pharma Labs <em>supplement spotlights</em></h1>
  <p class="lead">One page for each Dragon Pharma Labs product I am showing: what it is, what is on the label, and how it can fit a training day.</p>
  {disclosure()}
  <p class="brand-note">{E_(BRAND_NOTE)}</p>
  <div class="supp-btns">
    {btn(AFF_HOME, "Shop Dragon Pharma Labs", True)}
  </div>
  <p class="code-note">Use my link, or enter code <b>{CODE}</b> at checkout.</p>
  <div class="cards supp-index-cards">
{chr(10).join(cards)}
  </div>
  <p class="fda">{E_(FDA)}</p>
  <p class="fda">{E_(DISCLOSURE)}</p>
</main>
"""
    img = ORIGIN + "/supplements/images/vitamin-d3-k2.jpg"
    extra = og(url, "Dragon Pharma Labs supplement spotlights | The Millslagle Method", desc, img, "website")
    return shell("Dragon Pharma Labs supplement spotlights | The Millslagle Method", desc, url, body, extra)


def main():
    out = ROOT / "supplements"
    (out).mkdir(exist_ok=True)
    (out / "index.html").write_text(index_page())
    for i, p in enumerate(PRODUCTS):
        d = out / p["slug"]
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(product_page(i, p))
    manifest = {"published": PUBLISHED, "products": [
        {"slug": p["slug"], "name": p["name"], "show_date": p["show_date"]} for p in PRODUCTS]}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote /supplements/ and {len(PRODUCTS)} product pages")


if __name__ == "__main__":
    main()
