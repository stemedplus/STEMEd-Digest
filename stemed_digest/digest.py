"""The weekly digest: a short "Recently added to STEMEd+ Commons" section first, to show
off new deposits and invite more, then new journal articles grouped by journal.

Written as digest.html (to read or link) and digest.md (to paste into a STEMEd+ Commons
post, a newsletter, or an email).
"""
import datetime as dt
import html
from collections import OrderedDict
from pathlib import Path
from typing import List, Optional

from .feeds import describe
from .models import Item


def window(items: List[Item], now: dt.datetime, days: int) -> List[Item]:
    start = (now - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return [i for i in items if i.added >= start]


def _md_escape(text: str) -> str:
    return text.replace("[", "\\[").replace("]", "\\]")


def _dates(now: dt.datetime, days: int) -> str:
    start = now - dt.timedelta(days=days)
    return f"{start:%B} {start.day} to {now:%B} {now.day}, {now.year}"


def build(items: List[Item], site: dict, commons_cfg: dict, now: dt.datetime, journal_urls: Optional[dict] = None) -> dict:
    days = site["digest_days"]
    recent = window(items, now, days)
    from_commons = [i for i in recent if i.source == "commons"]
    by_journal: "OrderedDict[str, List[Item]]" = OrderedDict()
    for i in sorted((i for i in recent if i.source == "journal"), key=lambda i: (i.venue.lower(), i.title.lower())):
        by_journal.setdefault(i.venue, []).append(i)
    by_title = lambda i: (i.venue.lower(), i.title.lower())  # noqa: E731
    return {"dates": _dates(now, days), "commons": from_commons, "journals": by_journal, "journal_urls": journal_urls or {},
            "journal_count": sum(len(v) for v in by_journal.values()),
            "preprints": sorted((i for i in recent if i.source == "preprint"), key=by_title),
            "dissertations": sorted((i for i in recent if i.source == "dissertation"), key=lambda i: i.title.lower())}


PREPRINT_NOTE = "Preprints have not been peer reviewed."
DISSERTATION_NOTE = "Doctoral dissertations and master's theses from university repositories, found through OpenAlex."


def _n(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def _lede(d: dict, commons_name: str) -> str:
    return (f"This week: {len(d['commons'])} new in {commons_name}, {_n(d['journal_count'], 'journal article', 'journal articles')}, "
            f"{_n(len(d['preprints']), 'preprint', 'preprints')}, and "
            f"{_n(len(d['dissertations']), 'dissertation or thesis', 'dissertations and theses')}.")


def to_markdown(d: dict, site: dict, commons_cfg: dict) -> str:
    out = [f"# {site['title']}: {d['dates']}", "",
           _lede(d, commons_cfg["name"]), "",
           f"## Recently added to {commons_cfg['name']}", ""]
    if d["commons"]:
        out += [f"- [{_md_escape(i.title)}]({i.url}). {describe(i)}" for i in d["commons"]]
    else:
        out.append("Nothing new this week.")
    out += ["", f"Have a paper, poster, lesson plan, instrument, or dataset to share? Add it to the "
                f"[{commons_cfg['name']} Library]({commons_cfg.get('add_url') or commons_cfg['collection_url']}).",
            "", "## New in journals", ""]
    if not d["journals"]:
        out.append("No new journal articles this week.")
    for venue, its in d["journals"].items():
        url = d.get("journal_urls", {}).get(venue)
        heading = f"[{_md_escape(venue)}]({url})" if url else venue
        out += [f"### {heading} ({len(its)})", ""] + [f"- [{_md_escape(i.title)}]({i.url}). {describe(i)}" for i in its] + [""]
    for title, note, its in (("New preprints", PREPRINT_NOTE, d["preprints"]),
                             ("New dissertations and theses", DISSERTATION_NOTE, d["dissertations"])):
        out += ["", f"## {title}", "", note, ""]
        out += [f"- [{_md_escape(i.title)}]({i.url}). {describe(i)}" for i in its] or ["Nothing new this week."]
    return "\n".join(out).rstrip() + "\n"


def _li(i: Item) -> str:
    return (f'<li><a href="{html.escape(i.url)}" target="_blank" rel="noopener noreferrer">{html.escape(i.title)}</a>'
            f'<div class="by">{html.escape(describe(i))}</div></li>')


def to_html(d: dict, site: dict, commons_cfg: dict) -> str:
    title = f"{site['title']}: {d['dates']}"
    curl = html.escape(commons_cfg.get("add_url") or commons_cfg["collection_url"])
    cname = html.escape(commons_cfg["name"])
    commons = "".join(_li(i) for i in d["commons"]) or "<li class=\"none\">Nothing new this week.</li>"
    urls = d.get("journal_urls", {})

    def heading(v: str) -> str:
        if not urls.get(v):
            return html.escape(v)
        return (f'<a href="{html.escape(urls[v])}" target="_blank" rel="noopener noreferrer" '
                f'title="Journal website">{html.escape(v)}</a>')

    def extra(its: List[Item]) -> str:
        return f"<ul>{''.join(_li(i) for i in its)}</ul>" if its else "<p class=\"none\">Nothing new this week.</p>"

    journals = "".join(
        f"<h3>{heading(v)} <span class=\"n\">({len(its)})</span></h3><ul>{''.join(_li(i) for i in its)}</ul>"
        for v, its in d["journals"].items()) or "<p class=\"none\">No new journal articles this week.</p>"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
 body {{ margin: 0; font: 16px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: #1d2433; background: #f7f8fa; }}
 main {{ max-width: 780px; margin: 0 auto; padding: 28px 20px 40px; }}
 h1 {{ font-size: 1.5rem; margin: 0 0 6px; }} .lede {{ color: #5b6475; margin: 0 0 22px; }}
 h2 {{ font-size: 1.15rem; margin: 26px 0 8px; }} h3 {{ font-size: 1rem; margin: 18px 0 6px; }} .n {{ color: #5b6475; font-weight: 400; }}
 ul {{ padding-left: 20px; margin: 6px 0; }} li {{ margin: 8px 0; }} a {{ color: #014704; }} .by {{ color: #5b6475; font-size: .9rem; }}
 .commons {{ background: #e9f2e9; border: 1px solid #c6dcc7; border-radius: 8px; padding: 6px 18px 14px; }}
 .invite {{ margin: 10px 0 0; }} .note {{ color: #5b6475; font-size: .9rem; margin: 0 0 6px; }} .none {{ color: #5b6475; list-style: none; }}
 .stemedplus {{ display: inline-block; margin: 0 0 8px; }} .stemedplus img {{ display: block; height: 48px; width: auto; }}
 footer {{ margin-top: 30px; font-size: .9rem; color: #5b6475; }}
</style>
<link rel="stylesheet" href="stemedplus-theme.css"><link rel="icon" type="image/png" sizes="64x64" href="data:image/png;base64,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"></head><body>
<div class="sp-bar"><div class="sp-in"><a class="sp-logo" href="https://stemedplus.org/"><img src="stemedplus-commons-logo-white.png" alt="STEMEd+ Commons home" width="263" height="91"></a><input type="checkbox" id="sp-menu-toggle" class="sp-toggle"><label for="sp-menu-toggle" class="sp-burger"><span class="sp-burger-icon" aria-hidden="true"></span>Menu</label><nav class="sp-nav" aria-label="STEMEd+ Commons"><ul class="sp-top"><li><a href="https://stemedplus.github.io/stemed-start-here/">Why STEMEd+?</a></li><li class="sp-has sp-has-mega sp-here"><button type="button" class="sp-label" aria-haspopup="true">Find</button><svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg><div class="sp-sub sp-mega"><div class="sp-group"><p class="sp-head">Careers &amp; Learning</p><ul><li><a href="https://stemedplus.github.io/stemed-jobs/">Jobs</a></li><li><a href="https://stemedplus.github.io/stem-ed-research-programs/">Graduate Programs</a></li><li><a href="https://stemedplus.github.io/stemed-professional-development/">Professional Development</a></li><li><a href="https://stemedplus.github.io/STEMEd-Digest/publish.html">Where to Publish</a></li></ul></div><div class="sp-group"><p class="sp-head">Research &amp; Funding</p><ul><li><a href="https://stemedplus.github.io/stemed-funding/">Funding</a></li><li><a href="https://stemedplus.github.io/stemed-funded-projects/">Funded Projects</a></li><li><a href="https://stemedplus.github.io/stemed-awards/">Awards</a></li><li><a href="https://stemedplus.github.io/STEMEd-Digest/" aria-current="page">Digest</a></li><li><a href="https://stemedplus.github.io/stemed-conferences/">Conferences</a></li><li><a href="https://stemedplus.github.io/stemed-deadlines/">Deadlines</a></li></ul></div><div class="sp-group"><p class="sp-head">People &amp; Communities</p><ul><li><a href="https://stemedplus.github.io/stemed-collaborators/">STEMEd+ People to Meet</a></li><li><a href="https://stemedplus.github.io/stemed-lists/">STEMEd+ Lists to Join</a></li><li><a href="https://stemedplus.github.io/stemed-start-here/sites/">STEMEd+ Sites to Explore</a></li></ul></div><div class="sp-group"><p class="sp-head">Library</p><ul><li><a href="https://works.hcommons.org/collections/stemedplus/records?q=&amp;l=list&amp;p=1&amp;s=10&amp;sort=newest">STEMEd+ Library</a></li><li><a href="https://stemedplus.github.io/stemed-digital-tools/">Digital Tools</a></li></ul></div></div></li><li class="sp-has"><button type="button" class="sp-label" aria-haspopup="true">Build</button><svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg><div class="sp-sub sp-mega sp-mega-small sp-mega-one"><div class="sp-group"><p class="sp-head">For You &amp; Your Team</p><ul><li><a href="https://stemedplus.github.io/stemed-start-here/profile-helper/">Set Up Your STEMEd+ Profile</a></li><li><a href="https://stemedplus.github.io/stemed-start-here/build/">Create a STEMEd+ Site</a></li><li><a href="https://stemedplus.github.io/stemed-start-here/group-builder/">Create a STEMEd+ List</a></li><li><a href="https://stemedplus.org/contact-us/">Request a STEMEd+ Collection</a></li></ul></div></div></li><li class="sp-has"><button type="button" class="sp-label" aria-haspopup="true">Share</button><svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg><div class="sp-sub sp-mega sp-mega-small"><div class="sp-group"><p class="sp-head">Your Work</p><ul><li><a href="https://stemedplus.github.io/stemed-start-here/add-a-work/">Add a Work to the STEMEd+ Library</a></li></ul></div><div class="sp-group"><p class="sp-head">Opportunities</p><ul><li><a href="https://stemedplus.github.io/stemed-jobs/#add">Post a Job</a></li><li><a href="https://stemedplus.github.io/stemed-funding/#add">Share a Funding Opportunity</a></li><li><a href="https://stemedplus.github.io/stemed-conferences/#add">Add a Conference</a></li><li><a href="https://stemedplus.github.io/stemed-professional-development/#add">Add a Professional Development Program</a></li><li><a href="https://stemedplus.github.io/stem-ed-research-programs/#add">Add a Graduate Program</a></li><li><a href="https://stemedplus.github.io/STEMEd-Digest/publish.html#add">Suggest a Journal</a></li><li><a href="https://stemedplus.github.io/stemed-digital-tools/#add">Suggest a Digital Tool</a></li><li><a href="https://stemedplus.github.io/stemed-funded-projects/#add">Suggest a Federal Program</a></li></ul></div></div></li><li class="sp-has"><a href="https://stemedplus.org/about/">About</a><svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg><div class="sp-sub sp-mega sp-mega-small sp-mega-three"><div class="sp-group"><p class="sp-head">Who We Are</p><ul><li><a href="https://stemedplus.org/about/">About STEMEd+</a></li><li><a href="https://stemedplus.org/vision-research/">Vision &amp; Research</a></li><li><a href="https://stemedplus.org/governance/">Governance</a></li><li><a href="https://stemedplus.org/collaborate/">Partner with Us</a></li><li><a href="https://stemedplus.github.io/stemed-start-here/open/">Open by Design</a></li></ul></div><div class="sp-group"><p class="sp-head">Get Help</p><ul><li><a href="https://stemedplus.github.io/stemed-start-here/doors/">Not Sure Where to Start?</a></li><li><a href="https://stemedplus.org/stemed-commons-frequently-asked-questions/">FAQ</a></li><li><a href="https://support.hcommons.org/">Help &amp; Support</a></li><li><a href="https://stemedplus.org/contact-us/">Contact Us</a></li></ul></div><div class="sp-group"><p class="sp-head">Policies</p><ul><li><a href="https://about.hcommons.org/terms-of-service/" target="_blank" rel="noopener">Terms of Service<span class="sp-sr"> (opens in a new tab)</span></a></li><li><a href="https://stemedplus.org/privacy/">Privacy Statement</a></li><li><a href="https://about.hcommons.org/guidelines-for-use/" target="_blank" rel="noopener">Guidelines for Use<span class="sp-sr"> (opens in a new tab)</span></a></li></ul></div></div></li><li class="sp-btn"><a href="https://stemedplus.org/join-stemed/">Join STEMEd+</a></li></ul></nav><a class="sp-login" href="https://stemedplus.org/wp-login.php">Log in</a></div></div>
<div class="sp-notice" role="note" style="background:#fff7dc;border-bottom:1px solid #e8d9a0;color:#33301f;font:15px/1.5 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif"><div style="max-width:1100px;margin:0 auto;padding:10px 20px"><strong>We are always adding resources with community help.</strong> We do not scrape the web; instead, we use public RSS feeds and APIs, or request permission where public feeds do not exist. Thank you for your contributions! <a href="https://github.com/stemedplus/STEMEd-Digest/issues/new?template=suggest_journal.yml" style="color:#014704;font-weight:600">Suggest a resource</a>.</div></div>
<main>
<h1>{html.escape(title)}</h1>
<p class="lede">{html.escape(_lede(d, commons_cfg["name"]))}</p>
<section class="commons"><h2>Recently added to {cname}</h2><ul>{commons}</ul>
<p class="invite">Have a paper, poster, lesson plan, instrument, or dataset to share? <a href="{curl}">Add it to the {cname} Library</a>.</p></section>
<h2>New in journals</h2>{journals}
<h2>New preprints</h2><p class="note">{PREPRINT_NOTE}</p>{extra(d["preprints"])}
<h2>New dissertations and theses</h2><p class="note">{DISSERTATION_NOTE}</p>{extra(d["dissertations"])}
<footer><a href="./">Browse and search everything</a> · <a href="feeds/all.xml">RSS feed</a> · <a href="digest.md">This digest as Markdown</a></footer>
</main><footer class="sp-footer"><div class="sp-fin"><p class="sp-refresh">STEMEd+ boards update once a day, so new listings and changes can take up to 24 hours to appear.</p><p><strong>This site is part of <a href="https://stemedplus.org/">STEMEd+ Commons</a>, a Commons within <a href="https://hcommons.org/">Knowledge Commons</a>. STEMEd+ Commons brings together teachers, researchers, and learning professionals from every field to share work, find each other, and build what comes next. As an open access platform, STEMEd+ Commons helps ensure STEM+ teaching and STEM+ education research are accessible for all people, in all communities. This material is based upon work supported by the National Science Foundation under grants </strong><a href="https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2226271">OAC-2226271</a><strong>, </strong><a href="https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2321946">DRL-2321946</a><strong>, </strong><a href="https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2531819">OAC-2531819</a> and by Michigan State University through the <a href="https://research.msu.edu/find-funding/msu-funding-opportunities/jenison-support">Jenison Fund</a>.</p></div><script data-goatcounter="https://stemedplus.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script></footer>
</body></html>
"""


def write(out: Path, items: List[Item], site: dict, commons_cfg: dict, now: dt.datetime,
          journal_urls: Optional[dict] = None) -> None:
    d = build(items, site, commons_cfg, now, journal_urls)
    (out / "digest.md").write_text(to_markdown(d, site, commons_cfg), encoding="utf-8")
    (out / "digest.html").write_text(to_html(d, site, commons_cfg), encoding="utf-8")


# "For the classroom": a monthly digest of journals written for teachers and instructors.

CLASSROOM_NOTE = ("New articles from journals written for teachers and instructors, from pre-K through college: "
                  "classroom activities, labs, teaching practice, and research made for practice.")


def build_classroom(items: List[Item], site: dict, now: dt.datetime, classroom_journals, journal_urls=None) -> dict:
    days = site.get("classroom_days", 30)
    recent = [i for i in window(items, now, days) if i.source == "journal" and i.venue in classroom_journals]
    by_journal: "OrderedDict[str, List[Item]]" = OrderedDict()
    for i in sorted(recent, key=lambda i: (i.venue.lower(), i.title.lower())):
        by_journal.setdefault(i.venue, []).append(i)
    return {"dates": _dates(now, days), "journals": by_journal, "journal_urls": journal_urls or {},
            "count": len(recent), "followed": sorted(classroom_journals, key=str.lower)}


def classroom_markdown(d: dict, site: dict) -> str:
    out = [f"# {site['title']}: For the classroom, {d['dates']}", "", CLASSROOM_NOTE, "",
           f"This month: {_n(d['count'], 'new article', 'new articles')} from {_n(len(d['journals']), 'journal', 'journals')}.", ""]
    if not d["journals"]:
        out.append("No new articles this month.")
    for venue, its in d["journals"].items():
        url = d["journal_urls"].get(venue)
        heading = f"[{_md_escape(venue)}]({url})" if url else venue
        out += [f"## {heading} ({len(its)})", ""] + [f"- [{_md_escape(i.title)}]({i.url}). {describe(i)}" for i in its] + [""]
    out += ["", "Journals followed: " + "; ".join(d["followed"]) + "."]
    return "\n".join(out).rstrip() + "\n"


def classroom_html(d: dict, site: dict) -> str:
    md_title = f"{site['title']}: For the classroom, {d['dates']}"
    urls = d["journal_urls"]

    def heading(v: str) -> str:
        if not urls.get(v):
            return html.escape(v)
        return f'<a href="{html.escape(urls[v])}" target="_blank" rel="noopener noreferrer">{html.escape(v)}</a>'

    body = "".join(f"<h2>{heading(v)} <span class=\"n\">({len(its)})</span></h2><ul>{''.join(_li(i) for i in its)}</ul>"
                   for v, its in d["journals"].items()) or "<p class=\"none\">No new articles this month.</p>"
    page = to_html({"dates": "", "commons": [], "journals": {}, "preprints": [], "dissertations": [], "journal_count": 0},
                   site, {"name": "", "collection_url": ""})
    head, rest = page.split("<main>", 1)
    head = head.replace(f"<title>{html.escape(site['title'] + ': ')}</title>", f"<title>{html.escape(md_title)}</title>")
    lede = (f"This month: {_n(d['count'], 'new article', 'new articles')} from "
            f"{_n(len(d['journals']), 'journal', 'journals')}. {CLASSROOM_NOTE}")
    return (head + "<main>\n" + f"<h1>{html.escape(md_title)}</h1>\n<p class=\"lede\">{html.escape(lede)}</p>\n" + body +
            f"\n<p class=\"note\">Journals followed: {html.escape('; '.join(d['followed']))}.</p>"
            "\n<footer><a href=\"./#source=classroom\">Browse all classroom articles</a> · "
            "<a href=\"feeds/classroom.xml\">RSS feed</a> · <a href=\"classroom.md\">This digest as Markdown</a> · "
            "<a href=\"digest.html\">This week's full digest</a></footer>\n</main></body></html>\n")


def write_classroom(out: Path, items: List[Item], site: dict, now: dt.datetime, classroom_journals,
                    journal_urls: Optional[dict] = None) -> None:
    d = build_classroom(items, site, now, classroom_journals, journal_urls)
    (out / "classroom.md").write_text(classroom_markdown(d, site), encoding="utf-8")
    (out / "classroom.html").write_text(classroom_html(d, site), encoding="utf-8")
