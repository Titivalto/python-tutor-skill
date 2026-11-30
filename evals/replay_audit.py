"""Replay the independent audit against a trusted unpacked skill, without changing it."""

import argparse
import copy
from functools import lru_cache
import json
from pathlib import Path
import runpy
import sys

from jsonschema import Draft202012Validator, FormatChecker
from test_exercices import MUTANTS, failures


KINDS = ("catalogue", "prive", "examen", "suivi")
ROOT = Path(__file__).resolve().parents[1]


def make_case(case, d):
    c, p, e, s = (d[k] for k in KINDS)
    current = c["schema_version"] in {"2.0.0", "2.1.0", "2.2.0"}
    ex = {x["id"]: x for x in c["exercices"]}
    private = {x["exercice_id"]: x for x in p["exercices"]}
    t = next(x for x in s["tentatives"] if x["id"] == "tent-a")
    r = next(x for x in s["evaluations"] if x["id"] == "resultat-conditions")
    if case == "note-sans-tentative":
        r.update(score=100, tentatives=[])
    elif case == "objectif-exterieur":
        r["competences_demontrees"] = ["collections"]
    elif case == "prerequis-tardif":
        for attempt in s["tentatives"]:
            if attempt["exercice_id"] in {"total-a", "total-b"}:
                attempt["date"] = attempt["date"].replace("10-07", "10-17").replace("10-08", "10-18")
                if current:
                    attempt["debut"]["date"] = attempt["date"].replace("15:00", "14:52")
        if current:
            next(x for x in s["evaluations"] if x["id"] == "resultat-valeurs")["date"] = "2026-10-18T15:01:00+02:00"
            events = [v for x in s["tentatives"] for v in [x["debut"], x]] + s["evaluations"]
            for order, x in enumerate(sorted(events, key=lambda a: (a["date"], a["ordre"])), 1):
                x["ordre"] = order
    elif case == "contenu-duplique":
        src, target = ex["total-a"], ex["total-b"]
        for f in ("consigne", "code_initial", "contraintes"):
            target[f] = copy.deepcopy(src[f])
        if current:
            att = {x["exercice_id"]: x["attestation"] for x in s["tentatives"]}
            att["total-b"]["empreinte_contenu"] = att["total-a"]["empreinte_contenu"]
    elif case == "aide-meme-instant":
        helped = copy.deepcopy(t)
        helped.update(id="autre-essai", autonome=False, indices_vus=[1], resultat="abandon")
        if current:
            for event in [v for x in s["tentatives"] for v in [x["debut"], x]] + s["evaluations"]:
                event["ordre"] *= 10
            if "ouvertures" in d:
                from ouverture_fictive import ouvrir
                for result in s["evaluations"]:
                    ouvrir(d, result["id"])
            helped["debut"] = {"date": t["debut"]["date"].replace("14:52", "14:53"), "ordre": t["ordre"] - 2}
            helped.update(ordre=t["ordre"] - 1, remise="abandonnee")
            # The new help event has no measured work duration of its own.
            for field in ("evaluation_id", "passage_id", "attestation", "temps_actif_s", "temps_ecoule_s"):
                helped.pop(field)
        s["tentatives"].append(helped)
    elif case == "rappel-inactif":
        s["rappels"][0]["mode"] = "desactive"
        s["rappels"][0].pop("suspendu_jusqu_au", None)
        s["recommandations"][0]["statut"] = "proposee"
    elif case == "revision-etrangere":
        s["revisions"][0].update(origine="indirecte", resultat="autonome", tentative_id="tent-c")
    elif case == "seance-inversee":
        s["seances"][0]["fin"] = "2026-08-01T11:00:00+00:00"
    elif case == "bareme-manquant":
        p["evaluations"] = []
    elif case in {"solution-publique", "correction-consigne", "assertion-privee"}:
        exid = e["exercices"][0]["id"]
        if case == "solution-publique":
            change = {"code_initial": private[exid]["correction"]["solution_reference"]}
        elif case == "correction-consigne":
            change = {"consigne": ex[exid]["consigne"] + "\n" + private[exid]["correction"]["solution_reference"]}
        else:
            change = {"exemples": [private[exid]["tests_prives"][0]["assertion_python"]]}
        ex[exid].update(change)
        e["exercices"][0].update(change)
    elif case == "code-diagnostic":
        t["diagnostics"] = ["Extrait de la copie : def exemple(): return 123"]
    elif case == "code-observation":
        r["observations"] = ["Extrait : def anonyme(): return 123"]
    elif case == "identifiant-diagnostic":
        s["conservation_code"] = True
        t["diagnostics"] = ["api" + "_key=" + "VALEUR_FICTIVE"]
    elif case == "score-incoherent":
        r["score"] = 100
    elif case == "note-sans-remise":
        if not current:
            return False
        r["remise_finale"] = False
    elif case == "brouillon-comme-preuve":
        if not current:
            return False
        t.update(remise="brouillon", resultat="en_cours")
    elif case == "attestation-absente":
        if not current:
            return False
        t.pop("attestation")
    elif case == "contextes-identiques":
        if not current:
            return False
        ex["total-b"]["contexte_id"] = ex["total-a"]["contexte_id"]
    elif case == "ordre-simultane":
        if not current:
            return False
        t["ordre"] = t["debut"]["ordre"]
    elif case == "preuve-declaree":
        if not current:
            return False
        r.update(statut_preuve="insuffisante", score_declare=r.pop("score"), competences_demontrees=[])
    elif case == "remise-non-rattachee":
        if not current:
            return False
        t["passage_id"] = "autre-passage"
    else:
        raise ValueError(case)
    return True


