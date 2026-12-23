"""Write the data of the workshops held together with a conference, one small atlas per workshop.

A workshop with its own organizers and its own programme committee is a meeting of its own, so it gets a
galaxy of its own in the joint atlas, and a page of its own. It has no repository of its own: it lives in a
folder of this repository, for example acvr/ for ACVR, with its data in acvr/data/ and its page in docs/acvr/
(build: ATLAS_SUB=acvr). Its editions say with which conference they were held (`host: eccv`).

The same tool works in the atlas of a conference (CVPR_atlas, ECCV_atlas ...), which has the workshops held only
together with this conference, and in CV-Workshops_atlas, which has the workshops held with several conferences.

It reads these tables of data/sources/ (TAB-separated; the first lines of every table explain it):
- workshop-series.tsv    the workshops: id, short name, full name, what it is about;
- workshop-papers.tsv    which workshop every paper belongs to: conference, year, workshop, key of the paper;
- extra-workshops.tsv    the papers that dblp lacks, in the same columns as the dblp table;
- workshop-items.tsv     what was given at the workshops (when there is such a table): papers, talks, panels, organizers;
- workshop-pages.tsv     the page that tells which papers belong to a workshop (the open archive of the Computer Vision
                         Foundation, the book at Springer), and a remark about them;
- hosts.tsv              days and places of the conferences.

Run:  python3 tools/import_workshops.py --repo ECCV_atlas --dblp dblp-eccv-all.tsv
(--dblp: the same table as for tools/import_dblp.py: year, dblp key, dblp type, title, authors "Name#pid", pages,
link, book; it is not kept in this repository; it can be given several times, once for every conference.)
It writes, for every workshop, <id>/data/atlas.yaml, workshops.yaml, programs/<id><year>.txt and the dblp ids of
its people at the end of <id>/data/people.yaml. After it, build every workshop: tools/build_workshops.sh
"""
import argparse
import collections
import html
import pathlib
import re

import yaml

from atlas_lib import name_key, title_key

REPO = pathlib.Path(__file__).resolve().parent.parent
SRC = REPO / "data" / "sources"
MARK = "# dblp ids, written by tools/import_workshops.py (do not edit by hand below this line)"
CONTACT = "ZGFuaWxhLmdvcm9kZWNreUBnbWFpbC5jb20="
READ = {"CVPR": "2026-12-22", "NeurIPS": "2026-12-22"}      # when the sources were read; the other conferences: NEWER
NEWER = "2026-12-23"
SUFFIX = re.compile(r"\s+\d{4}$")          # dblp homonym number: "Wei Zhang 0015"
FRONT = re.compile(r"^(foreword|preface|front ?matter|message from|editorial|organizing committee|program committee|"
                   r"welcome|(an )?introduction to the \d|workshop on [\w\s]+$)", re.I)
PEOPLE_HEAD = """# Our own checked decisions about people. Read by tools/build_atlas.py.
# Almost every person here is a dblp person (tools/import_workshops.py writes the dblp id of every
# author), so write here only what dblp gets wrong.
#
# same:      these ids are ONE person
# different: these ids are DIFFERENT people
# info:      extra facts for one person

same: []
different: []
info:
"""


def table(name, columns):
    path = SRC / name
    if not path.exists():
        return []
    rows = [ln.split("\t") for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("# ")]
    return [(r + [""] * columns)[:columns] for r in rows]


def code(pid):
    """a dblp person id in letters: "67/2499-3" -> "Dblpghxcejjyd" """
    letters = {"/": "x", "-": "y", **{str(i): "abcdefghij"[i] for i in range(10)}}
    return "Dblp" + "".join(c if c.isalpha() else letters.get(c, "y") for c in pid.lower())


def clean_title(t):
    t = re.sub(r"<[^>]+>", "", html.unescape(t)).strip().replace("|", "/")
    t = re.sub(r"\s+", " ", t)
    if t.endswith(".") and not t.endswith(".."):
        t = t[:-1]
    return "\u200b" + t if t[:1] in ("@", "#") else t     # a title may not start like a command or a comment


def first_page(rec):
    m = re.match(r"(\d+)", rec[5])
    d = re.search(r"(\d+)$", rec[6])
    return (int(m[1]) if m else 10 ** 9, int(d[1]) if d else 0, rec[1])


def text(s):
    return yaml.safe_dump(s, default_style='"', width=10 ** 6, allow_unicode=True).strip()


