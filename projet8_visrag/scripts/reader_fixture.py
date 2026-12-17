"""Diagnostic fictif. Les réponses et les zones ne sont jamais transmises au générateur."""

import io
import json
import shutil

from assets import ROOT, digest
from PIL import Image, ImageDraw, ImageFont, features

# Four questions from the initial three-page smoke test. The fourth has bilingual evidence.
# Two additional test sheets change ONLY the Arabic and French facts being queried.
CASES = [
    (
        "ouverture",
        "p1",
        "À quelle heure ouvre la bibliothèque universitaire ?",
        ["8h30", "08h30", "08:30", "8:30"],
    ),
    ("pluie", "p2", "Quelle quantité de pluie est tombée en août ?", ["97 mm"]),
    (
        "bus_fr",
        "p3",
        "À quelle heure part le bus pour le marché ?",
        ["09h40", "9h40", "09:40", "9:40"],
    ),
    (
        "bus_ar",
        "p3",
        "متى تنطلق الحافلة إلى السوق؟",
        [
            "09h40",
            "9h40",
            "09:40",
            "9:40",
            "التاسعة وأربعين دقيقة صباحا",
            "الساعة التاسعة وأربعين دقيقة صباحا",
        ],
    ),
]
for page, room, day in [("p4", "36", "الأحد"), ("p5", "82", "الخميس")]:
    CASES.extend(
        [
            (
                "salle_" + page,
                page,
                "Quel est le numéro de la salle de réunion ? Donne uniquement le numéro.",
                [room],
            ),
            (
                "jour_ar_" + page,
                page,
                "في أي يوم تُقام ورشة التصوير؟ اذكر اسم اليوم فقط.",
                [day, "يوم " + day],
            ),
            (
                "jour_fr_" + page,
                page,
                "Quel jour a lieu l’atelier de photographie ? Réponds par le jour en français.",
                ["dimanche" if page == "p4" else "jeudi"],
            ),
            (
                "places_" + page,
                page,
                "كم عدد المقاعد المتاحة؟ اذكر الرقم فقط.",
                ["25" if page == "p4" else "48"],
            ),
            (
                "absent_" + page,
                page,
                "Quel est le tarif du stationnement ?",
                ["INSUFFISANT"],
            ),
        ]
    )


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def degrade(im):
    scale = tuple(round(x * 0.6) for x in im.size)
    buf = io.BytesIO()
    im.resize(scale, Image.Resampling.LANCZOS).save(buf, format="JPEG", quality=55)
    buf.seek(0)
    return Image.open(buf).convert("RGB").resize(im.size, Image.Resampling.LANCZOS)


def setup(out):
    if not features.check("raqm"):
        raise RuntimeError("RAQM required for correctly shaped Arabic")
    images = out / "pages"
    images.mkdir()
    src = ROOT / "runs/gpu-01/index"
    ann = {}
    # Source coordinates in PDF points, scaled by the 200 dpi renderer.
    for i, (title, rows) in enumerate(
        [
            (
                "Bibliothèque universitaire",
                [
                    ("Ouverture", "08 h 30"),
                    ("Fermeture", "18 h 00"),
                    ("Durée du prêt", "14 jours"),
                ],
            ),
            (
                "Pluie et précipitations",
                [("Juillet", "42 mm"), ("Août", "97 mm"), ("Septembre", "61 mm")],
            ),
            (
                "Horaires des bus",
                [
                    ("Gare routière", "07 h 15"),
                    ("Marché", "09 h 40"),
                    ("Port", "11 h 05"),
                ],
            ),
        ]
    ):
        key = "p" + str(i + 1)
        shutil.copyfile(src / f"controle.pdf_{i}.png", images / (key + ".png"))
        regions = []

        def zone(lang, bounds, text, regions=regions):
            regions.append([lang, [round(x * 200 / 72) for x in bounds], text])

        zone("fr", (45, 96, 550, 162), title)
        for j, (label, value) in enumerate(rows):
            y = 300 + 60 * j
            zone("fr", (50, y, 350, y + 60), label)
            zone("value", (350, y, 546, y + 60), value)
        if key == "p3":
            zone("ar", (48, 510, 548, 542), "مواعيد الحافلات")
            zone(
                "ar",
                (48, 542, 548, 620),
                "تنطلق الحافلة إلى السوق في الساعة التاسعة وأربعين دقيقة صباحا.",
            )
        ann[key] = regions
    fonts = {
        k: ImageFont.truetype("/usr/share/fonts/noto/" + v, sz)
        for k, v, sz in [
            ("fr", "NotoSans-Regular.ttf", 49),
            ("ar", "NotoSansArabic-Regular.ttf", 58),
        ]
    }
    (out / "transcript").mkdir()
    for key, room, day in [("p4", "36", "الأحد"), ("p5", "82", "الخميس")]:
        lines = [
            ("fr", "Centre culturel du littoral"),
            ("fr", "Programme des activités"),
            ("fr", "Salle de réunion : " + room),
            ("fr", "Clôture des inscriptions le 17 août."),
            ("ar", "المركز الثقافي"),
            ("ar", "تقام ورشة التصوير يوم " + day),
            ("ar", "تبدأ دروس الخط في الصباح"),
            ("ar", "عدد المقاعد المتاحة " + ("٢٥" if key == "p4" else "٤٨")),
            ("fr", "Données fictives pour le contrôle technique"),
        ]
        (out / "transcript" / (key + ".txt")).write_text(
            "\n".join(text for _, text in lines) + "\n"
        )
        im = Image.new("RGB", (1653, 2339), "white")
        draw = ImageDraw.Draw(im)
        ann[key] = []
        for j, (lang, s) in enumerate(lines):
            y = [215, 400, 590, 780, 1050, 1260, 1470, 1680, 2130][j]
            pt, anchor, direction = (
                (1515, "rm", "rtl") if lang == "ar" else (138, "lm", "ltr")
            )
            kwargs = {
                "font": fonts[lang],
                "anchor": anchor,
                "direction": direction,
                "language": lang,
            }
            box = draw.textbbox((pt, y), s, **kwargs)
            assert box[0] > 50 and box[2] < 1603
            draw.text((pt, y), s, fill="#172c42", **kwargs)
            ann[key].append([lang, [40, y - 90, 1613, y + 90], s])
        im.save(images / (key + ".png"), dpi=(200, 200))
    for key in ann:
        with Image.open(images / (key + ".png")) as im:
            degrade(im.convert("RGB")).save(
                images / (key + "_degraded.png"), dpi=(200, 200)
            )
    save_json(out / "zones.json", ann)
    save_json(
        out / "questions.json",
        [{"id": k, "page": p, "question": q} for k, p, q, _ in CASES],
    )
    save_json(out / "gold.json", {k: refs for k, _, _, refs in CASES})
    save_json(
        out / "pages_sha256.json",
        {p.name: digest(p) for p in sorted(images.glob("*.png"))},
    )
    return ann
