#!/usr/bin/env python3
"""Chapter 18: the public FOSSEE OpenModelica pages as a table, and how their titles line up with this textbook's chapters (stdlib only).

Nothing here is fetched.  The data are two tables written below, copied by hand from pages that were read on CHECKED:

* BOOKS: the "Completed Books" list of the Textbook Companion Project (ref 35), Sl No 1..68.  Only the title and the year in the
  column "Year of Completion" are kept (no authors, no contributors, no institutions).  The year is the year the companion was
  completed, not the year the book was published (the page of book 5 gives its publication year as 2010, the list says 2017).
* RESOURCES: the counts that the other pages state or list (refs 35, 37, 303), each with the way it was read.

KEYWORDS are the one rule that links a title to a chapter: a title contains the word (case-insensitive).  It reads titles only; the
contents of the companions were not read, so a match never means "the same content".  Nothing of FOSSEE is downloaded or run.

    books.csv         the 68 rows and the keywords each title contains
    keyword_map.csv   keyword, chapters, number of titles
    resources.csv     the RESOURCES table
    completed_by_year.svg   books completed per year
    keyword_counts.svg      titles per keyword
"""
import csv
import sys
from pathlib import Path

import svgplot

TOPIC = 'fossee-map'
CHAPTERS = ('book/chapters/18-fossee.md', 'book/exercises/18-fossee.md')
CHECKED = '2026-12-03'

BASE = 'https://om.fossee.in/textbook-companion/textbook-run/'
# (Sl No, run id in the URL, title, Year of Completion) as listed on the page of ref 35
BOOKS = (
    (1, 2, 'Basic Principles and Calculations In Chemical Engineering', 2017),
    (2, 6, 'Elementary Differential Equations and Boundary Value Problems', 2017),
    (3, 3, 'Fundamentals of Differential Equations', 2017),
    (4, 4, 'Chemical Reaction Engineering', 2017),
    (5, 10, 'Introduction to Chemical Engineering Thermodynamics (in SI Units)', 2017),
    (6, 5, 'Heat Transfer 10th Edition', 2017),
    (7, 9, 'Transport Processes And Unit Operations', 2017),
    (8, 11, 'Fluid Mechanics For Chemical Engineers', 2017),
    (9, 12, 'Elementary Principles of Chemical Processes', 2017),
    (10, 16, "Coulson & Richardson's Chemical Engineering. Fluid Flow, Heat Transfer And Mass Transfer", 2017),
    (11, 15, 'Stoichiometry', 2017),
    (12, 14, 'Fluid Mechanics', 2017),
    (13, 13, 'Unit Operations Of Chemical Engineering', 2017),
    (14, 7, 'Elements of Chemical Reaction Engineering', 2017),
    (15, 20, 'Numerical Methods For Engineers', 2017),
    (16, 8, 'Chemical, Biochemical and Engineering Thermodynamics', 2017),
    (17, 22, 'A Heat Transfer Textbook', 2017),
    (18, 21, 'Fundamentals of Engineering Heat and Mass Transfer (SI Units)', 2017),
    (19, 17, 'Principles of Unit Operations', 2018),
    (20, 24, 'Engineering Heat Transfer', 2018),
    (21, 26, "Munson, Young and Okiishi's Fundamentals of Fluid Mechanics", 2018),
    (22, 29, "Coulson & Richardson's Chemical Engineering Volume 2. Particle Technology and Separation Processes", 2018),
    (23, 34, 'Fundamentals of Internal Combustion Engines', 2018),
    (24, 25, 'Fundamentals Of Thermodynamics', 2018),
    (25, 33, 'Modern Power System Analysis', 2018),
    (26, 32, 'Elements Of Power System Analysis', 2018),
    (27, 37, 'A Comprehensive Textbook of Applied Physics', 2018),
    (28, 41, 'Mechanical Metallurgy', 2018),
    (29, 39, 'Concepts of Modern Physics', 2018),
    (30, 42, 'Heat Transfer: Principles and Applictions', 2019),
    (31, 38, 'Introduction to Heat Transfer', 2019),
    (32, 40, 'Fluid Mechanics', 2019),
    (33, 52, 'Linear Algebra', 2019),
    (34, 45, 'Transport Phenomena', 2019),
    (35, 43, 'Chemical Reaction Engineering - I', 2019),
    (36, 63, 'Fundamentals of Aerodynamics', 2019),
    (37, 48, 'Thermodynamics An Engineering Approach', 2019),
    (38, 61, 'Modern Control System Theory', 2019),
    (39, 62, 'Introduction to Flight', 2019),
    (40, 64, 'Modern Compressible Flow: With Historical Perspective', 2019),
    (41, 67, 'Gas Turbines And Jet Propulsion', 2019),
    (42, 69, 'Engineering Mechanics Dynamics', 2019),
    (43, 70, 'Introduction To Dynamics', 2019),
    (44, 50, 'Heat Transfer', 2019),
    (45, 51, 'An Introduction to Thermodynamics', 2019),
    (46, 49, 'Chemical Process Principles: Material and Energy Balances (Part - 1)', 2019),
    (47, 72, 'Engineering Mechanics Dynamics', 2019),
    (48, 73, 'Engineering Fluid Mechanics', 2019),
    (49, 68, "Schaum's Outline of Physical Science", 2019),
    (50, 56, 'Introductory Fluid Mechanics', 2019),
    (51, 60, 'Linear Algebra and Its Applications', 2019),
    (52, 36, 'Heat Transfer', 2019),
    (53, 71, 'Engineering Fluid Mechanics', 2019),
    (54, 76, 'Vector Mechanics For Engineers Dynamics', 2019),
    (55, 77, 'Engineering Mechanics Volume II:Dynamics', 2019),
    (56, 78, 'Elements Of Electricity', 2019),
    (57, 75, 'Engineering Thermodynamics', 2020),
    (58, 66, 'Principles Of Heat Transfer', 2020),
    (59, 80, 'Basic Fluid Mechanics And Hydraulic Machines', 2020),
    (60, 74, 'Semiconductor Physics and Devices', 2020),
    (61, 79, 'Introductory Circuit Analysis', 2020),
    (62, 84, 'Principles Of Analog Electronics', 2020),
    (63, 83, 'Analog And Digital Electronics', 2020),
    (64, 85, 'The Fields Of Electronics', 2020),
    (65, 88, 'A Textbook Of Chemical Engineering Thermodynamics', 2020),
    (66, 87, 'Fluid Flow For The Practicing Chemical Engineer', 2020),
    (67, 86, 'Fluid Mechanics: Fundamentals And Applications', 2020),
    (68, 81, 'Fundamentals Of Engineering Thermodynamics', 2021),
)

