"""Teste les contrats et les données fictives livrés. Python 3.11+ et requirements-dev.txt."""

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
VALIDATOR = ROOT / "scripts" / "verifier_liens.py"
KINDS = ("catalogue", "prive", "examen", "suivi", "ouvertures")


def schema_ok(kind, data):
    name = "catalogue" if kind == "examen" else kind
    schema = json.loads((ASSETS / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(data)


class Exports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.examples = {
            kind: json.loads((ASSETS / "templates" / f"{kind}.exemple.json").read_text(encoding="utf-8"))
            for kind in KINDS
        }

    def setUp(self):
        self.data = copy.deepcopy(self.examples)

    def semantic(self):
        with TemporaryDirectory(prefix="python-tutor-eval-") as directory:
            paths = {kind: Path(directory) / f"{kind}.json" for kind in KINDS}
            for kind, path in paths.items():
                path.write_text(json.dumps(self.data[kind]), encoding="utf-8")
            args = [sys.executable, "-B", str(VALIDATOR), str(paths["catalogue"])]
            for kind in KINDS[1:]:
                args.extend([f"--{kind}", str(paths[kind])])
            return subprocess.run(args, encoding="utf-8", capture_output=True,
                                  env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=15)

    def expect_failure(self, message):
        result = self.semantic()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)

    def test_four_documents_valides(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.assertTrue(schema_ok(kind, self.data[kind]))
        result = self.semantic()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_correction_dans_examen(self):
        self.data["examen"]["exercices"][0]["correction"] = "champ réservé"
        self.assertFalse(schema_ok("examen", self.data["examen"]))

    def test_indice_dans_examen(self):
        self.data["examen"]["exercices"][0]["indices"] = ["piste"]
        self.assertFalse(schema_ok("examen", self.data["examen"]))

    def test_test_prive_dans_examen(self):
        self.data["examen"]["exercices"][0]["tests_prives"] = []
        self.assertFalse(schema_ok("examen", self.data["examen"]))

    def test_exercice_entrainement_dans_examen(self):
        self.data["examen"]["exercices"][0] = self.data["catalogue"]["exercices"][0]
        self.assertFalse(schema_ok("examen", self.data["examen"]))

    def test_mode_suspendu_sans_date(self):
        self.data["suivi"]["rappels"][0].pop("suspendu_jusqu_au")
        self.assertFalse(schema_ok("suivi", self.data["suivi"]))

    def test_projection_modifiee(self):
        self.data["examen"]["exercices"][0]["consigne"] = "Autre consigne."
        self.expect_failure("exercice public différent du catalogue")

    def test_cycle(self):
        valeurs, conditions, _ = self.data["catalogue"]["competences"]
        valeurs["prerequis"].append(conditions["id"])
        self.expect_failure("Cycle de prérequis")

    def test_lien_rompu(self):
        self.data["catalogue"]["competences"][1]["prerequis"].append("inconnu")
        self.expect_failure("lien inconnu inconnu")

    def test_id_duplique(self):
        exercices = self.data["catalogue"]["exercices"]
        exercices.append(exercices[0])
        self.expect_failure("identifiant répété")

    def test_incompatibilite_version(self):
        self.data["prive"]["catalogue_version"] = "2.0.0"
        self.expect_failure("catalogue_version incompatible")

    def test_prerequis_non_valide(self):
        del self.data["suivi"]["competences"][0]
        self.expect_failure("prérequis valeurs non validé")

    def test_une_seule_preuve(self):
        self.data["suivi"]["competences"][1]["preuves"].pop()
        self.expect_failure("preuves distinctes autonomes insuffisantes")

    def test_preuve_avec_indice(self):
        self.data["suivi"]["tentatives"][-1]["indices_vus"] = [1]
        self.expect_failure("tentative autonome avec une aide révélée")

    def test_acquise_alors_que_fragile(self):
        self.data["suivi"]["competences"][1]["statut"] = "acquise"
        self.expect_failure("score ou statut incompatible avec les preuves")

    def test_seuils_historiques(self):
        suivi = self.data["suivi"]
        for competence in suivi["competences"]:
            competence["seuils_appliques"] = suivi["seuils"].copy()
        suivi["seuils"] = {"fragile": 92, "acquise": 95, "preuves_min": 3}
        self.assertTrue(schema_ok("suivi", suivi))
        result = self.semantic()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_conservation_non_autorisee(self):
        self.data["suivi"]["tentatives"][-1]["code"] = "pass"
        self.expect_failure("code ou modifications sans autorisation")


if __name__ == "__main__":
    unittest.main(verbosity=2)