def spans(years):
    """2013, 2014, 2015, 2019 -> "2013-2015, 2019" """
    out = []
    for y in sorted(years):
        if out and out[-1][1] == y - 1:
            out[-1][1] = y
        else:
            out.append([y, y])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def write_people(sub, pid_of):
    path = sub / "people.yaml"
    head = path.read_text(encoding="utf-8").split(MARK)[0].rstrip() + "\n" if path.exists() else PEOPLE_HEAD
    body = [f'  - {{id: {k}, dblp: "{pid_of[k]}"}}' for k in sorted(pid_of)]
    path.write_text(head + MARK + "\n" + "\n".join(body) + "\n", encoding="utf-8")


def talk_lines(items, who):
    """the talks, panels and organizers of a workshop, from the rows of workshop-items.tsv"""
    lines = collections.defaultdict(list)
    for kind, title, authors, _, _ in items:
        people = who(authors) if kind != "paper" else []
        if kind == "organizer" and people:
            lines[kind].append(f"@talk {clean_title(title)} | {'; '.join(p + ' [organizer]' for p in people)}")
        elif people:
            lines[kind].append(f"@{kind} {clean_title(title)} | {'; '.join(people)}")
    out = [ln for k in ("keynote", "invited", "talk", "panel") for ln in lines[k]]
    out = ["@session Talks and panels |"] + out if out else []
    return out + (["@session Organizers |"] + lines["organizer"] if lines["organizer"] else [])


def item_sources(items, read):
    """the pages where the talks and the organizers were read"""
    return [f"# source: {link} (read {read})" for link in sorted({i[4] for i in items if i[4].startswith("http")})]


def write_programme(path, label, year, host, recs, who, page, given=(), note=""):
    body, left, seen, read = [], [], set(), READ.get(host, NEWER)
    for f in sorted(recs, key=first_page):
        title, people = clean_title(f[3]), who(f[4])
        if FRONT.search(title) or not people:
            left.append(f"# front matter or no authors, left out: {title}")
        elif title_key(title) in seen:
            left.append(f"# listed twice, kept once: {title}")
        else:
            seen.add(title_key(title))
            body.append(f"{title} | {'; '.join(people)}")
    if not body:
        return False
    head = [f"# {label} {year}, held with {host} {year}"]
    if any(not f[1].startswith(("oa:", "doi:")) for f in recs):
        head.append(f"# source: https://dblp.org/ (dblp XML dump https://dblp.org/xml/, read {read})")
    if page and note:
        head += [f"# source: {page} (read {read})", f"# {note}"]
    elif page:
        head.append(f"# source: {page} (which papers belong to the workshop; read {read})")
    elif host != "ICCV" or any(re.fullmatch(r"conf/iccvw?/20\d\dw?", f[7]) for f in recs):
        head.append("# The book of the workshops does not say which paper belongs to which workshop: the papers are told apart by"
                    " their order, pages and topics (data/sources/workshop-papers.tsv).")
    head += item_sources(given, read)
    talks = talk_lines(given, who)
    if any(ln.startswith(("@keynote", "@invited", "@talk", "@panel")) and "[organizer]" not in ln for ln in talks):
        head.append("# GAP: no sessions of papers and no session chairs.")
    else:
        head.append("# GAP: no sessions, session chairs or invited talks yet" + (" (programme not read)." if not talks else "."))
    path.write_text("\n".join(head + left + body + talks) + "\n", encoding="utf-8")
    return True


def write_items(path, label, year, host, items, who):
    """a workshop known only from workshop-items.tsv: the papers, the talks and panels, the organizers"""
    papers, left, seen = [], [], set()
    for kind, title, authors, _, _ in items:
        title, people = clean_title(title), who(authors)
        if not people or kind == "paper" and FRONT.search(title):
            left.append(f"# front matter or no authors, left out: {title}")
        elif kind == "paper" and title_key(title) in seen:
            left.append(f"# listed twice, kept once: {title}")
        elif kind == "paper":
            seen.add(title_key(title))
            papers.append(f"{title} | {'; '.join(people)}")
    head = [f"# {label} {year}, held with {host} {year}"] + item_sources(items, READ.get(host, NEWER))
    if any(i[3] for i in items):
        head.append(f"# source: https://dblp.org/ (the book of the workshop; dblp XML dump https://dblp.org/xml/, read {READ.get(host, NEWER)})")
    if not papers:
        head.append("# GAP: the pages read here name no papers of this workshop, and no book known here has them.")
    path.write_text("\n".join(head + left + papers + talk_lines(items, who)) + "\n", encoding="utf-8")
    return len(papers)