# (word in the title, chapters of this textbook with the nearest subject, label)
KEYWORDS = (
    ('heat transfer', '08・10', 'heat'),
    ('fluid', '09', 'fluid'),
    ('thermodynamics', '14・15', 'thermo'),
    ('chemical', '17', 'chemical'),
    ('control', '28', 'control'),
)

# (key, what is counted, ref number, count, unit, how it was read, nearest chapters by the titles)
# 35 and 37 were fetched as whole pages; 303 only as a summary of the search page (the server answered a plain request with 403).
RESOURCES = (
    ('completed', 'Completed Books', '35', len(BOOKS), '冊', '本文を取得', '下の表'),
    ('journal', 'Journal Publications', '37', 2, '件', '本文を取得', '17'),
    ('conference', 'Conference Proceedings', '37', 5, '件', '本文を取得', '-'),
    ('fellowship', 'Fellowship/Internship Report', '37', 14, '件', '本文を取得', '-'),
    ('spoken', 'Spoken Tutorial (OpenModelica)', '303', 14, '本', '要旨のみ', '03・04・19'),
)
YEARS = (2017, 2018, 2019, 2020, 2021)
MIX_M1, MIX_M2, MIX_W1, MIX_W2 = 1.0, 3.0, 0.2, 0.4   # kg/s, kg/s, -, -


def hits(title, word):
    return word in title.lower()