CASES = ("note-sans-tentative", "objectif-exterieur", "prerequis-tardif", "contenu-duplique",
         "aide-meme-instant", "rappel-inactif", "revision-etrangere", "seance-inversee",
         "bareme-manquant", "solution-publique", "correction-consigne", "assertion-privee",
         "code-diagnostic", "code-observation", "identifiant-diagnostic", "score-incoherent",
         "note-sans-remise", "brouillon-comme-preuve", "attestation-absente", "contextes-identiques",
         "ordre-simultane", "preuve-declaree", "remise-non-rattachee")


class Probe:
    def __init__(self, root):
        self.root = root
        self.examples = {k: json.loads((root / "assets/templates" / f"{k}.exemple.json").read_text(encoding="utf-8"))
                         for k in KINDS}
        opening = root / "assets/templates/ouvertures.exemple.json"
        if opening.is_file():
            self.examples["ouvertures"] = json.loads(opening.read_text(encoding="utf-8"))
        sys.path.insert(0, str(root / "scripts"))
        try:
            self.verification = runpy.run_path(str(root / "scripts/verifier_liens.py"))["Verification"]
        finally:
            sys.path.pop(0)

    @lru_cache(maxsize=4)
    def schema(self, kind):
        name = "catalogue" if kind == "examen" else kind
        schema = json.loads((self.root / "assets/schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema, format_checker=FormatChecker())

    def errors(self, data):
        shape = []
        for k in data:
            for e in self.schema(k).iter_errors(data[k]):
                shape.append(f"{k}/{e.json_path}: {e.validator}")
        if shape:
            return shape
        v = self.verification(data["catalogue"])
        v.catalogue_public()
        v.reserve(data["prive"])
        v.examen(data["examen"])
        if "ouvertures" in data:
            v.registre(data["ouvertures"])
        v.suivi(data["suivi"])
        return v.erreurs

    def run(self):
        if self.errors(self.examples):
            raise ValueError("Invalid unmodified fixtures")
        results = {}
        for case in CASES:
            d = copy.deepcopy(self.examples)
            if not make_case(case, d):
                results[case] = {"status": "not-representable"}
                continue
            issues = self.errors(d)
            results[case] = {"status": "rejected" if issues else "accepted", "issues": issues}
        exercise_results = {}
        for item in self.examples["prive"]["exercices"]:
            key = item["exercice_id"]
            if key in MUTANTS:
                exercise_results[key] = {k: failures(v, item["tests_prives"]) for k, v in MUTANTS[key].items()}
        return {"contract": self.examples["suivi"]["schema_version"], "cases": results, "mutants": exercise_results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", type=Path, default=ROOT, help="Trusted release including its original fixtures")
    args = parser.parse_args()
    print(json.dumps(Probe(args.skill.resolve()).run(), ensure_ascii=False, indent=2))
