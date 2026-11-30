"""Run only the trusted demonstration fixtures checked into this release."""

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
MUTANTS = {
    "acces-atelier": {
        "constante": "def admissible(age, badge): return True",
        "borne": "def admissible(age, badge): return age > 16 or badge",
        "conjonction": "def admissible(age, badge): return age >= 16 and badge",
        "type": "def admissible(age, badge): return int(age >= 16 or badge)",
    },
    "livraison": {
        "constante": "def frais(montant, express): return 6",
        "borne": "def frais(montant, express): return (4 if montant <= 30 else 0) + (6 if express else 0)",
        "supplement": "def frais(montant, express): return 4 if montant < 30 else 0",
        "type": "def frais(montant, express): return float((4 if montant < 30 else 0) + (6 if express else 0))",
    },
    "total-a": {
        "constante": "def total(prix, quantite): return 0",
        "addition": "def total(prix, quantite): return prix + quantite",
        "signe": "def total(prix, quantite): return abs(prix * quantite)",
        "type": "def total(prix, quantite): return float(prix * quantite)",
    },
    "total-b": {
        "constante": "def secondes(heures): return 7200",
        "minutes": "def secondes(heures): return heures * 60",
        "decalage": "def secondes(heures): return (heures + 1) * 3600",
        "type": "def secondes(heures): return float(heures * 3600)",
    },
    "invites": {
        "mutation": "def ajouter(invites, nom):\n    invites.append(nom)\n    return invites",
        "doublon": "def ajouter(invites, nom): return invites.copy() if nom in invites else invites + [nom]",
    },
    "itineraire": {
        "borne": "def etapes(arrets, n): return arrets[:n+1]",
        "alias": "def etapes(arrets, n): return arrets if n >= len(arrets) else arrets[:n]",
    },
}


def failures(code, tests):
    failed = []
    for t in tests:
        namespace = {}
        exec(compile(code, "<trusted fixture>", "exec"), namespace)
        try:
            exec(compile(t["assertion_python"], "<trusted assertion>", "exec"), namespace)
        except AssertionError:
            failed.append(t["id"])
    return failed


def examples(root=ROOT):
    def load(kind):
        return json.loads((root / "assets" / "templates" / f"{kind}.exemple.json").read_text(encoding="utf-8"))
    catalogue, private = load("catalogue"), load("prive")
    items = {x["id"]: x for x in catalogue["exercices"]}
    return catalogue, private, items


class Exercices(unittest.TestCase):
    def test_solutions_et_alternatives(self):
        _, private, ex = examples()
        for x in private["exercices"]:
            tests = ex[x["exercice_id"]].get("tests_publics", []) + x["tests_prives"]
            for source in [x["correction"]["solution_reference"], *x["correction"]["alternatives_valides"]]:
                with self.subTest(exercice=x["exercice_id"], source=source):
                    self.assertEqual(failures(source, tests), [])

    def test_chaque_mutant_echoue_sur_un_cas(self):
        _, private, _ = examples()
        tests = {x["exercice_id"]: x["tests_prives"] for x in private["exercices"]}
        for key, variants in MUTANTS.items():
            for name, source in variants.items():
                with self.subTest(exercice=key, mutant=name):
                    self.assertTrue(failures(source, tests[key]))

    def test_bogue_de_depart_et_reparation(self):
        _, private, ex = examples()
        x = ex["borne-mesures"]
        self.assertIn("borne", failures(x["code_initial"], x["tests_publics"]))
        correct = next(i for i in private["exercices"] if i["exercice_id"] == x["id"])
        self.assertEqual(failures(correct["correction"]["solution_reference"], x["tests_publics"]), [])

    def test_projets_publics(self):
        catalogue, _, _ = examples()
        references = {
            "bilan-mesures": "def bilan(mesures, bas, haut): return (sum(x >= bas for x in mesures), sum(x >= haut for x in mesures))",
            "file-attente": "def repartir(file, places): return (file[:places], file[places:])",
        }
        mutants = {
            "bilan-mesures": "def bilan(mesures, bas, haut): return (0, 0)",
            "file-attente": "def repartir(file, places): return (file, [])",
        }
        for project in catalogue["projets"]:
            ident = project["id"]
            with self.subTest(projet=ident):
                self.assertEqual(failures(references[ident], project["tests_publics"]), [])
                self.assertTrue(failures(mutants[ident], project["tests_publics"]))

    def test_parcours_realisable(self):
        catalogue, private, ex = examples()
        self.assertEqual({p["mode"] for p in catalogue["projets"]}, {"guide", "autonome"})
        self.assertEqual({c["id"] for c in catalogue["competences"]}, {"valeurs", "conditions", "collections"})
        for skill in catalogue["competences"]:
            own = [x for x in ex.values() if skill["id"] in x["competences"]]
            activities = [x for x in own if x["usage"] != "entrainement"]
            self.assertGreaterEqual(len({x["contexte_id"] for x in activities}), 2)
            self.assertTrue(any(x["usage"] == "entrainement" for x in own))
            self.assertTrue(any(skill["id"] in c["competences"] and c["cours_markdown"] for c in catalogue["cours"]))
            self.assertTrue(any(set(e["exercices"]) >= {x["id"] for x in activities} for e in catalogue["evaluations"]))