def build(out_dir):
    out_dir = Path(out_dir)
    # the list is numbered 1..68 without gaps, and the run id is unique
    if [b[0] for b in BOOKS] != list(range(1, 69)) or len({b[1] for b in BOOKS}) != len(BOOKS):
        raise AssertionError('BOOKS must be Sl No 1..68 with unique run ids')
    if {b[3] for b in BOOKS} != set(YEARS):
        raise AssertionError('unexpected completion years')
    by_year = {y: sum(1 for b in BOOKS if b[3] == y) for y in YEARS}
    if sum(by_year.values()) != len(BOOKS):
        raise AssertionError('the years do not add up')
    counts = {w: sum(1 for b in BOOKS if hits(b[2], w)) for w, _, _ in KEYWORDS}
    heat_fluid = sum(1 for b in BOOKS if hits(b[2], 'heat transfer') and hits(b[2], 'fluid'))
    three = ('heat transfer', 'fluid', 'thermodynamics')
    union3 = sum(1 for b in BOOKS if any(hits(b[2], w) for w in three))
    with (out_dir / 'books.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('sl_no', 'run_id', 'title', 'year_of_completion', 'keywords'))
        for sl, run, title, year in BOOKS:
            w.writerow((sl, run, title, year, ' '.join(lab for k, _, lab in KEYWORDS if hits(title, k))))
    with (out_dir / 'keyword_map.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('keyword', 'chapters', 'titles'))
        for k, ch, _ in KEYWORDS:
            w.writerow((k, ch, counts[k]))
    with (out_dir / 'resources.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(('item', 'ref', 'count', 'unit', 'how_read', 'chapters', 'checked'))
        for _, item, ref, n, unit, how, ch in RESOURCES:
            w.writerow((item, ref, n, unit, how, ch, CHECKED))
    svgplot.bar_chart(
        out_dir / 'completed_by_year.svg', [str(y) for y in YEARS], [by_year[y] for y in YEARS],
        title='Completed Books of the FOSSEE Textbook Companion Project, by year of completion',
        desc=f'Bar chart of the {len(BOOKS)} books on the list, by the Year of Completion column: '
             + ', '.join(f'{y} {by_year[y]}' for y in YEARS) + '. Read on ' + CHECKED + '.',
        y_label='books (count)', y_min=0, y_max=30)
    svgplot.bar_chart(
        out_dir / 'keyword_counts.svg', [k for k, _, _ in KEYWORDS], [counts[k] for k, _, _ in KEYWORDS],
        title='Titles on the Completed Books list that contain a keyword',
        desc='Bar chart of how many of the ' + str(len(BOOKS)) + ' titles contain each word: '
             + ', '.join(f'{k} {counts[k]}' for k, _, _ in KEYWORDS) + '. A title can contain more than one word.',
        y_label='titles (count)', y_min=0, y_max=15)
    # the chapter's own check, not a FOSSEE value: a mixer without reaction or accumulation (kg/s, mass fraction)
    m_out = MIX_M1 + MIX_M2
    comp = MIX_M1 * MIX_W1 + MIX_M2 * MIX_W2
    values = {
        'm_out': f'{m_out:g}', 'comp': f'{comp:g}', 'w_out': f'{100 * comp / m_out:g}',
        'n_books': str(len(BOOKS)),
        'pct_2019': f'{100 * by_year[2019] / len(BOOKS):.1f}',
        'heat_fluid': str(heat_fluid), 'union3': str(union3),
        'sum3': str(sum(counts[w] for w in three)),
    }
    values.update({f'y{y}': str(by_year[y]) for y in YEARS})
    values.update({f'kw_{lab}': str(counts[k]) for k, _, lab in KEYWORDS})
    values.update({f'res_{r[0]}': str(r[3]) for r in RESOURCES})
    return values


def CLAIMS(values):
    v = values
    return [
        f'{v["n_books"]} 冊',
        *[f'{y} 年 {v[f"y{y}"]} 冊' for y in YEARS],
        f'Journal Publications {v["res_journal"]} 件', f'Conference Proceedings {v["res_conference"]} 件',
        f'Fellowship/Internship Report {v["res_fellowship"]} 件', f'{v["res_spoken"]} 本',
        f'{v["m_out"]} kg/s', f'{v["comp"]} kg/s', f'{v["w_out"]}%',
        f'{v["pct_2019"]}%',f'重なり {v["heat_fluid"]} 冊', f'和集合 {v["union3"]} 冊',
    ]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
