"""Monter un passage synthétique avant de tester le journal; réservé aux exemples de confiance."""

from copy import deepcopy
from pathlib import Path
import sys


def outils():
    # Keep optional old-release replays isolated from the current validator imports.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    try:
        import regles

        return regles
    finally:
        sys.path.pop(0)


def preparer_regle(docs, ev):
    cat = docs["catalogue"]
    skills = {c["id"]: c for c in cat["competences"]}
    exercises = {e["id"]: e for e in cat["exercices"]}
    rule = ev["regle_validation"]
    regles = outils()
    rule["prerequis"] = sorted(
        set().union(*(regles.prerequis_exercice(exercises[k], skills) for k in ev["exercices"]))
    )
    rule["criteres_pratiques"] = {
        k: list(skills[k]["criteres_pratiques"]) for k in ev["competences"]
    }
    return exercises


def ouvrir(docs, passage, seuils=None, debut=None):
    """Prepare a different synthetic sitting. Never called by the validator or test assertions."""
    if "ouvertures" not in docs:
        return
    reg = docs["ouvertures"]
    journal = docs["suivi"]
    result = next(r for r in journal["evaluations"] if r["id"] == passage)
    ev = next(e for e in docs["catalogue"]["evaluations"] if e["id"] == result["evaluation_id"])
    rule = ev["regle_validation"]
    if seuils is not None:
        rule["seuils"] = deepcopy(seuils)
    ex = preparer_regle(docs, ev)
    regles = outils()
    packet = regles.sujet_public(docs["catalogue"], ev, ex)
    if docs["examen"]["evaluation"]["id"] == ev["id"]:
        docs["examen"] = deepcopy(packet)
    ts = [t for t in journal["tentatives"] if t["id"] in result["tentatives"]]
    start = debut or min((t["debut"] for t in ts), key=lambda e: e["ordre"])
    o = dict(
        passage_id=passage,
        evaluation_id=ev["id"],
        date=start["date"],
        ordre=start["ordre"],
        regle_id=rule["id"],
        regle_version=rule["version"],
        empreinte_sujet=regles.empreinte_document(packet),
        concordance_sujet="confirmee",
    )
    reg["passages"] = [old for old in reg["passages"] if old["passage_id"] != passage] + [o]
    result["empreinte_ouverture"] = regles.empreinte_ouverture(reg, o)
    last = max(ts, key=lambda t: t["ordre"])
    result["soumission_finale"] = {k: last[k] for k in ("date", "ordre")}
    for t in ts:
        element = ex[t["exercice_id"]]
        if "attestation" in t:
            targets = set(element["competences"]).intersection(ev["competences"])
            if targets:
                t["attestation"]["criteres_observes"] = sorted(
                    set.union(*(regles.criteres_requis(element, rule, k) for k in targets))
                )
