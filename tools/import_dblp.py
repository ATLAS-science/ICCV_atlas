"""Write the programme files of the ICCV atlas from dblp.

ICCV is the IEEE/CVF International Conference on Computer Vision. The first one was held in 1987, and it is held every
second year since 1999; ICCV 2025 is the 20th.

The papers are not copied by hand: they come from dblp, which lists every paper with its authors and
gives every author a *dblp person id* ("pid"). Two people with the same name have different pids
(dblp prints them "Wei Zhang 0015", "Wei Zhang 0001"), so the pid tells people apart better than the name.

Input files (made once; the first one is not kept in this repository):
  --dblp   one line per dblp record (https://dblp.org/xml/), TAB-separated: year, dblp key, dblp type, title,
           authors, pages, link, crossref (the dblp key of the book). Authors are "Name#pid" joined by ";".
           Records of conf/iccv/ (https://dblp.org/db/conf/iccv/).
  data/sources/extra-iccv.tsv   the same columns: four papers of 1988, 2007 and 2021 that dblp lacks, found by comparing
           every year with the records of the publisher in https://www.crossref.org/ and with https://openaccess.thecvf.com/.

Which books are ICCV itself: conf/iccv/<year> and conf/iccv/2001-2 (the second volume of 2001).
The books conf/iccvw/<year>, conf/iccv/2025w and conf/iccv/<year><name> hold workshops held with ICCV, which are atlases
of their own. The proceedings of 2007 hold the workshop papers too: the records are in the order of the programme, and the
workshops begin after record 4409116.

Kinds: the one-page demonstrations at the end of the second volume of 2001 (pages 738-751) are counted as demonstrations.
One of them shows a paper of the same conference: then "(demonstration)" is added when the titles are the same.

Run:  python3 tools/import_dblp.py --dblp dblp-iccv.tsv
It writes data/programs/iccv<year>.txt and the dblp ids of all people at the end of data/people.yaml.

How a person is written in a programme file: "Wei Zhang {Wei Zhang Dblpgcxccffyfb}".
The page shows the name as dblp prints it, without the number ("Wei Zhang").
The part in braces is the person's id: the name plus the dblp pid written in letters
(digits 0-9 -> a-j, "/" -> x, "-" -> y). So every dblp person is exactly one circle.
"""
import argparse
import collections
import html
import pathlib
import re

from atlas_lib import DATA, PROGRAMS, config, name_key, title_key

MARK = "# dblp ids, written by tools/import_dblp.py (do not edit by hand below this line)"
CONF = config()["id"]
SUFFIX = re.compile(r"\s+\d{4}$")          # dblp homonym number: "Wei Zhang 0015"
BOOK = re.compile(r"^conf/iccv/(\d{4})(?:-(\d+))?$")
LAST_2007 = 4409116                        # the last record of 2007 that is ICCV itself
DEMOS_2001 = range(738, 752)               # the one-page demonstrations of 2001
FRONT = re.compile(r"^((foreword|front ?matter|message from|author index|subject index)\b|(preface|organizers|reviewers)$)", re.I)
SRC = DATA / "sources"
READ = "2026-12-23"


def code(pid):
    """a dblp person id in letters: "67/2499-3" -> "Dblpghxcejjyd" """
    table = {"/": "x", "-": "y", **{str(i): "abcdefghij"[i] for i in range(10)}}
    return "Dblp" + "".join(c if c.isalpha() else table.get(c, "y") for c in pid.lower())


def clean_title(t):
    t = re.sub(r"<[^>]+>", "", html.unescape(t)).strip().replace("|", "/")
    t = re.sub(r"\s+", " ", t)
    if t.endswith(".") and not t.endswith(".."):
        t = t[:-1]
    if t[:1] in ("@", "#"):
        t = "\u200b" + t     # a title may not start like a command or a comment
    return t


def book(f):
    """(year of the conference, number of the volume) of a record, None when it is not ICCV itself"""
    m = BOOK.match(f[7])
    if f[7] == "conf/iccv/2007" and record(f) > LAST_2007:
        return None
    return (int(m.group(1)), int(m.group(2) or 1)) if m and f[2] != "proceedings" else None


def record(f):
    """the record number at the end of the DOI ("10.1109/ICCV.2007.4408828" -> 4408828)"""
    m = re.search(r"\.(\d+)$", f[6])
    return int(m.group(1)) if m else 10 ** 9


