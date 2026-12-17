"""Pre-experiment checks. PDF text only locates possible alternative evidence.
The visual decisions and their limits are in data/final/ANNOTATION_AUDIT.md.
"""

import re
import subprocess
import unicodedata

from assets import digest
from corpus import DATA, SOURCES, check, read
from corpus_check import rows
from reader_eval import norm
from reader_fixture import save_json

# PDF-page, visually read string, expected short answer, invalid near answer,
# search cues in the question, broad search cues in the PDF text layer.
# Search cues are conjunctions. They do not rank pages or require an answer hit.
CASES = {
    "q001": ("S5-6", "39.215", "39 215", "142 940", "Nice étrangers 1911", "Nice 1911"),
    "q002": (
        "S3-4",
        "224 564",
        "224 564",
        "444 613",
        "1896 1901 supposant",
        "1896 1901 étranger",
    ),
    "q003": (
        "S1-2",
        "3 novembre 1881",
        "3 novembre 1881",
        "31 décembre 1901",
        "décret 1881 décembre",
        "décret 1881",
    ),
    "q004": (
        "B4-63",
        "مجموع الوسطين",
        "مجموع الوسطين",
        "وسط بلدي",
        "180 575 logements 2014",
        "logements Ariana",
    ),
    "q005": (
        "B2-40",
        "19",
        "19",
        "87",
        "Ariana non communal féminine 10 14",
        "Ariana sexe âge",
    ),
    "q006": (
        "F4-1",
        "53 %",
        "53 %",
        "56 %",
        "2016 2022 communes",
        "communes région 2016 2022",
    ),
    "q007": ("F3-2", "Orne", "Orne", "Manche", "jaune bas 2016 2022", "Orne 2016 2022"),
    "q008": ("S2-8", "418", "418", "325", "300 1876 1881", "communes 1876 1881"),
    "q009": ("S1-6", "66,279", "66 279", "53 397", "Nice 1876 1881", "Nice 1881"),
    "q010": (
        "S3-5",
        "PORTUGAL",
        "Portugal",
        "Italie",
        "Espagne Russie verticalement",
        "États européens",
    ),
    "q011": (
        "F5-3",
        "+0,75",
        "+0,75 %",
        "+0,35 %",
        "intercommunalité droite 2017 2023",
        "intercommunalité évolution",
    ),
    "q012": (
        "B3-42",
        "حسب الولاية",
        "حسب الولاية",
        "حسب الفئة",
        "entrées sorties 2009 2014",
        "migrants 2009 2014",
    ),
    "q013": (
        "B5-137",
        "Taux d’emploi (%)",
        "Taux d’emploi (%)",
        "Taux d’activité (%)",
        "communal 47,1 31,7 62,5",
        "active Ariana",
    ),
    "q014": (
        "B1-53",
        "التوزيع النسبي",
        "التوزيع النسبي",
        "التوزيع",
        "fonctionnel sexe âge",
        "population sexe âge",
    ),
    "q015": ("S4-4", "4 560", "4 560", "3 374", "Ain moins 1901 1906", "Ain 1906"),
    "q016": (
        "B4-65",
        "1994",
        "1994",
        "2004",
        "non communal gauche 19 153",
        "logements Ariana",
    ),
    "q017": (
        "F1-4",
        "67 585",
        "67 585",
        "67 571",
        "Calais 2022 classement",
        "Calais peuplées",
    ),
    "q018": (
        "S2-11",
        "40 et au dessus",
        "40",
        "30",
        "rectangle noir communes",
        "communes 100 habitants",
    ),
    "q019": ("S5-4", "3.374", "3 374", "4 560", "Ain moins 1906 1911", "Ain 1906"),
    "q020": (
        "F2-1",
        "523 342",
        "523 342",
        "525 558",
        "Aisne 2023 janvier",
        "Aisne département",
    ),
    "q021": (
        "S4-7",
        "Toulon",
        "Toulon",
        "Reims",
        "Havre 1906 troisième droite",
        "Havre 1906",
    ),
    "q022": (
        "B5-136",
        "بن عروس",
        "بن عروس",
        "أريانة",
        "tous 13,1 18,2 10,4",
        "activité chômage",
    ),
    "q023": (
        "F3-1",
        "10ᵉ",
        "10",
        "8",
        "Normandie métropolitain 2022",
        "Normandie rang",
    ),
    "q024": (
        "B3-33",
        "40893",
        "40 893",
        "11 795",
        "même gouvernorat masculins 5 9",
        "migrants 2009 2014",
    ),
    "q025": (
        "F4-2",
        "641 657",
        "641 657",
        "648 901",
        "Vendée 2011 2016 2022",
        "Vendée population",
    ),
    "q026": (
        "F5-1",
        "56 %",
        "56 %",
        "53 %",
        "2017 2023 communes",
        "communes région 2017 2023",
    ),
    "q027": (
        "B2-42",
        "نسبة الأمية",
        "نسبة الأمية",
        "نسبة",
        "pourcentages 10 tous milieux",
        "gouvernorat âge sexe",
    ),
    "q028": (
        "F1-1",
        "9,1 %",
        "9,1 %",
        "9,1",
        "métropolitaine 2022 janvier",
        "Hauts France métropolitaine",
    ),
    "q029": ("F2-3", "10ᵉ", "10", "1", "titre Lille national 2023", "Lille peuplées"),
    "q030": (
        "B1-44",
        "90.0",
        "90,0 %",
        "90,8 %",
        "Ariana urbanisation 2004",
        "Ariana 2004",
    ),
}


