"""Projection publique, avec et sans recopie d'une instruction privée."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from contrats import forme, fuites_examen
    from verifier_liens import Verification
finally:
    sys.path.pop(0)


def exemple(type_):
    return json.loads((ROOT / "assets/templates" / (type_ + ".exemple.json")).read_text("utf8"))


class Projection(unittest.TestCase):
    def setUp(self):
        self.prive = exemple("prive")
        self.cas = self.prive["exercices"][1]
        self.cas["tests_prives"][0]["assertion_python"] = "assert admissible(15, False) is False"

    def verifier(self, texte):
        return fuites_examen({"consigne": texte}, self.prive)

    def diffusion(self, exemple_public):
        c, e = exemple("catalogue"), exemple("examen")
        for doc in (c, e):
            x = next(s for s in doc["exercices"] if s["id"] == "acces-atelier")
            x["code_initial"] += "\n" + exemple_public
        for type_, doc in (("catalogue", c), ("examen", e), ("prive", self.prive)):
            self.assertFalse(forme(type_, doc))
        v = Verification(c)
        v.catalogue_public()
        self.assertEqual(v.erreurs, [])
        v.reserve(self.prive)
        sep = len(v.erreurs)
        v.examen(e)
        return v.erreurs[:sep], v.erreurs[sep:]

    def test_instruction_apres_une_autre_dans_catalogue_et_projection(self):
        for erreurs in self.diffusion("assert admissible(15,False) is False"):
            self.assertTrue(erreurs)
            self.assertTrue(all("réservé" in e and "admissible" not in e for e in erreurs))

    def test_autre_cas_public_autorise(self):
        self.assertEqual(self.diffusion("assert admissible(18, False) is True"), ([], []))

    def test_instruction_entouree_de_code_et_commentaires(self):
        t = "assert (admissible(15,False) is False)"
        for p in (t + "; suite = 1", "debut = 2\n" + t + "  # sortie\nsuite = 1",
                  "debut=3\nassert (admissible(\n  15, False\n) is False)"):
            with self.subTest(p=p):
                self.assertTrue(self.verifier(p))

    def test_instruction_dans_fonction(self):
        self.assertTrue(self.verifier("def controler():\n    assert admissible(15,False) is False"))

    def test_bloc_et_extrait_markdown(self):
        for p in ("Consigne\n```python\nassert admissible(15,False) is False\n```",
                  "Relis le test `assert admissible(15,False) is False`.",
                  "À lire.\nassert admissible(15,False) is False\nFin."):
            with self.subTest(p=p):
                self.assertTrue(self.verifier(p))

    def test_solution_entiere_dans_un_module_plus_long(self):
        self.assertTrue(self.verifier("age_min=16\ndef admissible(age,badge):\n return age>=16 or badge"))

    def test_alternative_complete_avec_changement_de_presentation(self):
        self.assertTrue(self.verifier("age_min=16\ndef admissible(age,badge):\n if badge: return True\n return age>=16"))

    def test_exemple_partiel_sans_le_reste_du_bloc(self):
        self.cas["tests_prives"][0]["assertion_python"] = "s = admissible(15, False)\nassert s is False"
        self.assertFalse(self.verifier("exemple = 1\nassert s is False"))
        self.assertTrue(fuites_examen({"a": "exemple = 1\nassert s is False", "b": "s=admissible(15,False)"}, self.prive))

    def test_prefixe_public_partage_reste_autorise(self):
        x = next(s for s in exemple("catalogue")["exercices"] if s["id"] == "liste-lecture")
        self.assertFalse(fuites_examen({"exercices": [x]}, self.prive))

    def test_code_public_jamais_execute(self):
        code = "raise RuntimeError('à ignorer')\nassert admissible(15,False) is False"
        self.assertTrue(self.verifier(code))
        self.assertFalse(self.verifier("raise RuntimeError('à ignorer')"))

    def test_message_facultatif_laisse_la_condition_visible(self):
        for erreurs in self.diffusion("assert admissible(15,False) is False, 'Vérifier cette entrée'"):
            self.assertTrue(erreurs)
        self.cas["tests_prives"][0]["assertion_python"] += ", 'Interne'"
        self.assertTrue(self.verifier("assert admissible(15,False) is False"))
        self.assertFalse(self.verifier("assert admissible(18, False) is True, 'Vérifier cette entrée'"))

    def test_assertion_dans_commentaire_du_code(self):
        for texte in ("# assert admissible(15,False) is False",
                      "# Exemple `assert admissible(15,False) is False`",
                      "a = 1  # assert admissible(15,False) is False"):
            with self.subTest(texte=texte):
                self.assertTrue(self.verifier("age = 15\\n" + texte))

    def test_contenu_python_cite(self):
        self.assertTrue(self.verifier('print("assert admissible(15,False) is False")'))
        self.assertFalse(self.verifier('print("assert admissible(18,True) is True")'))

    def test_instruction_citee_dans_une_phrase(self):
        self.assertTrue(self.verifier("Résultat attendu : assert admissible(15,False) is False."))

    def test_extrait_markdown_imbrique(self):
        code = "Exemple\n```python\ndef controle():\n    assert (\n        admissible(15,False) is False\n    )\n```"
        self.assertTrue(self.verifier(code))
