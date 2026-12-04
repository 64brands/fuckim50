#!/usr/bin/env python3
"""
Builds the static pages for im50show.com into ./public.

Run from the repo root:  python3 tools/build.py

Content lives in ./content:
  episodes.json            one entry per episode (add youtube_id when a video goes up)
  transcripts/<slug>.html  transcript HTML for each episode (left exactly as written)
  pages/<name>.html        body copy for Merch, What The..., Contact

Cloudflare serves ./public as-is; there is no build step on deploy.
"""
import html
import json
import os
import re
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC = os.path.join(ROOT, "public")
CONTENT = os.path.join(ROOT, "content")

SITE = "https://im50show.com"
SHOW = "The I’M 50! Show"
YOUTUBE = "https://www.youtube.com/@im50Show"
YOUTUBE_SUB = "https://www.youtube.com/@im50Show?sub_confirmation=1"
APPLE = "https://podcasts.apple.com/podcast/id6815575028"
SPOTIFY = "https://open.spotify.com/show/0xSf2mujoCQBtROeKtca1D"
ACAST = "https://shows.acast.com/fi50"
AMAZON = "https://music.amazon.com/podcasts/d1b9ae13-582a-4d23-b07a-9e763f72aea6"
FEED = "https://feeds.acast.com/public/shows/6ae9b0f6dc2860cef494e678"
FACEBOOK = "https://www.facebook.com/im50show"
INSTAGRAM = "https://www.instagram.com/im50show/"
CONTACT_PAGE = "/contact/"
# Google reCAPTCHA v3 site key (public). Leave empty to switch reCAPTCHA off.
# The matching secret lives only in Cloudflare as the Worker secret RECAPTCHA_SECRET.
RECAPTCHA_SITE_KEY = "6LcxxT4uAAAAAKaFWpROc95v3pYWe7wCjspKHhna"
SHARE_IMG = "/assets/im50-share.jpg"
SHOW_COVER = "https://assets.pippa.io/shows/6ae9b0f6dc2860cef494e678/show-cover.jpeg"
import hashlib


def _asset_version():
    h = hashlib.sha1()
    for f in ("css/site.css", "js/site.js"):
        with open(os.path.join(PUBLIC, f), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:10]


VERSION = _asset_version()

CATEGORIES = [
    ("all", "All"),
    ("video", "Video + Audio"),
    ("career", "Career & Reinvention"),
    ("life", "Life & Health"),
]

# ---------------------------------------------------------------- icons
def _stroke(inner, extra=""):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"%s>%s</svg>' % (extra, inner))

ICON = {
    "play": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="M7 4.5v15l13-7.5z"/></svg>',
    "youtube": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path fill-rule="evenodd" d="M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2 26 26 0 0 0 2 12a26 26 0 0 0 .4 4.8 2.5 2.5 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8A26 26 0 0 0 22 12a26 26 0 0 0-.4-4.8zM10 15.2V8.8l5.6 3.2z"/></svg>',
    "facebook": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="M13.5 21v-7.5H16l.4-3H13.5V8.7c0-.9.3-1.5 1.5-1.5h1.6V4.6c-.3 0-1.2-.1-2.3-.1-2.3 0-3.8 1.4-3.8 3.9v2.1H8v3h2.5V21z"/></svg>',
    "instagram": _stroke('<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="0.6" fill="currentColor"/>'),
    "spotify": _stroke('<circle cx="12" cy="12" r="10"/><path d="M7 9.6c3.4-1 7-.6 10 1.1M7.6 12.9c2.9-.8 5.7-.4 8.2 1M8.2 16c2.3-.6 4.4-.3 6.3.8"/>'),
    "apple": _stroke('<circle cx="12" cy="10.5" r="2.2"/><path d="M12 14v6.5"/><path d="M8.4 15.2a5.2 5.2 0 1 1 7.2 0"/><path d="M6 17.8a8.6 8.6 0 1 1 12 0"/>'),
    "acast": _stroke('<path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2"/>'),
    "menu": _stroke('<path d="M4 7h16M4 12h16M4 17h16"/>', ' class="icon-open"'),
    "close": _stroke('<path d="M6 6l12 12M18 6L6 18"/>', ' class="icon-close"'),
    "search": _stroke('<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>'),
    "headphones": _stroke('<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="3" y="14" width="4" height="7" rx="1.5"/><rect x="17" y="14" width="4" height="7" rx="1.5"/>'),
    "mail": _stroke('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>'),
}

PLATFORMS = [
    ("YouTube", YOUTUBE, "youtube"),
    ("Apple Podcasts", APPLE, "apple"),
    ("Spotify", SPOTIFY, "spotify"),
]
MORE_APPS = ACAST  # Acast show page: every app + the RSS feed

# ---------------------------------------------------------------- helpers
e = lambda s: html.escape(str(s), quote=True)


def fmt_date(iso):
    d = date.fromisoformat(iso)
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year)