def tokens(s):
    plain = unicodedata.normalize("NFKD", s.casefold())
    return set(
        re.findall(
            r"[a-z]+|\d+(?:,\d+)?",
            "".join(c for c in plain if not unicodedata.combining(c)),
        )
    )


def page_text(p):
    n = str(p["pdf_page"])
    return subprocess.check_output(
        ["pdftotext", "-layout", "-f", n, "-l", n, SOURCES / (p["doc"] + ".pdf"), "-"],
        encoding="utf8",
    )


def inside(box, area):
    a, b, c, d = box
    x, y, u, v = area
    return x <= a < c <= u and y <= b < d <= v


def run():
    for d in read(DATA / "sources.json"):
        check(digest(SOURCES / (d["id"] + ".pdf")) == d["sha256"], d["id"])
    pages = read(DATA / "pages.json")
    texts = {k: tokens(page_text(p)) for k, p in pages.items()}
    check(len(texts) == 45 and all(texts.values()), "Missing PDF text")
    items = {}
    for q, g in zip(rows("questions.jsonl"), rows("gold.jsonl"), strict=True):
        key = q["id"]
        source, printed, answer, reject, conditions, cues = CASES[key]
        p = pages[g["page"]]
        check(
            key == g["id"]
            and key not in items
            and source == f"{p['doc']}-{p['pdf_page']}",
            key + " source",
        )
        check(tokens(conditions) <= tokens(q["question"]), key + " question")
        check(printed in [s for _, s in g["zones"]], key + " transcription")
        check(
            all(
                s.strip() and any(inside(box, a) for a in g["context"])
                for box, s in g["zones"]
            ),
            key + " context",
        )
        accepted = {norm(s) for s in g["answers"]}
        check(
            g["answers"][0] == answer
            and "" not in accepted
            and norm(reject) not in accepted,
            key + " answer",
        )
        check(
            all(
                bool(re.search("[\u0600-\u06ff]", s)) == g["requires_arabic"]
                for s in accepted
            ),
            key + " language",
        )
        if g["unit"] == "%":
            check(
                all(s.endswith("%") for s in accepted) and "%" in q["question"],
                key + " percent",
            )
        if key == "q008":
            check(norm("323") not in accepted and "1886" not in q["question"], key)
        if key == "q013":
            check(all("%" in s for s in accepted), key)
        check(
            all(norm(s) not in norm(q["question"]) for s in g["answers"]),
            key + " literal answer in query",
        )
        hits = [k for k, t in texts.items() if tokens(cues) <= t]
        items[key] = {
            "source": source,
            "target": g["page"],
            "competitor": g["competitor"],
            "cues": cues,
            "text_hits": hits,
        }
        print(
            key,
            source,
            " ".join(f"{pages[k]['doc']}-{pages[k]['pdf_page']}" for k in hits),
        )
    check(len(items) == len(CASES) == 30, "Coverage")
    check(
        all(i["target"] in i["text_hits"] for i in items.values()),
        "Inspect missing primary cues",
    )
    save_json(
        DATA / "annotation_checks.json",
        {
            "comparisons": len(items) * len(texts),
            "non_targets": len(items) * (len(texts) - 1),
            "items": items,
        },
    )


if __name__ == "__main__":
    run()
