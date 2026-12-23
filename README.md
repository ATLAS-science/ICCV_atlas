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

## Where the data come from

- [dblp](https://dblp.org/db/conf/iccv/), the computer science bibliography (dump of 2026-12-22, licence CC0).
  dblp gives every author an id of their own, so two people with the same name stay two circles.
- [Crossref](https://www.crossref.org/), the register of the publishers' records: every year was compared with it on
  2026-12-23, and the four papers dblp lacks (1988, 2007, 2021) were added (`data/sources/extra-iccv.tsv`).
- The [open archive of the Computer Vision Foundation](https://openaccess.thecvf.com/): the years 2013-2025 were compared
  with it as well.

## What is missing

- The papers of the first conference (London, June 8-11, 1987): no open catalogue lists them one by one.
- The programmes: sessions, session chairs, invited talks and tutorials. They are being added.
- The workshops held together with ICCV. They are being added too, each as an atlas of its own.

Do you know something that is missing or wrong? Press "Suggestions & corrections" on the page, or open an
[issue](https://github.com/ATLAS-science/ICCV_atlas/issues).

## Files

| File | What it is |
|---|---|
| `docs/` | the web page; `docs/parts/`: its data in small parts, loaded when you come closer or choose a person (`tools/atlas_parts.py`) |
| `data/programs/iccv<year>.txt` | the papers of one conference, one line each ([format](data/programs/README.md)) |
| `data/workshops.yaml` | the list of conferences: number, dates, place |
| `data/sources/extra-iccv.tsv` | the papers dblp lacks |
| `tools/import_dblp.py` | writes the programme files |
| `data/programme/`, `tools/add_programme.py` | the programmes, and the tool that adds them to the programme files |
| `tools/build_atlas.py`, `tools/check_atlas.py` | build and check the atlas (the same in all [conference atlases](CONFERENCE-ATLAS.md)) |

To rebuild: `pip install -r requirements.txt`, then `python3 tools/check_atlas.py && python3 tools/build_atlas.py`.