def fmt_duration(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return ""
    h, mi, s = (int(x or 0) for x in m.groups())
    total = h * 60 + mi + (1 if s >= 30 else 0)
    return "%d min" % max(total, 1)


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def ext(href):
    return ' href="%s" target="_blank" rel="noopener noreferrer"' % e(href)


def write(path, text):
    full = os.path.join(PUBLIC, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def load_episodes():
    with open(os.path.join(CONTENT, "episodes.json"), encoding="utf-8") as f:
        eps = json.load(f)
    eps.sort(key=lambda x: x["date"], reverse=True)
    for ep in eps:
        ep["url"] = "/episodes/%s/" % ep["slug"]
        ep["has_video"] = bool(ep.get("youtube_id"))
        if ep["has_video"]:
            ep["watch_url"] = "https://www.youtube.com/watch?v=%s" % ep["youtube_id"]
            if not ep.get("thumbnail"):
                ep["thumbnail"] = "https://i.ytimg.com/vi/%s/hqdefault.jpg" % ep["youtube_id"]
        ep.setdefault("thumbnail", ep.get("image"))
        cats = list(ep.get("categories") or [])
        if ep["has_video"]:
            cats.append("video")
        ep["cats"] = cats
    return eps


# ---------------------------------------------------------------- JSON-LD
PERSON = {
    "@type": "Person",
    "@id": SITE + "/#paul-burfitt",
    "name": "Paul Burfitt",
    "alternateName": "Burf",
    "jobTitle": "Host",
    "description": "Paul Burfitt is the host of The I’M 50! Show. He is based in Queensland, Australia.",
    "url": "https://paulburfitt.com/",
    "image": SITE + "/img/paul-host.jpg",
    "worksFor": {"@id": SITE + "/#64-brands"},
    "sameAs": ["https://www.linkedin.com/in/paulburfitt/", "https://paulburfitt.com/"],
}
ORG = {
    "@type": "Organization",
    "@id": SITE + "/#64-brands",
    "name": "64 Brands",
    "legalName": "P1 Shootout Pty Ltd",
    "url": "https://64.com.au/",
    "contactPoint": {"@type": "ContactPoint", "contactType": "media and partnerships", "url": SITE + CONTACT_PAGE},
    "areaServed": "Worldwide",
    "location": {"@type": "Place", "name": "Queensland, Australia"},
}
SERIES = {
    "@type": "PodcastSeries",
    "@id": SITE + "/#podcast",
    "name": "The I’M 50! Show",
    "alternateName": ["I’M 50!", "I'm 50 Show", "IM50 Show", "Fi50", "F*CK! I’M 50"],
    "url": SITE + "/",
    "webFeed": FEED,
    "inLanguage": "en-AU",
    "description": "Honest conversations about turning 50, starting over and what comes next. Hosted by Paul Burfitt from Queensland, Australia, for listeners and viewers anywhere in the world.",
    "image": SHOW_COVER,
    "author": {"@id": SITE + "/#paul-burfitt"},
    "publisher": {"@id": SITE + "/#64-brands"},
    "sameAs": [APPLE, SPOTIFY, AMAZON, ACAST, YOUTUBE, INSTAGRAM, FACEBOOK],
}
WEBSITE = {
    "@type": "WebSite",
    "@id": SITE + "/#website",
    "url": SITE + "/",
    "name": SHOW,
    "inLanguage": "en-AU",
    "publisher": {"@id": SITE + "/#64-brands"},
}


def ld(*nodes):
    return '<script type="application/ld+json">%s</script>' % json.dumps(
        {"@context": "https://schema.org", "@graph": list(nodes)}, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- shell
NAV = [("/episodes/", "Episodes"), ("/about/", "About"), ("/guest/", "Be a Guest")]


def head(title, description, path, image=None, image_alt=None, og_type="website", jsonld="", robots="index, follow"):
    image = image or SHARE_IMG
    img_abs = image if image.startswith("http") else SITE + image
    large = image == SHARE_IMG
    return f"""<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{SITE}{path}">
<link rel="alternate" type="application/rss+xml" title="{e(SHOW)}" href="{FEED}">
<meta property="og:site_name" content="{e(SHOW)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:type" content="{og_type}">
<meta property="og:image" content="{e(img_abs)}">
{'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">' if large else ''}
<meta property="og:image:alt" content="{e(image_alt or SHOW)}">
<meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="{'summary_large_image' if large else 'summary_large_image'}">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(description)}">
<meta name="twitter:image" content="{e(img_abs)}">
<meta name="theme-color" content="#F23805">
{('<meta name="recaptcha-site-key" content="%s">' % e(RECAPTCHA_SITE_KEY)) if RECAPTCHA_SITE_KEY else ''}
<link rel="icon" href="/favicon.ico?v=4" sizes="48x48">
<link rel="icon" href="/favicon-192.png?v=4" type="image/png" sizes="192x192">
<link rel="icon" href="/favicon-512.png?v=4" type="image/png" sizes="512x512">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=4">
<link rel="preload" href="/fonts/plus-jakarta-sans-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/inter-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/site.css?v={VERSION}">
{jsonld}
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
"""


def header(active=""):
    links = "".join(
        '<a href="%s"%s>%s</a>' % (href, ' aria-current="page"' if href == active else "", label)
        for href, label in NAV)
    drawer_links = "".join(
        '<a class="drawer-link" href="%s"%s>%s<span aria-hidden="true">→</span></a>' % (
            href, ' aria-current="page"' if href == active else "", label)
        for href, label in NAV + [("/merch/", "Merch"), ("/contact/", "Contact")])
    return f"""<header class="site-header">
 <div class="container header-inner">
  <a class="brand" href="/" aria-label="{e(SHOW)} home">
   <img class="logo" src="/img/im50-logo-sq-132.webp" alt="" width="44" height="44">
   <span class="brand-name">{e(SHOW)}</span>
  </a>
  <nav class="main-nav" aria-label="Main">{links}</nav>
  <div class="header-actions">
   <a class="header-listen" href="/about/#listen">Listen</a>
   <a class="btn btn-primary pill-watch"{ext(YOUTUBE)}>{ICON['youtube']}<span class="short">Watch</span><span class="long">Watch on YouTube</span></a>
   <button class="menu-btn" type="button" aria-controls="drawer" aria-expanded="false" aria-label="Open menu">{ICON['menu']}{ICON['close']}</button>
  </div>
 </div>
</header>
<div class="drawer" id="drawer" aria-hidden="true" inert>
 <nav aria-label="Menu">{drawer_links}</nav>
 <div class="drawer-small"><a href="/about/#listen">Listen on Apple &amp; Spotify</a><a href="/what-the/">What The…</a></div>
 <a class="btn btn-primary"{ext(YOUTUBE)}>{ICON['youtube']} Watch on YouTube</a>
</div>
"""


def footer():
    socials = [
        ("YouTube", YOUTUBE, "youtube"), ("Facebook", FACEBOOK, "facebook"), ("Instagram", INSTAGRAM, "instagram"),
        ("Apple Podcasts", APPLE, "apple"), ("Spotify", SPOTIFY, "spotify"),
    ]
    soc = "".join('<a%s aria-label="%s">%s</a>' % (ext(u), n, ICON[i]) for n, u, i in socials)
    return f"""<footer class="site-footer">
 <div class="container">
  <div class="footer-grid">
   <div class="footer-brand">
    <img class="logo logo-footer" src="/img/im50-logo-sq-168.webp" alt="{e(SHOW)}" width="56" height="56" loading="lazy">
    <p>Honest conversations about turning 50, starting over and what comes next.</p>
    <div class="socials">{soc}</div>
   </div>
   <nav class="footer-nav" aria-label="Footer">
    <h2>Explore</h2>
    <ul>
     <li><a href="/episodes/">Episodes</a></li>
     <li><a href="/about/">About</a></li>
     <li><a href="/guest/">Be a Guest</a></li>
     <li><a href="/contact/?type=media">Media Enquiries</a></li>
     <li><a href="/merch/">Merch</a></li>
     <li><a href="/what-the/">What The…</a></li>
     <li><a href="/contact/">Contact</a></li>
    </ul>
   </nav>
  </div>
  <p class="network">
   <span>Hosted by <a href="https://paulburfitt.com/">Paul Burfitt</a></span>
   <span>Also watch <a href="https://161laps.com/">161 Laps</a></span>
   <span>A <a href="https://64.com.au/">64 Brands</a> Production</span>
  </p>
  <p class="legal">Copyright © 2026 - 64 Brands. All Rights Reserved. This site is protected by reCAPTCHA. The <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">Google Privacy Policy</a> and <a href="https://policies.google.com/terms" target="_blank" rel="noopener noreferrer">Terms of Service</a> apply.</p>
 </div>
</footer>
<script src="/js/site.js?v={VERSION}" defer></script>
</body>
</html>
"""


def page(title, description, path, body, active="", **kw):
    return head(title, description, path, **kw) + header(active) + '<main id="main">\n' + body + "\n</main>\n" + footer()


# ---------------------------------------------------------------- components
def platform_strip():
    links = "".join('<a%s>%s%s</a>' % (ext(u), ICON[i], n) for n, u, i in PLATFORMS)
    links += '<a class="more-apps"%s>More apps / RSS</a>' % ext(MORE_APPS)
    return '<div class="platforms"><span class="label">Find us on</span>%s</div>' % links


def native_url(ep):
    """Where a thumbnail sends people: the YouTube video if there is one, else Apple Podcasts, else Spotify."""
    return ep.get("watch_url") or ep.get("apple") or ep.get("spotify") or YOUTUBE


def native_buttons(ep, cls="chip"):
    out = []
    if ep["has_video"]:
        out.append('<a class="%s %s-yt"%s>%s Watch on YouTube</a>' % (cls, cls, ext(ep["watch_url"]), ICON["youtube"]))
    if ep.get("apple"):
        out.append('<a class="%s %s-dark"%s aria-label="Listen on Apple Podcasts: %s">%s Apple Podcasts</a>' % (cls, cls, ext(ep["apple"]), e(ep["title"]), ICON["apple"]))
    if ep.get("spotify"):
        out.append('<a class="%s %s-dark"%s aria-label="Listen on Spotify: %s">%s Spotify</a>' % (cls, cls, ext(ep["spotify"]), e(ep["title"]), ICON["spotify"]))
    return "".join(out)


def ep_meta(ep):
    bits = ["<strong>Episode %d</strong>" % ep["number"], fmt_date(ep["date"])]
    if ep.get("duration"):
        bits.append(fmt_duration(ep["duration"]))
    return " · ".join(bits)


def thumb(ep, lazy=True):
    label = "Video + Audio" if ep["has_video"] else "Audio"
    dest = "YouTube" if ep["has_video"] else ("Apple Podcasts" if ep.get("apple") else "Spotify")
    return (f'<a class="thumb"{ext(native_url(ep))} aria-label="{"Watch" if ep["has_video"] else "Listen to"} {e(ep["title"])} on {dest}">'
            f'<img src="{e(ep["thumbnail"])}" alt="" width="734" height="413"{" loading=\"lazy\"" if lazy else ""}>'
            f'<span class="play">{ICON["play"]}</span><span class="badge-media">{label}</span></a>')


def ep_card(ep, heading="h3", lazy=True):
    actions = ['<div class="chips">%s</div>' % native_buttons(ep),
               '<div class="card-links"><a class="more"%s>More apps / RSS</a><a class="notes" href="%s">Episode Notes →</a></div>' % (ext(MORE_APPS), ep["url"])]
    guest = '<p class="ep-guest">with %s</p>' % e(ep["guest"]) if ep.get("guest") else '<p class="ep-guest">Paul Burfitt, solo</p>'
    search = " ".join([ep["title"], ep.get("guest") or "", ep["summary"], ep["description"]])
    return f"""<li class="ep-card" data-cats="{' '.join(ep['cats'])}" data-search="{e(search)}">
 {thumb(ep, lazy=lazy)}
 <div class="ep-body">
  <p class="ep-meta">{ep_meta(ep)}</p>
  <{heading}><a href="{ep['url']}">{e(ep['title'])}</a></{heading}>
  {guest}
  <p class="ep-summary">{e(ep['summary'])}</p>
 </div>
 <div class="ep-actions">{''.join(actions)}</div>
</li>"""


def filters():
    return '<div class="filters" role="group" aria-label="Filter episodes">%s</div>' % "".join(
        '<button class="filter" type="button" data-filter="%s" aria-pressed="%s">%s</button>' % (
            key, "true" if key == "all" else "false", label) for key, label in CATEGORIES)


EMPTY = '<div class="empty-note" hidden><p data-msg>No episodes match that yet.</p><a class="btn btn-primary"%s>%s Subscribe on YouTube</a></div>' % (ext(YOUTUBE_SUB), ICON["youtube"])


def subscribe_form(idp="sub"):
    return f"""<form class="form" data-endpoint="/api/subscribe" data-success="You’re on the list. We’ll let you know when new episodes drop." novalidate>
   <div class="form-row">
    <div class="field"><label for="{idp}-name">First name</label><input id="{idp}-name" name="first_name" type="text" autocomplete="given-name" required maxlength="80"></div>
    <div class="field"><label for="{idp}-email">Email</label><input id="{idp}-email" name="email" type="email" autocomplete="email" inputmode="email" required maxlength="200"></div>
   </div>
   <div class="hp" aria-hidden="true"><label for="{idp}-web">Leave this empty</label><input id="{idp}-web" name="website" type="text" tabindex="-1" autocomplete="off"></div>
   <button class="btn btn-blue" type="submit">Subscribe</button>
   <p class="form-micro">No spam—just new episode drops. Unsubscribe anytime.</p>
   <p class="form-status" role="status" aria-live="polite"></p>
  </form>"""


# ---------------------------------------------------------------- pages
def build_home(eps):
    latest = eps[0]
    watch_latest = latest["url"] if latest["has_video"] else YOUTUBE
    watch_attr = (' href="%s"' % latest["url"]) if latest["has_video"] else ext(YOUTUBE)
    cards = "\n".join(ep_card(x) for x in eps[:6])
    body = f"""
<section class="hero">
 <div class="container hero-grid">
  <p class="eyebrow eyebrow-pill">New episodes weekly • YouTube &amp; Podcast</p>
  <h1>Honest conversations about turning 50, starting over, and what comes next.</h1>
  <div class="hero-mcard">
   <img src="/img/paul-host-4x3.jpg" alt="Paul Burfitt, host of {e(SHOW)}" width="734" height="551" fetchpriority="high">
   <a class="mcard-badge"{ext(native_url(latest))}>
    <span class="play">{ICON['play']}</span>
    <span><span class="k">Latest · Episode {latest['number']}</span><strong>{e(latest.get('guest') or latest['title'])}</strong></span>
   </a>
  </div>
  <div class="btn-row hero-ctas">
   <a class="btn btn-primary"{watch_attr}>{ICON['play']} Watch Latest Episode</a>
   <details class="listen-menu">
    <summary class="btn btn-outline">{ICON['headphones']} Listen on Apple &amp; Spotify</summary>
    <div class="listen-pop">
     <a{ext(latest.get('apple') or APPLE)}>{ICON['apple']} Apple Podcasts</a>
     <a{ext(latest.get('spotify') or SPOTIFY)}>{ICON['spotify']} Spotify</a>
     <a class="pop-more"{ext(MORE_APPS)}>More apps / RSS</a>
    </div>
   </details>
  </div>
  <p class="lede">No gurus. No life-coach clichés. Just real chats with everyday people, business owners, and familiar faces about work, health, family, and figuring out the second half.</p>
  {platform_strip()}
  <div class="hero-visual">
   <figure class="portrait" style="margin:0"><img src="/img/paul-host.jpg" alt="Paul Burfitt, host of {e(SHOW)}" width="437" height="547" loading="lazy"></figure>
   <a class="latest-card"{ext(native_url(latest))}>
    <span class="thumb"><img src="{e(latest['thumbnail'])}" alt="" width="734" height="413" loading="lazy"><span class="play">{ICON['play']}</span></span>
    <span>
     <p class="kicker">Latest · Episode {latest['number']}</p>
     <h3>{e(latest.get('guest') or latest['title'])}</h3>
     <p>{e(latest['title'] if latest.get('guest') else fmt_date(latest['date']))}</p>
    </span>
   </a>
  </div>
 </div>
</section>

<section class="section" style="padding-top:0" aria-labelledby="latest-heading" data-episode-list>
 <div class="container">
  <div class="section-head">
   <h2 id="latest-heading" class="rule">Latest Episodes</h2>
   {filters()}
  </div>
  <ul class="ep-grid">
{cards}
  </ul>
  {EMPTY}
  <div class="section-foot"><a class="btn btn-outline" href="/episodes/">All episodes →</a></div>
 </div>
</section>

<section class="section band-navy" aria-labelledby="about-show-heading">
 <div class="container">
  <p class="eyebrow">What the show is about</p>
  <h2 id="about-show-heading">Fifty isn’t the finish line. It’s the halftime talk.</h2>
  <div class="feature-grid">
   <article class="feature"><h3>Work &amp; Reinvention</h3><p>Selling businesses, changing careers, or wondering what you actually want to do for the next twenty years.</p></article>
   <article class="feature"><h3>Health, Family &amp; Reality Checks</h3><p>The stuff that sneaks up on you: ageing parents, grown-up kids, looking after yourself, and keeping perspective.</p></article>
   <article class="feature"><h3>Stories Worth Sharing</h3><p>Everyday Aussies and interesting guests who have lived a bit, learned a few lessons, and can tell a good yarn without taking themselves too seriously.</p></article>
  </div>
 </div>
</section>

<section class="section" aria-labelledby="host-heading">
 <div class="container host-grid">
  <figure class="portrait" style="margin:0"><img src="/img/paul-candid.jpg" alt="Paul Burfitt" width="437" height="547" loading="lazy"></figure>
  <div>
   <p class="eyebrow">Your host</p>
   <h2 id="host-heading" class="rule">G’day, I’m Paul Burfitt.</h2>
   <p class="lede">I’ve spent more than 30 years in business, motorsport and building brands, and these days I’m based in the Whitsundays in Queensland.</p>
   <p>Hitting 50 sparked a simple idea: sit down with interesting people and have the real conversations most of us only have over a coffee or a drink. No script and no expert panel. Just honest chats about what comes next.</p>
   <a class="text-link" href="https://paulburfitt.com/">More about Paul →</a>
  </div>
 </div>
</section>

<section class="section" style="padding-top:0" aria-label="Get involved">
 <div class="container convert-grid">
  <div class="card card-orange">
   <h2 style="font-size:clamp(1.4rem,1.2rem + 1vw,1.9rem)">Got a story worth telling?</h2>
   <p>Everyday people, founders and experts: if you’ve got a 50-something story, a big change or a lesson learned the hard way, Paul would love to hear it.</p>
   <a class="btn btn-primary" href="/guest/">Apply to Be a Guest →</a>
  </div>
  <div class="card card-blue" id="subscribe">
   <h2 style="font-size:clamp(1.4rem,1.2rem + 1vw,1.9rem)">Never miss an episode</h2>
   <p>Get an email when a new episode drops.</p>
   {subscribe_form()}
  </div>
 </div>
</section>
"""
    title = "The I’M 50! Show with Paul Burfitt | Honest conversations about turning 50"
    desc = "Honest conversations about turning 50, starting over and what comes next. Watch on YouTube or listen on Apple Podcasts, Spotify and Acast. Hosted by Paul Burfitt."
    write("index.html", page(title, desc, "/", body, jsonld=ld(WEBSITE, ORG, PERSON, SERIES)))


def build_archive(eps):
    cards = "\n".join(ep_card(x) for x in eps)
    body = f"""
<section class="page-head">
 <div class="container">
  <p class="eyebrow">Video &amp; Podcast</p>
  <h1>Episodes</h1>
  <p class="lede">Every conversation so far. Watch on YouTube, or listen right here and on Apple Podcasts, Spotify and Acast.</p>
 </div>
</section>
<section class="section" style="padding-top:0" data-episode-list>
 <div class="container">
  <div class="section-head section-head--search">
   <label class="search"><span class="visually-hidden">Search episodes</span>{ICON['search']}<input type="search" placeholder="Search episodes, guests, topics" autocomplete="off"></label>
   {filters()}
  </div>
  <ul class="ep-grid">
{cards}
  </ul>
  {EMPTY}
 </div>
</section>
"""
    items = [{"@type": "ListItem", "position": i + 1, "url": SITE + x["url"], "name": x["title"]} for i, x in enumerate(eps)]
    write("episodes/index.html", page(
        "Episodes | The I’M 50! Show",
        "All episodes of The I’M 50! Show with Paul Burfitt: honest conversations about turning 50, work, family, health and starting over.",
        "/episodes/", body, active="/episodes/",
        jsonld=ld(SERIES, {"@type": "ItemList", "@id": SITE + "/episodes/#list", "itemListElement": items})))


def build_episode(ep, eps):
    slug = ep["slug"]
    with open(os.path.join(CONTENT, "transcripts", slug + ".html"), encoding="utf-8") as f:
        transcript = f.read()
    # Video
    video = ""
    if ep["has_video"]:
        video = (f'<div class="video-wrap"><button class="yt-facade" type="button" data-id="{e(ep["youtube_id"])}" '
                 f'aria-label="Play video: {e(ep["title"])}"><img src="https://i.ytimg.com/vi/{e(ep["youtube_id"])}/hqdefault.jpg" alt="" '
                 f'width="480" height="360"><span class="play">{ICON["play"]}</span></button></div>')
    yt_href = ep["watch_url"] if ep["has_video"] else YOUTUBE_SUB
    yt_label = "Watch &amp; Subscribe on YouTube" if ep["has_video"] else "Subscribe on YouTube"
    listen = []
    if ep.get("apple"):
        listen.append('<a class="cta-btn cta-light"%s>%s Listen on Apple Podcasts</a>' % (ext(ep["apple"]), ICON["apple"]))
    if ep.get("spotify"):
        listen.append('<a class="cta-btn cta-light"%s>%s Listen on Spotify</a>' % (ext(ep["spotify"]), ICON["spotify"]))
    player = f"""<div class="player-card" id="listen">
    <iframe src="{e(ep['acast_embed'])}" title="Listen: {e(ep['title'])}" loading="lazy" scrolling="no"></iframe>
   </div>
   <div class="cta-bar">
    <p class="cta-copy"><strong>Enjoying the show?</strong> Watch, like and subscribe on YouTube, or follow on your podcast app. It really helps.</p>
    <div class="cta-btns">
     <a class="cta-btn cta-yt"{ext(yt_href)}>{ICON['youtube']} {yt_label}</a>
     {''.join(listen)}
    </div>
    <p class="cta-more"><a{ext(MORE_APPS)}>More apps / RSS</a> · Overcast, Pocket Casts, Amazon Music and more</p>
   </div>"""
    take = "".join("<li>%s</li>" % e(t) for t in ep.get("takeaways") or [])
    takeaways = f'<section class="ep-section" aria-labelledby="take-h"><h2 id="take-h">Key takeaways</h2><ul class="takeaways">{take}</ul></section>' if take else ""
    chapters = ""
    if ep.get("chapters"):
        rows = []
        for c in ep["chapters"]:
            secs = sum(int(p) * 60 ** i for i, p in enumerate(reversed(c["t"].split(":"))))
            href = (ep["watch_url"] + "&t=%ds" % secs) if ep["has_video"] else "#listen"
            rows.append(f'<li><a href="{e(href)}" data-seek="{secs}"{" target=\"_blank\" rel=\"noopener\"" if ep["has_video"] else ""}><span class="t">{e(c["t"])}</span><span>{e(c["title"])}</span></a></li>')
        chapters = f'<section class="ep-section" aria-labelledby="ch-h"><h2 id="ch-h">Chapters</h2><ol class="chapters">{"".join(rows)}</ol></section>'
    others = [x for x in eps if x["slug"] != slug][:3]
    more = "".join(
        f'<li><a href="{x["url"]}"><span class="thumb"><img src="{e(x["thumbnail"])}" alt="" width="734" height="413" loading="lazy"></span><span>{e(x["title"])}</span></a></li>'
        for x in others)
    guest_line = ('with <strong>%s</strong>' % e(ep["guest"])) if ep.get("guest") else "Paul Burfitt, solo"
    body = f"""
<article>
 <section class="page-head ep-head">
  <div class="container">
   <p class="crumbs"><a href="/episodes/">Episodes</a> / Episode {ep['number']}</p>
   <p class="ep-meta">{ep_meta(ep)}</p>
   <h1>{e(ep['title'])}</h1>
   <p class="lede">{guest_line}. {e(plain(ep['lede']))}</p>
  </div>
 </section>
 <div class="container ep-layout">
  <div class="ep-main">
   {video}
   {player if not video else '<div style="margin-top:16px">' + player + '</div>'}
   <section class="ep-section prose" aria-labelledby="about-h">
    <h2 id="about-h">About this episode</h2>
    {ep['about_html']}
   </section>
   {takeaways}
   {chapters}
   <section class="ep-section" id="transcript" aria-labelledby="tr-h">
    <h2 id="tr-h">Transcript</h2>
    <details class="transcript">
     <summary>Read the full transcript</summary>
     <div class="transcript-tools">
      <label class="search" style="max-width:340px"><span class="visually-hidden">Search the transcript</span>{ICON['search']}<input type="search" placeholder="Search the transcript" autocomplete="off"></label>
      <button class="btn btn-outline" type="button" data-next hidden style="min-height:44px;padding:8px 16px">Next match</button>
      <span class="count" aria-live="polite"></span>
     </div>
     <div class="transcript-body">
{transcript}
     </div>
    </details>
   </section>
  </div>
  <aside class="ep-aside">
   <div class="aside-card">
    <h3>Never miss an episode</h3>
    <p>Subscribe on YouTube, or follow on your favourite podcast app.</p>
    <a class="btn btn-primary" style="width:100%"{ext(YOUTUBE_SUB)}>{ICON['youtube']} Subscribe</a>
   </div>
   <div class="aside-card">
    <h3>More episodes</h3>
    <ul class="more-list">{more}</ul>
   </div>
   <div class="aside-card">
    <h3>Got a story worth telling?</h3>
    <p>Paul’s always keen to hear from people with a 50-something story.</p>
    <a class="text-link" href="/guest/">Be a guest →</a>
   </div>
  </aside>
 </div>
</article>
"""
    url = SITE + ep["url"]
    node = {
        "@type": "PodcastEpisode",
        "@id": url + "#episode",
        "name": ep["title"],
        "episodeNumber": ep["number"],
        "description": ep["description"],
        "url": url,
        "datePublished": ep["date"],
        "duration": ep.get("duration"),
        "image": SITE + ep["image"],
        "author": {"@id": SITE + "/#paul-burfitt"},
        "partOfSeries": {"@id": SITE + "/#podcast"},
        "associatedMedia": {"@type": "AudioObject", "contentUrl": ep["audio"], "encodingFormat": "audio/mpeg", "duration": ep.get("duration")},
        "hasPart": {"@type": "WebPageElement", "@id": url + "#transcript", "name": "Transcript", "cssSelector": "#transcript"},
        "sameAs": [u for u in (ep.get("spotify"), ep.get("apple"), ep.get("watch_url")) if u],
    }
    if ep.get("guest"):
        node["contributor"] = {"@type": "Person", "name": ep["guest"]}
    nodes = [node]
    if ep["has_video"]:
        nodes.append({
            "@type": "VideoObject",
            "@id": url + "#video",
            "name": ep["title"],
            "description": ep["description"],
            "thumbnailUrl": "https://i.ytimg.com/vi/%s/maxresdefault.jpg" % ep["youtube_id"],
            "uploadDate": ep.get("video_date") or ep["date"],
            "embedUrl": "https://www.youtube.com/embed/%s" % ep["youtube_id"],
            "contentUrl": ep["watch_url"],
            "duration": ep.get("video_duration") or ep.get("duration"),
        })
        node["video"] = {"@id": url + "#video"}
    title = "%s | %s" % (ep["title"], SHOW)
    write("episodes/%s/index.html" % slug, page(
        title, ep["description"][:300], ep["url"], body, active="/episodes/",
        image=ep["image"], image_alt=ep["title"], og_type="article",
        jsonld=ld(SERIES, PERSON, *nodes)))


def build_about():
    plat = "".join('<a%s>%s %s</a>' % (ext(u), ICON[i], n) for n, u, i in PLATFORMS)
    body = f"""
<section class="page-head">
 <div class="container">
  <p class="eyebrow">About the show</p>
  <h1>Where did the last 20 years go?</h1>
  <p class="lede">That’s the question that started {e(SHOW)}.</p>
 </div>
</section>
<section class="section" style="padding-top:0">
 <div class="container host-grid" style="align-items:start">
  <figure class="portrait" style="margin:0"><img src="/img/paul-host.jpg" alt="Paul Burfitt" width="437" height="547" loading="lazy"></figure>
  <div class="prose">
   <p>One minute you’re working, raising kids and dealing with the everyday stuff. The next, you wake up and you’re 50.</p>
   <p>It’s a strange stage of life. The kids need you less, your parents need you more, and plenty of us are quietly wondering what comes next.</p>
   <p>So Paul Burfitt started a show. He sits down with everyday people, business owners and familiar faces for honest conversations about work, family, health, money, starting over and what actually matters in the second half. No gurus, no life-coach clichés, no script.</p>
   <p>The show is made in Queensland, Australia, for anyone, anywhere, who’s hit this stage of life and wants a real conversation about it. It’s a 64 Brands production.</p>
   <p><a class="text-link" href="https://paulburfitt.com/">More about Paul →</a></p>

   <h2 id="listen">Watch and listen</h2>
   <p>Episodes go out as video on YouTube and as an audio podcast on all the usual apps.</p>
   <div class="listen-links">{plat}</div>
   <p style="margin-top:16px"><a class="btn btn-primary"{ext(YOUTUBE_SUB)}>{ICON['youtube']} Subscribe on YouTube</a></p>

   <h2 id="more-apps">More apps / RSS</h2>
   <p>Use Overcast, Pocket Casts, Castro or another app? Search for <strong>The I’M 50! Show</strong> in your app, or paste our RSS feed into it.</p>
   <div class="rss-box">
    <label for="rss-url" class="visually-hidden">RSS feed address</label>
    <input id="rss-url" type="text" value="{FEED}" readonly>
    <button class="btn btn-blue" type="button" data-copy="#rss-url">Copy RSS</button>
   </div>
   <p class="rss-note" aria-live="polite"></p>
   <div class="listen-links"><a{ext(AMAZON)}>{ICON['headphones']} Amazon Music</a><a{ext(ACAST)}>{ICON['acast']} Acast</a></div>

   <h2>Get new episodes by email</h2>
   {subscribe_form("about")}

   <h2>Press &amp; media</h2>
   <p>For interviews, media enquiries and partnerships, use the <a href="/contact/?type=media">contact form</a>.</p>
   <p>Want to come on the show? <a href="/guest/">Get in touch here</a>.</p>
  </div>
 </div>
</section>
"""
    about_page = {"@type": "AboutPage", "@id": SITE + "/about/#page", "url": SITE + "/about/", "name": "About " + SHOW, "about": {"@id": SITE + "/#podcast"}}
    write("about/index.html", page(
        "About | The I’M 50! Show with Paul Burfitt",
        "About The I’M 50! Show: honest conversations about turning 50 and what comes next, hosted by Paul Burfitt from Queensland, Australia. How to watch, listen and get in touch.",
        "/about/", body, active="/about/", jsonld=ld(SERIES, PERSON, ORG, about_page)))


def build_guest():
    body = f"""
<section class="page-head">
 <div class="container">
  <p class="eyebrow">Be a guest</p>
  <h1>Got a story worth telling?</h1>
  <p class="lede">The show is built on real conversations with everyday people, founders and experts. If you’ve got a 50-something story, Paul would love to hear it.</p>
 </div>
</section>
<section class="section" style="padding-top:0">
 <div class="container">
  <div class="convert-grid" style="align-items:start">
   <div class="prose">
    <h2 style="margin-top:0">Who we’re looking for</h2>
    <ul>
     <li>People who’ve started over: new careers, new businesses, new chapters.</li>
     <li>Anyone dealing with the real stuff: ageing parents, grown-up kids, health, money.</li>
     <li>Founders and business owners with lessons learned the hard way.</li>
     <li>People with a good yarn who don’t take themselves too seriously.</li>
    </ul>
    <h2>What it’s like</h2>
    <p>A relaxed chat of about 45 minutes. No script and no homework. Just an honest conversation.</p>
    <p>Send through a few lines about your story. If it’s a fit, Paul will get in touch to sort out the details.</p>
   </div>
   <div class="card card-orange">
    <h2 style="font-size:clamp(1.4rem,1.2rem + 1vw,1.9rem)">Get in touch</h2>
    <form class="form" data-endpoint="/api/guest" data-success="Thanks! Paul will be in touch." novalidate>
     <div class="field"><label for="g-name">Name</label><input id="g-name" name="name" type="text" autocomplete="name" required maxlength="120"></div>
     <div class="field"><label for="g-email">Email</label><input id="g-email" name="email" type="email" autocomplete="email" inputmode="email" required maxlength="200"></div>
     <div class="field"><label for="g-location">Where are you based?</label><input id="g-location" name="location" type="text" autocomplete="address-level2" maxlength="120"></div>
     <div class="field"><label for="g-story">What’s your 50+ story or topic?</label><textarea id="g-story" name="story" required maxlength="4000"></textarea></div>
     <div class="field"><label for="g-link">Social or website link <span class="hint">(optional)</span></label><input id="g-link" name="link" type="text" inputmode="url" autocomplete="url" maxlength="300" placeholder="instagram.com/you"></div>
     <div class="hp" aria-hidden="true"><label for="g-web">Leave this empty</label><input id="g-web" name="website" type="text" tabindex="-1" autocomplete="off"></div>
     <button class="btn btn-primary" type="submit">Send</button>
     <p class="form-status" role="status" aria-live="polite"></p>
    </form>
   </div>
  </div>
 </div>
</section>
"""
    write("guest/index.html", page(
        "Be a Guest | The I’M 50! Show",
        "Got a 50-something story worth telling? Get in touch to be a guest on The I’M 50! Show with Paul Burfitt.",
        "/guest/", body, active="/guest/", jsonld=ld(SERIES)))


def build_simple_pages():
    """Merch, What The..., Contact: body copy from content/pages."""
    pages = [
        ("merch", "Merch", "Merch | The I’M 50! Show", "Merch from The I’M 50! Show.", "noindex, follow"),
        ("what-the", "What The…", "What The… | The I’M 50! Show", "What The I’M 50! Show is all about, with host Paul Burfitt.", "index, follow"),
        ("contact", "Contact", "Contact | The I’M 50! Show", "Get in touch with The I’M 50! Show and host Paul Burfitt.", "index, follow"),
    ]
    for slug, _, title, desc, robots in pages:
        p = os.path.join(CONTENT, "pages", slug + ".html")
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            body = f.read()
        body = re.sub(r"\{\{subscribe:(\w+)\}\}", lambda m: subscribe_form(m.group(1)), body)
        body = body.replace("{{platforms}}", '<div class="listen-links">%s</div>' % "".join(
            '<a%s>%s %s</a>' % (ext(u), ICON[i], n) for n, u, i in PLATFORMS))
        write("%s/index.html" % slug, page(title, desc, "/%s/" % slug, body, robots=robots))


def build_404():
    body = f"""
<section class="page-head">
 <div class="container">
  <p class="eyebrow">404</p>
  <h1>Where the bloody hell did that page go?</h1>
  <p class="lede">It’s not here. Maybe it moved, maybe it never existed. Either way, try one of these.</p>
  <div class="btn-row" style="margin-top:24px">
   <a class="btn btn-primary" href="/episodes/">Browse episodes</a>
   <a class="btn btn-outline" href="/">Home</a>
  </div>
 </div>
</section>
<div style="height:var(--section)"></div>
"""
    write("404.html", page("Page not found | " + SHOW, "This page couldn’t be found.", "/404.html", body, robots="noindex, follow"))


def build_sitemap(eps):
    today = date.today().isoformat()
    urls = [("/", today), ("/episodes/", eps[0]["date"] if eps else today), ("/about/", today), ("/guest/", today),
            ("/what-the/", today), ("/contact/", today)]
    urls += [(x["url"], x["date"]) for x in eps]
    rows = "\n".join("  <url><loc>%s%s</loc><lastmod>%s</lastmod></url>" % (SITE, u, d) for u, d in urls)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % rows)


def build_llms(eps):
    lines = [
        "# The I’M 50! Show",
        "",
        "> Honest conversations about turning 50, starting over and what comes next. Hosted by Paul Burfitt from Queensland, Australia, for a global audience. A 64 Brands production. Formerly known as Fi50 and F*CK! I’M 50.",
        "",
        "Watch on YouTube (%s) or listen on Apple Podcasts (%s), Spotify (%s) and Acast (%s)." % (YOUTUBE, APPLE, SPOTIFY, ACAST),
        "",
        "## Pages",
        "- [Home](%s/): latest episodes and what the show is about" % SITE,
        "- [Episodes](%s/episodes/): every episode with notes and full transcripts" % SITE,
        "- [About](%s/about/): the story of the show, where to watch and listen, media contact" % SITE,
        "- [Be a Guest](%s/guest/): how to pitch a conversation" % SITE,
        "",
        "## Episodes",
    ]
    for x in eps:
        lines.append("- [%s](%s%s): %s" % (x["title"], SITE, x["url"], x["summary"]))
    lines += ["", "## Contact", "Media, partnerships and general enquiries: use the contact form at %s%s" % (SITE, CONTACT_PAGE), ""]
    write("llms.txt", "\n".join(lines))


def main():
    eps = load_episodes()
    build_home(eps)
    build_archive(eps)
    for ep in eps:
        build_episode(ep, eps)
    build_about()
    build_guest()
    build_simple_pages()
    build_404()
    build_sitemap(eps)
    build_llms(eps)
    print("Built %d episodes and pages into %s" % (len(eps), PUBLIC))


if __name__ == "__main__":
    main()
