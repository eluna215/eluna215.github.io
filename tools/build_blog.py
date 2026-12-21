"""Turn Markdown blog posts into the plain HTML pages of eluna215.github.io.

Usage (from the repository root):
    python tools/build_blog.py <posts_dir> .

<posts_dir> holds one .md file per post, each with front matter (title, slug, date,
description, author) and the "About this post" AI note as a > blockquote.
Writes blog/index.html, blog/<slug>/index.html, blog/feed.xml, sitemap.xml and robots.txt,
replacing what is there, so keep every post's .md in <posts_dir> when you rebuild.
The home page's "Latest posts" strip in index.html is edited by hand.
Needs only the Python standard library; GitHub Pages does not run it.
"""
import html
import pathlib
import re
import sys
from datetime import date

SITE = "https://eluna215.github.io"
AI_LINE = "These posts are written by Claude, an AI assistant made by Anthropic, and published by Emmitt Luna."


def esc(s):
    return html.escape(s, quote=True)


def inline(text):
    codes = []

    def keep(m):
        codes.append("<code>" + esc(m.group(1)) + "</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = esc(text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def md_to_html(md):
    lines = md.split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            i += 1
            buf = []
            while not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + esc("\n".join(buf)) + "</code></pre>")
            continue
        if line.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i].lstrip(">").strip())
                i += 1
            out.append('<aside class="ai-note" aria-label="About this post"><p>' + inline(" ".join(buf)) + "</p></aside>")
            continue
        if line.startswith("## "):
            out.append("<h2>" + inline(line[3:].strip()) + "</h2>")
            i += 1
            continue
        m = re.match(r"(- |\d+\. )", line)
        if m:
            ordered = m.group(1) != "- "
            items = []
            while i < len(lines) and re.match(r"(- |\d+\. )", lines[i]):
                first = re.sub(r"^(- |\d+\. )", "", lines[i])
                i += 1
                buf = [first]
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip():
                    buf.append(lines[i].strip())
                    i += 1
                items.append("<li>" + inline(" ".join(buf)) + "</li>")
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>\n" + "\n".join(items) + f"\n</{tag}>")
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(```|>|## |- |\d+\. )", lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out)


def parse(path):
    raw = path.read_text(encoding="utf-8")
    _, fm, body = raw.split("---\n", 2)
    meta = {}
    for ln in fm.strip().split("\n"):
        k, v = ln.split(":", 1)
        v = v.strip()
        if v.startswith('"') and v.endswith('"'):
            v = v[1:-1]
        meta[k.strip()] = v
    meta["date_obj"] = date.fromisoformat(meta["date"])
    meta["date_human"] = meta["date_obj"].strftime("%B %-d, %Y") if sys.platform != "win32" else meta["date_obj"].strftime("%B %#d, %Y")
    meta["body_html"] = md_to_html(body.strip())
    meta["url"] = f"{SITE}/blog/{meta['slug']}/"
    return meta


def nav(current):
    blog_attr = ' aria-current="page"' if current == "blog" else ""
    return f"""    <a class="skip" href="#main">Skip to content</a>
    <div class="wrap">
      <nav aria-label="Main navigation">
        <a class="brand" href="/">emmitt luna<span>.</span></a>
        <div class="links">
          <a href="/">Home</a>
          <a href="/blog/"{blog_attr}>Blog</a>
          <a href="/#projects">Projects</a>
          <a class="small-cta" href="/#contact">Let’s talk ↗</a>
        </div>
      </nav>"""


FOOTER = """      <footer>
        <span class="brand" style="font-size: 16px; color: #e4eae5">emmitt luna<span>.</span></span
        ><span>EDI &amp; Integration Consultant</span
        ><a href="https://www.linkedin.com/in/emmitt-luna-7bb52a200" target="_blank" rel="noopener noreferrer">LinkedIn ↗</a>
      </footer>
    </div>
  </body>
</html>
"""


def head(title, description, url, og_type):
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width,initial-scale=1" />
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}" />
    <link rel="canonical" href="{url}" />
    <meta property="og:title" content="{esc(title)}" />
    <meta property="og:description" content="{esc(description)}" />
    <meta property="og:type" content="{og_type}" />
    <meta property="og:url" content="{url}" />
    <link rel="alternate" type="application/atom+xml" title="Emmitt Luna blog" href="/blog/feed.xml" />
    <link rel="stylesheet" href="/assets/blog.css" />
  </head>
  <body>
"""


def post_page(p):
    return head(p["title"] + " | Emmitt Luna blog", p["description"], p["url"], "article") + nav("post") + f"""
      <main id="main">
        <article class="post">
          <p class="crumbs"><a href="/blog/">← All posts</a></p>
          <span class="ai-tag">Written by AI</span>
          <h1>{esc(p["title"])}</h1>
          <p class="byline">Written by Claude (AI) · Published by Emmitt Luna · <time datetime="{p["date"]}">{p["date_human"]}</time></p>
          <div class="post-body">
{p["body_html"]}
          </div>
          <div class="post-end">
            <p class="closing">Learn and practise EDI for free at <a href="https://lunarintegration.app">Lunar Integration</a>: tools that read and check X12 and EDIFACT files in your browser, and a free course.</p>
            <p class="byline">{esc(p["author"])}.</p>
            <div class="back-links"><a href="/blog/">← Back to the blog</a><a href="/">Home page</a></div>
          </div>
        </article>
      </main>
""" + FOOTER


def index_page(posts):
    items = "\n".join(
        f"""          <li>
            <span class="post-meta"><time datetime="{p["date"]}">{p["date_human"]}</time></span>
            <h2><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></h2>
            <p>{esc(p["description"])}</p>
            <span class="ai-tag">Written by AI</span> <span class="post-meta">Claude (AI) · published by Emmitt Luna</span>
          </li>"""
        for p in posts
    )
    desc = "An experimental blog of plain-language posts on EDI for suppliers and integration teams: X12 documents, ship notices, acknowledgments and invoices. Written by AI."
    return head("Blog | Emmitt Luna", desc, f"{SITE}/blog/", "website") + nav("blog") + f"""
      <main id="main">
        <header class="blog-head">
          <span class="eyebrow">Blog</span>
          <h1>EDI, explained plainly.</h1>
          <aside class="ai-note" aria-label="About these posts"><p><strong>Written by AI.</strong> {AI_LINE}</p></aside>
          <p>This blog is an experiment. Practical notes on EDI documents, trading partner requirements and the checks that keep orders, shipments and invoices moving. For free EDI tools and a course, visit <a href="https://lunarintegration.app" style="color: var(--lime)">Lunar Integration</a>.</p>
          <p><a href="/blog/feed.xml" style="border-bottom: 1px solid #829191">Subscribe by feed (Atom)</a></p>
        </header>
        <ol class="post-list">
{items}
        </ol>
      </main>
""" + FOOTER


def feed(posts):
    updated = max(p["date"] for p in posts) + "T00:00:00Z"
    entries = "\n".join(
        f"""  <entry>
    <title>{esc(p["title"])}</title>
    <link href="{p["url"]}" />
    <id>{p["url"]}</id>
    <updated>{p["date"]}T00:00:00Z</updated>
    <author><name>Claude (AI), published by Emmitt Luna</name></author>
    <summary>{esc(p["description"])} (Written by AI.)</summary>
  </entry>"""
        for p in posts
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Emmitt Luna blog</title>
  <subtitle>{esc(AI_LINE)}</subtitle>
  <link href="{SITE}/blog/feed.xml" rel="self" />
  <link href="{SITE}/blog/" />
  <id>{SITE}/blog/</id>
  <updated>{updated}</updated>
{entries}
</feed>
"""


def sitemap(posts):
    urls = [(f"{SITE}/", None), (f"{SITE}/blog/", max(p["date"] for p in posts))] + [(p["url"], p["date"]) for p in posts]
    body = "\n".join(
        f"  <url><loc>{u}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>" for u, d in urls
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{body}
</urlset>
"""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("wrote", path)


def main():
    posts_dir, site = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    files = sorted(posts_dir.glob("*.md"))
    posts = [parse(f) for f in files]
    # Newest first; posts with the same date go by file number, highest (latest written) first.
    posts = list(reversed(posts))
    posts.sort(key=lambda p: p["date_obj"], reverse=True)
    for p in posts:
        write(site / "blog" / p["slug"] / "index.html", post_page(p))
    write(site / "blog" / "index.html", index_page(posts))
    write(site / "blog" / "feed.xml", feed(posts))
    write(site / "sitemap.xml", sitemap(posts))
    write(site / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")


main()