def first_page(f):
    """where the paper stands in the book; every paper of 2007 begins on page 1, so there it is the record number"""
    if f[7] == "conf/iccv/2007":
        return record(f)
    m = re.match(r"\d+", f[5])
    return int(m.group()) if m else 10 ** 6


def is_demo(f):
    return book(f)[0] == 2001 and f[5].isdigit() and int(f[5]) in DEMOS_2001


def read_tsv(path):
    return [(ln.split("\t") + [""] * 8)[:8] for ln in pathlib.Path(path).read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("# ")]


class People:
    """Writes the authors of a record as "Name {Main Name Dblp...}" and remembers their dblp ids."""

    def __init__(self, lines):
        spell = collections.defaultdict(collections.Counter)
        for f in lines:
            for a in html.unescape(f[4]).split(";"):
                name, _, pid = a.rpartition("#")
                if pid:
                    spell[pid][SUFFIX.sub("", name).strip()] += 1
        self.main = {pid: min(c, key=lambda n: (-c[n], n)) for pid, c in spell.items()}
        self.pid_of = {}

    def write(self, authors):
        out = []
        for a in html.unescape(authors).split(";"):
            name, _, pid = a.rpartition("#")
            shown = SUFFIX.sub("", name).strip()
            if pid:
                full = f"{self.main[pid]} {code(pid)}"
                self.pid_of[name_key(full)] = pid
                shown = f"{shown} {{{full}}}"
            if shown and shown not in out:
                out.append(shown)
        return out


def write_ids(path, pid_of, mark=MARK):
    """the dblp id of every person, after the decisions made by hand"""
    head = path.read_text(encoding="utf-8").split(mark)[0].rstrip() if path.exists() else ""
    if not re.search(r"(?m)^info:", head):
        head += "\n\ninfo:"
    body = [f'  - {{id: {k}, dblp: "{pid_of[k]}"}}' for k in sorted(pid_of)]
    path.write_text(head.lstrip() + "\n" + mark + "\n" + "\n".join(body) + "\n", encoding="utf-8")
    print(f"{path}: {len(body)} dblp ids")


def records(dblp):
    """all records of ICCV itself; a record of the extra file replaces the one of dblp with the same key"""
    extra = read_tsv(SRC / "extra-iccv.tsv")
    keys = {f[1] for f in extra}
    return [f for f in read_tsv(dblp) if f[1] not in keys and book(f)] + [f for f in extra if book(f)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dblp", required=True)
    args = ap.parse_args()
    lines = records(args.dblp)
    who = People(lines)
    by_year = collections.defaultdict(list)
    for f in lines:
        by_year[book(f)[0]].append(f)
    for year, recs in sorted(by_year.items()):
        extra = [f for f in recs if not f[1].startswith("conf/")]
        head = [f"# ICCV {year}", f"# source: https://dblp.org/db/conf/iccv/ (dblp XML dump https://dblp.org/xml/, read {READ})"]
        if extra:
            head.append(f"# source: https://www.crossref.org/ (read {READ}): {len(extra)} papers that dblp lacks (data/sources/extra-iccv.tsv)")
        body, demos, left, seen = [], [], [], set()
        for f in sorted(recs, key=lambda f: (book(f)[1], first_page(f), f[1])):
            title = clean_title(f[3])
            people = who.write(f[4])
            if FRONT.search(title) or not people:
                left.append(f"# {'front matter' if FRONT.search(title) else 'no authors in any source'}, left out: {title}")
                continue
            if is_demo(f) and title_key(title) in seen:
                title += " (demonstration)"
            if title_key(title) in seen:
                left.append(f"# listed twice, kept once: {title}")
                continue
            seen.add(title_key(title))
            (demos if is_demo(f) else body).append(f"{title} | {'; '.join(people)}")
        if demos:
            body += ["@track demo Demonstrations"] + demos + ["@track"]
        head.append("# GAP: no sessions or session chairs (the proceedings list the papers only).")
        (PROGRAMS / f"{CONF}{year}.txt").write_text("\n".join(head + left + body) + "\n", encoding="utf-8")
        print(f"{CONF}{year}.txt: {len(seen)} works, {len(left)} left out")
    write_ids(DATA / "people.yaml", who.pid_of)


if __name__ == "__main__":
    main()
