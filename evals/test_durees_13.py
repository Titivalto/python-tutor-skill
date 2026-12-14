"""T07. Les mesures d'une séance doivent rester compatibles avec ses tentatives."""
from copy import deepcopy
from decimal import Decimal
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/templates"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from suivi import temps_minimal
finally:
    sys.path.pop(0)


def essai(debut, fin, **mesures):
    def date(s):
        return "2026-01-01T10:00:%02dZ" % s
    return {"debut": {"date": date(debut)}, "date": date(fin), **mesures}


class Durees(unittest.TestCase):
    def setUp(self):
        self.journal = json.loads((ASSETS / "suivi.exemple.json").read_text(encoding="utf-8"))
        self.essais = self.journal["tentatives"][:2]
        self.seance = dict(id="deux-activites", mode="cible", objectif="Relecture",
                           statut="terminee", debut=self.essais[0]["debut"]["date"],
                           fin=self.essais[1]["date"], tentatives=[t["id"] for t in self.essais],
                           prochaine_action="Relire le bilan.")
        self.journal["seances"].append(self.seance)

    def cli(self, attendu, nombre="240"):
        with TemporaryDirectory() as tmp:
            fichier = Path(tmp) / "journal.json"
            texte = json.dumps(self.journal).replace('"temps_actif_s": 240', '"temps_actif_s": '+nombre, 1)
            fichier.write_text(texte, encoding="utf-8")
            p = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/verifier_liens.py"),
                                str(ASSETS / "catalogue.exemple.json"),
                                "--ouvertures", str(ASSETS / "ouvertures.exemple.json"),
                                "--suivi", str(fichier)], capture_output=True, timeout=30)
        self.assertEqual(p.returncode, attendu, p.stderr)
        return p.stderr

    def test_d1_entiers_equivalents_et_fraction_reelle(self):
        self.seance["temps_actif_s"] = 480
        for nombre in ("240", "240.0", "24e1", "240.00e0"):
            with self.subTest(nombre=nombre):
                self.cli(0, nombre)
        self.assertIn(b"forme", self.cli(1, "240.5"))
        self.seance["temps_actif_s"] = 479
        self.assertIn(b"insuffisant", self.cli(1, "240.0"))

    def test_d2_borne_ecoulee_meme_si_actif_de_seance_inconnu(self):
        for t in self.essais:
            t.pop("temps_ecoule_s")
        for ecoule, actif, code in ((60, None, 1), (480, None, 0), (60, 60, 1), (480, 480, 0)):
            self.seance["temps_ecoule_s"] = ecoule
            if actif is not None:
                self.seance["temps_actif_s"] = actif
            with self.subTest(ecoule=ecoule, actif=actif):
                self.cli(code)

    def test_d2_intervalles_mixtes_sans_double_compte_ni_imputation(self):
        ts = [essai(0, 5, temps_actif_s=Decimal('5.0')), essai(2, 8, temps_ecoule_s=5),
              essai(9, 15, temps_actif_s=2), essai(16, 20)]
        avant = deepcopy(ts)
        self.assertEqual(temps_minimal(ts, "temps_ecoule_s"), 9)
        self.assertEqual(temps_minimal(ts, "temps_actif_s"), 7)
        self.assertEqual(temps_minimal(reversed(ts), "temps_ecoule_s"), 9)
        self.assertEqual(avant, ts)

    def test_minimum_compare_a_une_enumeration_independante(self):
        # Vérifier toutes les paires de fenêtres avec leurs durées sur quatre secondes.
        choix = [(a, b, d) for a, b in combinations(range(5), 2) for d in range(b-a+1)]
        masques = list(product((0, 1), repeat=4))
        for paire in product(choix, repeat=2):
            borne = min(sum(m) for m in masques if all(sum(m[a:b]) >= d for a, b, d in paire))
            ts = [essai(a, b, **{champ: d}) for (a, b, d), champ in
                  zip(paire, ("temps_ecoule_s", "temps_actif_s"))]
            self.assertEqual(temps_minimal(ts, "temps_ecoule_s"), borne, paire)