def write_meta(sub, wid, short, name, about, eds, repo, hosts):
    label = short.split(" (")[0]
    held = collections.defaultdict(set)
    for e in eds:
        held[e["host"]].add(e["year"])
    held_text = " and ".join(f"{hosts[h][0]}, the {hosts[h][1]} ({spans(y)})" for h, y in held.items())
    common = repo == "CV-Workshops_atlas"
    gaps = "Not complete yet: the programmes of the workshops (sessions, session chairs, and for many years the invited talks)"
    if common:
        gaps += ", and the workshops held with other conferences than " + " and ".join(hosts[h][0] for h in held)
    where = f"the folder {wid}/ of {'the atlas of computer vision workshops' if common else 'the ' + repo.split('_')[0] + ' atlas'}"
    (sub / "atlas.yaml").write_text(
        f"# Settings of the {label} atlas. It has no repository of its own: it lives in\n"
        f"# {where}, and its page is docs/{wid}/\n"
        f"# (build: ATLAS_SUB={wid}). Made by tools/import_workshops.py.\n"
        f"id: {wid}\n"
        f"short: {text(short)}\n"
        f"name: {text(name)}\n"
        "edition_word: workshop\n"
        f"repo: https://github.com/ATLAS-science/{repo}\n"
        f"site: https://atlas-science.github.io/{repo}/{wid}/\n"
        "intro: >-\n"
        f"  Every circle is a person who took part in {label}, the {name.split(' (')[0].removeprefix('The ')}.\n"
        f"  It is about {about}.\n"
        f"  It was held together with {held_text}, and has its own organizers and programme committee.\n"
        "  A line joins two people who wrote a paper together; a thicker line means more joint papers.\n"
        "  The papers come from dblp, which gives every author an id of their own"
        + (", and from the open archive of the\n  Computer Vision Foundation.\n" if any("thecvf" in e["web"] for e in eds) else ".\n") +
        "# e-mail for suggestions and corrections, coded (base64) so that robots do not collect it;\n"
        "# the page shows it only when the button \"Suggestions & corrections\" is pressed\n"
        f"contact_code: {CONTACT}\n"
        f"gaps: >-\n  {gaps}.\n"
        "talks_note: >-\n"
        "  Invited talks, organizers, demonstrations and posters are shown with a label and counted apart from the papers; choose what to\n"
        "  see in the list “Show”.\n", encoding="utf-8")
    lines = [f"# All {label} workshops known here, each held together with a conference, at the same place.",
             "#",
             "# n        entry number here (1, 2, 3...), not the workshop's own number",
             "# year     year it took place",
             "# dates    the days of the conference it was held with",
             "# place    the place of that conference",
             "# web      the page of the workshop in the open archive (or the dblp page of the conference)",
             "# program  the file in data/programs/ with its papers",
             "# checked  true when the days and the place were read on the record of the conference",
             "# host     the conference it was held together with: in the joint atlas the galaxy of the workshop",
             "#          touches the galaxies of its hosts",
             ""]
    for n, e in enumerate(eds, 1):
        lines.append(f'- {{n: {n}, year: {e["year"]}, dates: {text(e["dates"])}, place: {text(e["place"])}, '
                     f'web: "{e["web"]}", program: "{e["program"]}", checked: true, host: {e["host"]}}}')
    (sub / "workshops.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_list(index, held):
    rows = "\n".join(f'<tr><td><a href="{w}/">{html.escape(s)}</a></td><td>{html.escape(n)}</td><td>{y}</td><td>{k}</td></tr>'
                     for s, n, w, y, k in index)
    (REPO / "docs" / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Who wrote with whom at the workshops held with several computer vision conferences.">
<title>Computer Vision Workshops: Authors Atlases</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 960px; margin: 0 auto; padding: 24px 16px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ text-align: left; vertical-align: top; padding: 6px 10px 6px 0; border-bottom: 1px solid #8884; }}
td:first-child {{ font-weight: 600; }}
</style>
</head>
<body>
<h1>Computer Vision Workshops: Authors Atlases</h1>
<p>These {len(index)} workshops were held together with several computer vision conferences (CVPR, ICCV, ECCV and others).
Each has its own organizers and programme committee, so each has a map of its own: every circle is a person, and a line
joins two people who wrote a paper together. Click a workshop to open its map.</p>
<p>Here now: the workshops held with {held}. All conferences on one map:
<a href="https://zebozebo702.github.io/Atlas_Science/">Atlas of Science Conferences</a>.</p>
<table>
<thead><tr><th>Workshop</th><th>Full name</th><th>Years</th><th>Papers</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</body>
</html>
""", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="name of this repository in ATLAS-science")
    ap.add_argument("--dblp", action="append", required=True)
    ap.add_argument("--page", default=str(REPO / "docs" / "index.html"), help="the page of any atlas, for new workshops")
    args = ap.parse_args()
    recs = {}
    for path in args.dblp:
        for ln in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
            f = (ln.split("\t") + [""] * 8)[:8]
            recs[f[1]] = f
    for f in table("extra-workshops.tsv", 8):
        recs[f[1]] = f
    hosts, when = {}, {}
    for conf, short, name, year, dates, place in table("hosts.tsv", 6):
        hosts[conf] = (short, name)
        when[conf, int(year)] = (dates, place)
    pages = {(c, int(y), w): (link, note) for c, y, w, link, note in table("workshop-pages.tsv", 5)}
    held = collections.defaultdict(lambda: collections.defaultdict(list))
    for conf, year, wid, key in table("workshop-papers.tsv", 4):
        held[wid][int(year), conf].append(recs[key])
    items = collections.defaultdict(list)                # editions read from the pages of the workshops
    for conf, year, wid, *item in table("workshop-items.tsv", 8):
        items[wid, int(year), conf].append(item)         # kind, title, authors, dblp key, link
        held[wid][int(year), conf]                       # the edition exists, though it has no papers in the first table
    index, total = [], 0
    for wid, short, name, about in table("workshop-series.tsv", 4):
        sub = REPO / wid / "data"
        (sub / "programs").mkdir(parents=True, exist_ok=True)
        for old in (sub / "programs").glob("*.txt"):
            old.unlink()
        spell = collections.defaultdict(collections.Counter)
        for fs in held[wid].values():
            for f in fs:
                for a in html.unescape(f[4]).split(";"):
                    n, _, pid = a.rpartition("#")
                    if pid:
                        spell[pid][SUFFIX.sub("", n).strip()] += 1
        for (w, _, _), rows in items.items():
            for a in ";".join(i[2] for i in rows if w == wid).split(";"):
                n, _, pid = a.rpartition("#")
                if pid:
                    spell[pid][SUFFIX.sub("", n).strip()] += 1
        main_name = {p: min(c, key=lambda n: (-c[n], n)) for p, c in spell.items()}
        pid_of = {}

        def who(authors):
            out = []
            for a in html.unescape(authors).split(";"):
                n, _, pid = a.rpartition("#")
                shown = SUFFIX.sub("", n).strip()
                if pid:
                    full = f"{main_name[pid]} {code(pid)}"
                    pid_of[name_key(full)] = pid
                    shown = f"{shown} {{{full}}}"
                if shown and shown not in out:
                    out.append(shown)
            return out

        eds = []
        for (year, conf), fs in sorted(held[wid].items()):
            prog = f"{wid}{year}{'' if sum(1 for y, _ in held[wid] if y == year) == 1 else conf}.txt"
            page, note = pages.get((conf, year, wid), ("", ""))
            given = items.get((wid, year, conf))
            if given and not fs:
                total += write_items(sub / "programs" / prog, short.split(" (")[0], year, hosts[conf][0], given, who)
                eds.append({"year": year, "host": conf, "dates": when[conf, year][0], "place": when[conf, year][1],
                            "web": given[0][4], "program": prog})
                continue
            if write_programme(sub / "programs" / prog, short.split(" (")[0], year, hosts[conf][0], fs, who, page, given or (), note):
                eds.append({"year": year, "host": conf, "dates": when[conf, year][0], "place": when[conf, year][1],
                            "web": page or f"https://dblp.org/db/conf/{conf}/", "program": prog})
                total += len(fs)
        page = REPO / "docs" / wid / "index.html"
        if not page.exists():                  # the page is the same for every atlas
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(pathlib.Path(args.page).read_text(encoding="utf-8"), encoding="utf-8")
        write_meta(sub, wid, short, name, about, eds, args.repo, hosts)
        write_people(sub, pid_of)
        index.append((short, name, wid, spans({e["year"] for e in eds}), 
                      sum(len(x) for x in held[wid].values())
                      + sum(i[0] == "paper" for (w, _, _), rows in items.items() if w == wid for i in rows)))
    rows = [f"| [{s}](https://atlas-science.github.io/{args.repo}/{w}/) | {n} | {y} | {k} |" for s, n, w, y, k in
            sorted(index, key=lambda r: r[0].lower())]
    (REPO / "WORKSHOPS.md").write_text(
        "# The workshops\n\nEvery workshop has a folder here with its data and a page of its own. "
        "Made by tools/import_workshops.py.\n\n| Workshop | Full name | Years | Papers |\n|---|---|---|---|\n"
        + "\n".join(rows) + "\n", encoding="utf-8")
    if not (REPO / "data" / "atlas.yaml").exists():      # a repository of workshops only: its start page is the list
        by = collections.defaultdict(set)
        for y, conf in {k for wid in {r[2] for r in index} for k in held[wid]}:
            by[hosts[conf][0]].add(y)
        write_list(sorted(index, key=lambda r: r[0].lower()),
                   ", ".join(f"{c} ({spans(y)})" for c, y in sorted(by.items(), key=lambda q: -len(q[1]))))
    print(f"{len(index)} workshops, {total} papers")


if __name__ == "__main__":
    main()
