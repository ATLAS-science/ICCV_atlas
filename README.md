# ICCV Authors Atlas

**Open the atlas: https://atlas-science.github.io/ICCV_atlas/**

A map of the people of **ICCV, the IEEE/CVF International Conference on Computer Vision**: one of the three large conferences
on how a computer can understand pictures and video (find a face, read a road sign, build a 3D model of a church from tourist
photos). The first one was held in London in 1987; since 1999 it is held every second year.

- Every circle is a person who took part in ICCV.
- A line joins two people who wrote a paper together. A thicker line means more joint papers.
- People linked by a chain of co-authors (a co-author of a co-author, and so on) form a *group*.
  The colours show the largest groups.

Click a circle to see the person's ICCV papers and co-authors.
Type a name or a word of a title in the search box.

## What is inside

The papers of 19 of the 20 conferences, from 1988 to 2025. The exact numbers of the current build are in
[`data/stats.json`](data/stats.json).

From the programmes of the conferences: the sessions of 2003, 2009, 2017, 2019, 2023 and 2025, the session chairs of 2017 and
2019, keynotes, panels and tutorials with their organizers.

**Workshops**: 141 workshops that were held only together with ICCV (1998-2025) are atlases of their own, because each has its
own organizers and programme committee: see the list in [WORKSHOPS.md](WORKSHOPS.md). Their papers are not counted as ICCV
papers. Workshops that were also held with other conferences are in
[CV-Workshops_atlas](https://github.com/ATLAS-science/CV-Workshops_atlas).

## Where the data come from

- [dblp](https://dblp.org/db/conf/iccv/), the computer science bibliography (dump of 2026-12-22, licence CC0).
  dblp gives every author an id of their own, so two people with the same name stay two circles.
- [Crossref](https://www.crossref.org/), the register of the publishers' records: every year was compared with it on
  2026-12-23, and the four papers dblp lacks (1988, 2007, 2021) were added (`data/sources/extra-iccv.tsv`).
- The [open archive of the Computer Vision Foundation](https://openaccess.thecvf.com/): the years 2013-2025 were compared
  with it as well.
- The programmes: the web pages of [2003](https://lear.inrialpes.fr/people/triggs/events/iccv03/program.php.html),
  [2013](https://www.pamitc.org/iccv13/keynote.html), [2015](https://www.pamitc.org/iccv15/plenary.html),
  [2021](https://iccv2021.thecvf.com/node/63), [2023](https://iccv2023.thecvf.com/main.conference.program-107.php) and
  [2025](https://iccv.thecvf.com/virtual/2025/calendar), the printed programmes of
  [2017](https://iccv2017.thecvf.com/files/ICCV_2017_Main_Conference.pdf) and
  [2019](https://iccv2019.thecvf.com/files/guides/ICCV_2019_Main_Conference.pdf), and the
  [table of contents](https://www.proceedings.com/content/007/007915webtoc.pdf) of the 2009 book; read on 2026-12-23.
- The organizers and invited talks of the workshops: the printed guides of
  [2017](https://iccv2017.thecvf.com/files/ICCV_2017_Workshops_Tutorials.pdf) and
  [2019](https://iccv2019.thecvf.com/files/guides/ICCV_2019_Workshops_Tutorials.pdf) and the
  [list of workshops of 2025](https://iccv.thecvf.com/virtual/2025/events/workshop).

## What is missing

- The papers of the first conference (London, June 8-11, 1987): no open catalogue lists them one by one.
- The programmes (sessions, session chairs, invited talks, tutorials) of 1988-2001, 2005, 2007 and 2011. Known only in part:
  2003 and 2009 (sessions without chairs), 2013 and 2015 (the keynote; no sessions), 2021 (the keynote and the panels),
  2023 and 2025 (no session chairs).
- The programmes of the workshops: organizers are known for 2017, 2019 and 2025, invited talks only for 2017.
- Workshops whose papers are not in the books of ICCV or in dblp. The books of 2007, 2009 and 2011 do not name the workshop
  of a paper: there the papers are told apart by their order, pages and topics.
- Two short papers of 2019 whose workshop is not known (pages 4581-4586 of the book of the workshops).

Do you know something that is missing or wrong? Press "Suggestions & corrections" on the page, or open an
[issue](https://github.com/ATLAS-science/ICCV_atlas/issues).

## Files

| File | What it is |
|---|---|
| `docs/` | the web page; `docs/parts/`: its data in small parts, loaded when you come closer or choose a person (`tools/atlas_parts.py`) |
| `data/programs/iccv<year>.txt` | the papers of one conference, one line each ([format](data/programs/README.md)) |
| `data/workshops.yaml` | the list of conferences: number, dates, place |
| `data/sources/extra-iccv.tsv` | the papers dblp lacks |
| `data/sources/workshop-*.tsv`, `extra-workshops.tsv`, `hosts.tsv` | the workshops, their papers and pages |
| `<workshop>/data/`, `docs/<workshop>/` | the data and the page of one workshop |
| `tools/import_dblp.py`, `tools/import_workshops.py` | write the programme files of the conference and of the workshops |
| `data/programme/`, `tools/add_programme.py` | the programmes, and the tool that adds them to the programme files |
| `tools/build_atlas.py`, `tools/check_atlas.py` | build and check the atlas (the same in all [conference atlases](CONFERENCE-ATLAS.md)) |

To rebuild: `pip install -r requirements.txt`, then `python3 tools/check_atlas.py && python3 tools/build_atlas.py`.
