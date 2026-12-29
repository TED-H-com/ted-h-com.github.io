#!/usr/bin/env python3
"""Render the Experience page of the project hub from kit/experience.json.

kit/experience.json is produced outside this repository from the same text blocks
that fill the LinkedIn profile, so the two cannot drift apart. This module only
lays the data out with the hub's own page shell and vocabulary.
"""
from __future__ import annotations

import html
import json

import render as R

CSP = ("default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:; "
       "base-uri 'none'; form-action 'none'")

# The through-line drawing in two arrangements: side by side for wide screens,
# stacked for narrow ones, both in kit/experience/. experience.css shows one of the two.
# File, width, height.
DRAWINGS = {
    "xp-wide": ("throughline-{lang}.svg", 1120, 520),
    "xp-stacked": ("throughline-narrow-{lang}.svg", 360, 966),
}
DRAWING_FILES = [name.format(lang=lang) for name, _, _ in DRAWINGS.values() for lang in ("en", "zh")]


def blocks(body: dict, cls: str = "xp-body") -> str:
    """One block list per language: paragraphs and bullet lists, escaped."""
    out = []
    for lang, extra in (("en", ""), ("zh", ' lang="zh-Hant"')):
        parts = []
        for b in body[lang]:
            if "p" in b:
                parts.append(f"<p>{html.escape(b['p'])}</p>")
            else:
                parts.append("<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in b["ul"]) + "</ul>")
        out.append(f'<div class="{cls} lang-{lang}"{extra}>{"".join(parts)}</div>')
    return "".join(out)


def per_lang(href, label: dict, cls: str = "") -> str:
    if R.is_bi(href):
        return R.anchor({"href": href, "label": label}, cls)
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{R.href(href)}">{R.bi(label)}</a>'


def render_experience(hub: dict, xp: dict, site_root: str) -> str:
    name = hub["name"]
    url = f"{site_root}/experience/"
    title = {lang: f'{name} · {R.text_of(xp["title"], lang)}' for lang in ("en", "zh")}
    desc = {lang: R.text_of(xp["headline"], lang) for lang in ("en", "zh")}

    nav = "".join(
        f'<a href="#{anchor}">{R.bi(label)}</a>' for anchor, label in (
            ("about", xp["about"]["heading"]),
            ("experience", xp["experience"]["heading"]),
            ("projects", xp["projects"]["heading"]),
            ("writing", xp["writing"]["heading"]),
        )
    ) + f'<a href="../">{R.bi({"en": "Project directory", "zh": "專案目錄"})}</a>'

    glance = "".join(
        f'<a class="stack-card xp-glance" href="#{e["id"]}"><span class="stack-icon">{i:02d}</span>'
        f'<span>{R.bi(e["org"], "strong")}<small>{R.bi(e["glance"])}</small></span>'
        f'<span class="stack-status">{R.bi(e["years"])}</span></a>'
        for i, e in enumerate(xp["experience"]["entries"], 1)
    )
    links = "".join(per_lang(l["href"], l["label"], "button button-secondary") for l in xp["links"][:2])
    hero = (
        '<section class="hero xp-hero" id="top"><div class="hero-copy">'
        f'<div class="eyebrow">{R.bi(xp["title"])}</div>'
        f'<h1 class="xp-name">{html.escape(xp["name"])}</h1>'
        f'{R.bi(xp["headline"], "p")}'
        f'<div class="xp-location">{R.bi(xp["location"])}</div>'
        f'<div class="button-row"><a class="button button-primary" href="#experience">{R.bi(xp["experience"]["heading"])}</a>{links}</div>'
        '</div><div class="visual-wrap"><div class="panel">'
        f'<div class="panel-top"><span>{R.bi({"en": "Career at a glance", "zh": "經歷一覽"})}</span>'
        f'<span class="live-dot">{R.bi({"en": "2010 to present", "zh": "2010 年至今"})}</span></div>'
        f'<div class="stack">{glance}</div></div></div></section>'
    )

    about = (
        '<section class="tinted"><div class="section xp-section" id="about">'
        f'{R.heading({"title": xp["about"]["heading"]})}'
        '<div class="xp-prose">' + "".join(R.bi(p, "p") for p in xp["about"]["body"]) + "</div></div></section>"
    )

    th = xp["throughline"]
    figure = (
        '<section><div class="section xp-section" id="throughline">'
        f'{R.heading({"title": th["heading"], "intro": th["lead"]})}'
        '<figure class="xp-figure">' + "".join(
            f'<div class="{cls}">' + "".join(
                f'<img class="lang-{lang}" src="{DRAWINGS[cls][0].format(lang=lang)}" width="{DRAWINGS[cls][1]}" '
                f'height="{DRAWINGS[cls][2]}" alt="{R.attr(th["alt"][lang])}">' for lang in ("en", "zh")
            ) + "</div>" for cls in DRAWINGS
        ) + '</figure><ul class="xp-points">' + "".join(R.bi(p, "li") for p in th["points"]) + "</ul></div></section>"
    )

    orgs = []
    for e in xp["experience"]["entries"]:
        roles = "".join(
            f'<div class="xp-role" id="{R.href(r["id"])}">{R.bi(r["title"], "h4")}'
            f'<div class="xp-meta">{R.bi(r["period"])}</div>{blocks(r["body"])}</div>'
            for r in e["roles"]
        )
        orgs.append(
            f'<article class="xp-org" id="{R.href(e["id"])}"><header class="xp-org-head">{R.bi(e["org"], "h3")}'
            f'<div class="xp-meta">{R.bi(e["period"])}<span class="xp-dot">·</span>{R.bi(e["location"])}</div></header>'
            f'<div class="xp-roles">{roles}</div></article>'
        )
    experience = (
        '<section class="tinted"><div class="section xp-section" id="experience">'
        f'{R.heading({"title": xp["experience"]["heading"]})}{"".join(orgs)}</div></section>'
    )

    groups = []
    for g in xp["projects"]["groups"]:
        items = []
        for it in g["items"]:
            meta = R.bi(it["period"])
            if it.get("role"):
                meta += f'<span class="xp-dot">·</span>{R.bi(it["role"])}'
            more = ""
            if it.get("href"):
                label = {"en": "Open →", "zh": "前往 →"}
                more = f'<p class="xp-more">{per_lang(it["href"], label)}</p>'
            items.append(
                f'<details class="xp-project"><summary>{R.bi(it["name"], "span", "xp-pname")}'
                f'<span class="xp-meta">{meta}</span></summary>{blocks(it["body"])}{more}</details>'
            )
        groups.append(f'<div class="xp-pgroup" id="{R.href(g["id"])}">{R.bi(g["title"], "h3")}{"".join(items)}</div>')
    projects = (
        '<section><div class="section xp-section" id="projects">'
        f'{R.heading({"title": xp["projects"]["heading"], "intro": xp["projects"]["lead"]})}{"".join(groups)}</div></section>'
    )

    edu = "".join(
        f'<article class="xp-item">{R.bi(it["degree"], "h3")}<div class="xp-meta">{R.bi(it["school"])}'
        f'<span class="xp-dot">·</span>{R.bi(it["period"])}</div>{blocks(it["body"])}</article>'
        for it in xp["education"]["items"]
    )
    education = (
        '<section class="tinted"><div class="section xp-section" id="education">'
        f'{R.heading({"title": xp["education"]["heading"]})}{edu}</div></section>'
    )

    essays = "".join(
        '<li class="xp-essay">'
        + per_lang({"en": f'https://www.ted-h.com/blog/my-thoughts-1/{it["slug"]}',
                    "zh": f'https://www.ted-h.com/zh_TW/blog/my-thoughts-1/{it["slug"]}'}, it["title"], "xp-essay-title")
        + f'<div class="xp-meta">{R.bi(it["date"])}</div>{R.bi(it["sub"], "p")}</li>'
        for it in xp["writing"]["items"]
    )
    writing = (
        '<section><div class="section xp-section" id="writing">'
        f'{R.heading({"title": xp["writing"]["heading"]})}<ul class="xp-essays">{essays}</ul></div></section>'
    )

    svc = "".join(
        f'<article class="xp-item">{R.bi(it["title"], "h3")}<div class="xp-meta">{R.bi(it["org"])}'
        + (f'<span class="xp-dot">·</span>{R.bi(it["period"])}' if it.get("period") else "")
        + f'</div>{blocks(it["body"]) if it.get("body") else ""}</article>'
        for it in xp["service"]["items"]
    )
    service = (
        '<section class="tinted"><div class="section xp-section" id="service">'
        f'{R.heading({"title": xp["service"]["heading"]})}{svc}</div></section>'
    )

    chips = "".join(R.bi(c, "li") for c in xp["competencies"]["items"])
    competencies = (
        '<section><div class="section xp-section" id="competencies">'
        f'{R.heading({"title": xp["competencies"]["heading"]})}<ul class="xp-chips">{chips}</ul></div></section>'
    )

    body = "\n".join([hero, about, figure, experience, projects, education, writing, service, competencies])
    ld = {
        "@context": "https://schema.org", "@type": "ProfilePage", "name": title["en"], "url": url,
        "mainEntity": {"@type": "Person", "name": "Ted Huang", "url": "https://www.ted-h.com",
                       "description": desc["en"],
                       "sameAs": ["https://www.linkedin.com/in/teddashh", "https://github.com/teddashh"]},
    }
    footer_links = "".join(R.anchor(l) for l in hub.get("links", []))
    return f"""<!doctype html>
<!-- Generated from kit/experience.json by kit/render_experience.py. Edit the source text, then re-render. -->
<html lang="en" data-lang="en" data-title-en="{R.attr(title['en'])}" data-title-zh="{R.attr(title['zh'])}" data-desc-en="{R.attr(desc['en'])}" data-desc-zh="{R.attr(desc['zh'])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="theme-color" content="{R.palette_of(hub)['ink']}">
<title>{html.escape(title['en'])}</title>
<meta name="description" content="{R.attr(desc['en'])}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{url}">
<link rel="alternate" hreflang="zh-Hant" href="{url}?lang=zh-TW">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="profile">
<meta property="og:title" content="{R.attr(title['en'])}">
<meta property="og:description" content="{R.attr(desc['en'])}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../styles.css">
<script src="../lang.js"></script>
<script src="../app.js" defer></script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body class="xp-page">
<a class="skip-link" href="#main">{R.bi({"en": "Skip to content", "zh": "跳到主要內容"})}</a>
<header class="site-header"><div class="header-inner">
<a class="brand" href="../"><img src="../logo.svg" alt="" width="36" height="36"><span>{html.escape(name)}</span></a>
<button class="menu-button" type="button" aria-expanded="false" aria-controls="site-navigation">{R.bi({"en": "Menu", "zh": "選單"})}</button>
<nav class="site-nav" id="site-navigation" aria-label="Primary">
{nav}
<div class="language-switch" role="group" aria-label="Language / 語言"><button type="button" data-language="en" aria-pressed="true">EN</button><button type="button" data-language="zh" aria-pressed="false">繁中</button></div>
<a class="github-link" href="https://github.com/{R.OWNER}">{R.GITHUB_SVG}<span>GitHub</span></a>
</nav>
</div></header>
<main id="main">
{body}
</main>
<footer class="site-footer"><div class="footer-inner">
<div><div class="footer-brand"><img src="../logo.svg" alt="" width="32" height="32"><span>{html.escape(name)}</span></div>
{R.bi(hub["title"], "p")}
<p>{R.bi({"en": "Reviewed", "zh": "最近校對"})} {html.escape(xp.get("as_of", ""))} · © <span data-year>2026</span></p></div>
<div class="footer-links">{footer_links}</div>
</div></footer>
</body>
</html>
"""
