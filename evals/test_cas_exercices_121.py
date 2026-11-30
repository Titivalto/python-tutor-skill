"""Mutations et solutions de transfert pour les neuf exercices de démonstration de confiance."""

import argparse
from pathlib import Path
import sys
import unittest

from test_exercices import ROOT, examples, failures

TARGET = ROOT

# Each variant is a trusted program created for this evaluation. Never load a learner file here.
CASES = {
    "borne-mesures": (
        "def compter(mesures, minimum): return sum(x >= minimum for x in set(mesures))",
        "def compter(mesures, minimum): return len([x for x in mesures if x >= minimum])",
    ),
    "acces-atelier": (
        "def admissible(age, badge): return age == 0 or age >= 16 or badge",
        "def admissible(age, badge): return any((badge, age >= 16))",
    ),
    "livraison": (
        "def frais(montant, express): return (4 if montant < 30 else 0) + (6 if express and montant <= 30 else 0)",
        "def frais(montant, express): return 4 * (montant < 30) + 6 * express",
    ),
    "total-a": (
        "def total(prix, quantite): return prix * max(quantite, 0)",
        "def total(prix, quantite): return int.__mul__(prix, quantite)",
    ),
    "total-b": (
        "def secondes(heures): return min(heures, 24) * 3600",
        "def secondes(heures): return 60 * (60 * heures)",
    ),
    "valeur-panier": ("def panier(a, b): return a + b if b else 0", "def panier(a, b): return sum([b, a])"),
    "liste-lecture": (
        "def depart(gares): return next(iter(gares), None) if gares else None",
        "def depart(gares): return gares[:1].pop() if isinstance(gares, list) and gares else None",
    ),
    "invites": (
        "def ajouter(invites, nom): return invites[:32] + [nom]",
        "def ajouter(invites, nom): return [*invites, nom]",
    ),
    "itineraire": (
        "def etapes(arrets, n): return arrets if n == len(arrets) else arrets[:n]",
        "def etapes(arrets, n): return list(arrets[:n])",
    ),
}


class Exercices121(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, private, cls.ex = examples(TARGET)
        cls.tests = {x["exercice_id"]: x["tests_prives"] for x in private["exercices"]}

    def test_tous_les_exercices_du_catalogue_sont_couverts(self):
        self.assertEqual(set(CASES), set(self.ex))
        self.assertEqual(set(CASES), set(self.tests))

    def test_neuf_solutions_alternatives_independantes(self):
        for key, (_, source) in CASES.items():
            with self.subTest(exercice=key):
                self.assertEqual(
                    failures(source, self.ex[key].get("tests_publics", []) + self.tests[key]), []
                )


def mutation(key):
    def test(self):
        self.assertTrue(failures(CASES[key][0], self.tests[key]), key)

    return test


for key in CASES:
    setattr(Exercices121, "test_mutation_" + key.replace("-", "_"), mutation(key))


if __name__ == "__main__":
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument("--skill", type=Path, default=ROOT)
    args, rest = options.parse_known_args()
    TARGET = args.skill.resolve(strict=True)
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
