"""French annexes computed from the sealed records and the support review."""

import sys
from pathlib import Path

from final_common import DATA, METHODS, QUALITIES, check, read, rows


def fmt(val, n=1):
    return f"{val:.{n}f}".replace(".", ",")


def rate(x, n=30):
    return f"{x}/{n} ({fmt(100 * x / n)} %)"


def tab(head, lines):
    def row(values):
        return (
            "| "
            + " | ".join(str(s).replace("|", "\\|").replace("\n", " ") for s in values)
            + " |"
        )

    return "\n".join([row(head), row(["---"] * len(head)), *[row(r) for r in lines]])


names = {
    "text": "Text-RAG",
    "vis": "VisRAG",
    "original": "Original",
    "degraded": "Dégradé",
    "exact": "Exactitude",
    "r1": "R@1",
    "r5": "R@5",
    "supported": "Appuyée",
}


def run(out):
    s = read(out / "summary.json")
    check(s["support_review"], "support pending")
    a = read(out / "audit.json")
    r = read(out / "reader-C.json")
    o = read(out / "ocr.json")
    render = read(out / "render.json")
    methods = s["methods"]
    doc = []
    add = doc.append
    add("# Projet 8 · Tableaux de contrôle")
    add(
        "Les phases A et B partent du premier résultat. La phase C impose la page originale annotée. Chaque phase porte sur les mêmes 30 questions. La colonne ±5 % est secondaire et conserve les contraintes d’unité."
    )
    add(
        tab(
            [
                "Phase",
                "Système",
                "R@1",
                "R@5",
                "R@10",
                "MRR@10",
                "Exacte",
                "Appuyée",
                "±5 %",
                "Refus",
                "Erreurs techniques",
            ],
            [
                [
                    k[0],
                    names[k[2:]],
                    *[rate(d[b]) if b in d else "—" for b in ["r1", "r5", "r10"]],
                    fmt(d["mrr10"], 3) if d["mrr10"] is not None else "—",
                    *[rate(d[b]) for b in ["exact", "supported", "tol5"]],
                    d["refusal"],
                    d["errors"],
                ]
                for k, d in methods.items()
            ],
        )
    )
    add("## Comparaisons appariées")
    add(
        tab(
            [
                "Phase",
                "Indicateur",
                "Deux succès",
                "Texte seul",
                "Image seule",
                "Deux échecs",
                "Image − texte (points)",
                "IC 95 % indicatif",
            ],
            [
                [
                    ph,
                    names[key],
                    *[c[n] for n in ("both", "first_only", "second_only", "neither")],
                    fmt(c["delta_pp"]),
                    " à ".join(fmt(v) for v in c["ci95"]) if "ci95" in c else "—",
                ]
                for ph, obj in s["vis_minus_text"].items()
                for key, c in obj.items()
                if key in names
            ],
        )
    )
    add(
        "Pour l’exactitude stricte, 10 000 rééchantillonnages appariés par PDF, avec remise dans chaque profil, conservent les deux questions de chaque PDF. Graine 42. Les bornes sont les percentiles 2,5 et 97,5."
    )
    add("## Passage de A à B")
    add(
        tab(
            [
                "Système",
                "Indicateur",
                "Deux succès",
                "Perdus",
                "Gagnés",
                "Deux échecs",
                "B − A (points)",
            ],
            [
                [
                    names[m],
                    names[k],
                    *[d[n] for n in ("both", "first_only", "second_only", "neither")],
                    fmt(d["delta_pp"]),
                ]
                for m in METHODS
                for k, d in s["B_minus_A"][m].items()
                if k in names
            ],
        )
    )
    add("## Résultats exploratoires")
    for group in ["group", "type"]:
        add(
            tab(
                [
                    "Phase",
                    "Profil" if group == "group" else "Question",
                    "Système",
                    "R@1",
                    "R@5",
                    "MRR@10",
                    "Exacte",
                    "Appuyée",
                ],
                [
                    [
                        ph,
                        g,
                        names[m],
                        *[rate(d[b], d["n"]) if b in d else "—" for b in ["r1", "r5"]],
                        fmt(d["mrr10"], 3) if d["mrr10"] is not None else "—",
                        rate(d["exact"], d["n"]),
                        rate(d["supported"], d["n"]),
                    ]
                    for ph in "ABC"
                    for g in methods["A-text"][group]
                    for m in METHODS
                    for d in [methods[ph + "-" + m][group][g]]
                ],
            )
        )
    add("## Coûts hors ligne")
    add(
        "Le rendu commun à 200 dpi prend "
        + fmt(sum(x["render_s"] for x in render["pages"].values()), 2)
        + " s. La dégradation prend "
        + fmt(sum(x["degraded_transform_s"] for x in render["pages"].values()), 2)
        + " s. L’écriture des deux séries de PNG prend "
        + fmt(
            sum(
                x["degraded_write_s"] + x["original_write_s"]
                for x in render["pages"].values()
            ),
            2,
        )
        + " s. Ces opérations communes sont isolées des deux index."
    )
    add(
        tab(
            [
                "Qualité",
                "Système",
                "Vecteurs",
                "OCR (s)",
                "Encodage (s)",
                "Écriture (ms)",
                "Total (s)",
                "s/page",
                "Vecteurs .npy (Kio)",
                "OCR et index .json (Kio)",
            ],
            [
                [
                    names[v],
                    names[m],
                    d["vectors"],
                    fmt(d["ocr"], 2),
                    fmt(d["encode"], 2),
                    fmt(d["write"] * 1000, 2),
                    fmt(d["total"], 2),
                    fmt(d["total"] / 45, 3),
                    fmt(d["bytes"] / 1024),
                    fmt(d["aux_bytes"] / 1024),
                ]
                for v in QUALITIES
                for m in METHODS
                for d in [s["index"][v + "-" + m]]
            ],
        )
    )
    add(
        "Le total inclut la préparation des pages pour l’encodeur, l’OCR et l’écriture des index, hors chargement, relecture et contrôles externes. Les fichiers de requêtes, journaux, poids et images communes sont exclus des tailles des index. Les mesures incluent les lectures de fichiers et, pour E5, la vérification des empreintes OCR."
    )
    add("## Latence estimée hors chargement")
    add(
        "Chaque cellule donne la médiane et le 95ᵉ percentile en millisecondes. La dernière colonne est calculée après addition par requête. Les temps de génération incluent le décodage. Une seule passe par condition, avec synchronisation CUDA et échauffement hors test."
    )
    add(
        tab(
            [
                "Phase",
                "Système",
                "Question",
                "Classement",
                "Préparation",
                "Génération",
                "Total",
            ],
            [
                [
                    k[0],
                    names[k[2:]],
                    *[
                        " / ".join(
                            fmt(d["timing"][field][p] * 1000, 2) for p in ["p50", "p95"]
                        )
                        if field in d["timing"]
                        else "—"
                        for field in [
                            "encode_s",
                            "search_s",
                            "prepare_s",
                            "generate_s",
                            "total_s",
                        ]
                    ],
                ]
                for k, d in methods.items()
            ],
        )
    )
    add("## Ressources par processus")
    resources = [("Rendu", render["resources"])] + [
        ("OCR " + names[v], o["resources"][v]) for v in QUALITIES
    ]
    for m in METHODS:
        b = read(out / m / "search.json")
        resources.append((names[m] + " · contrôle et chargement", b["load_verify"]))
        for v in QUALITIES:
            for field, label in [
                ("index", "indexation"),
                ("reload", "relecture"),
                ("search", "recherche"),
            ]:
                resources.append(
                    (
                        names[m] + " · " + names[v] + " · " + label,
                        b["variants"][v][field],
                    )
                )
    resources.append(("Qwen · contrôle et chargement", r["load_verify"]))
    resources.extend([("Qwen · " + ph, d) for ph, d in r["phases"].items()])
    add(
        tab(
            [
                "Étape",
                "Temps (s)",
                "RAM RSS (Mio)",
                "GPU allouée (Mio)",
                "GPU réservée (Mio)",
            ],
            [
                [
                    label,
                    fmt(d["wall_s"], 3),
                    fmt(d["rss_mib"]),
                    *[
                        fmt(d[k]) if k in d else "—"
                        for k in ["allocated_mib", "reserved_mib"]
                    ],
                ]
                for label, d in resources
            ],
        )
    )
    add(
        "RSS du processus avec ses descendants échantillonnée toutes les 50 ms, avec possible double comptage de mémoire partagée. Pics CUDA selon l’allocateur PyTorch, réinitialisés par étape. Les processus se succèdent. Le lecteur est commun et les deux modalités alternent. La durée de campagne du début de la préparation à la fin de C est de "
        + fmt(s["campaign_s"], 1)
        + " s, y compris les intervalles entre étapes. Les chargements incluent la vérification des poids, hors démarrage de Python et sans purge du cache disque."
    )
    add("## Lecture et dégradation")
    add(
        tab(
            ["Qualité", "Modifications", "Caractères", "CER", "Zones vides sur 60"],
            [
                [
                    names[v],
                    z["edits"],
                    z["characters"],
                    fmt(z["cer"] * 100, 2) + " %",
                    z["empty"],
                ]
                for v, z in a["ocr"].items()
            ],
        )
    )
    add(
        "Le CER agrège les distances de Levenshtein sur les zones et les divise par le nombre de caractères de référence. Les mots sont sélectionnés par le centre de leur rectangle et gardés dans l’ordre TSV, avec normalisation NFC, espaces uniformisés et retrait des caractères de formatage. Le CER ne mesure pas la conservation des relations entre lignes et colonnes."
    )
    add(
        tab(
            [
                "Phase",
                "Système",
                "Entrée min–max",
                "Jetons visuels min–max",
                "Sortie min–max",
                "Sans fin explicite",
            ],
            [
                [
                    k[0],
                    names[k[2:]],
                    *[
                        "–".join(
                            str(int(d["timing"][field][p])) for p in ["min", "max"]
                        )
                        for field in ["input_tokens", "visual_tokens", "output_tokens"]
                    ],
                    d["capped"],
                ]
                for k, d in methods.items()
            ],
        )
    )
    add("## Sorties par question")
    add(
        "Les rangs sont ceux de la page attendue. Chaque réponse est précédée de la page fournie. ✓ indique une correspondance stricte et † une réponse également appuyée. Les journaux JSONL conservent les sorties brutes, y compris les sauts de ligne."
    )
    questions = {q["id"]: q["question"] for q in rows(DATA / "questions.jsonl")}
    for ph in "ABC":
        add("### Phase " + ph)
        entries = []
        for k in questions:
            x, y = [
                next(
                    t
                    for t in a["records"]
                    if t["phase"] == ph and t["method"] == m and t["id"] == k
                )
                for m in METHODS
            ]

            def display(t):
                return (
                    str(t["page"])
                    + " · "
                    + (t["answer"] or "∅")
                    + (" ✓" if t["exact"] else "")
                    + (" †" if t["proof_key"] and support[t["proof_key"]]["ok"] else "")
                )

            support = read(out / "support.json")
            entries.append(
                [
                    f"[{k}](../../data/final/review.html#{k})",
                    x["target"],
                    x["expected"],
                    x["rank"] or "—",
                    display(x),
                    y["rank"] or "—",
                    display(y),
                ]
            )
        add(
            tab(
                ["ID", "Cible", "Attendu", "Rang T", "Text-RAG", "Rang V", "VisRAG"],
                entries,
            )
        )
    (out / "TABLEAUX.md").write_text("\n\n".join(doc) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
