"""Reproductibilité du banc, temps conjoints et portée des observations."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path[:0] = [str(f.ROOT / "scripts"), str(f.ROOT / "evals")]
try:
    from contrats import contenu_pedagogique, empreinte
    from durees import conjointes, duree, reserver
    from measure_context import usage
    from run_benchmark import load_arm
    from summarize_benchmark import summarize
finally:
    del sys.path[:2]


class Durees(unittest.TestCase):
    def test_planchers_possibles_separement_mais_incompatibles(self):
        actif = [(4, 0, 2), (6, 2, 2)]
        ecoule = actif + [(2, 0, 2), (6, 4, 2)]
        self.assertEqual((duree(reserver(actif)), duree(reserver(ecoule))), (2, 4))
        for plafond in (4, 5):
            self.assertFalse(conjointes(actif, ecoule, 2, plafond))
        self.assertTrue(conjointes(actif, ecoule, 2, 6))

    def test_autre_placement_realisable(self):
        actif = [(4, 2, 1)]
        ecoule = actif + [(3, 2, 1), (5, 4, 1)]
        self.assertEqual(duree(reserver(ecoule, reserver(actif))), 3)
        self.assertTrue(conjointes(actif, ecoule, 1, 2))

    def test_fraction_de_seconde_non_arrondie(self):
        q = Fraction(1, 10**6)
        actif = [(4*q, 0, 2*q), (6*q, 2*q, 2*q)]
        ecoule = actif + [(2*q, 0, 2*q), (6*q, 4*q, 2*q)]
        self.assertFalse(conjointes(actif, ecoule, 2*q, 6*q - q/10))
        self.assertTrue(conjointes(actif, ecoule, 2*q, 6*q))

    def test_limite_ne_tranche_pas(self):
        actif = [(4, 0, 2), (6, 2, 2)]
        ecoule = actif + [(2, 0, 2), (6, 4, 2)] * 256
        self.assertIsNone(conjointes(actif, ecoule, 2, 4))


class Contenus(unittest.TestCase):
    def setUp(self):
        self.ex = dict(consigne="Trouver le total.", code_initial="n = 2 + 5", contraintes=["Sans import"])

    def test_mise_en_forme_et_commentaire(self):
        b = dict(self.ex, code_initial="n=(2+5)  # autre nom d’exercice")
        self.assertNotEqual(empreinte(b), empreinte(self.ex))
        self.assertEqual(contenu_pedagogique(b), contenu_pedagogique(self.ex))

    def test_marque_invisible_hors_empreinte_publique(self):
        for champs in (dict(code_initial="\ufeffn = 2 + 5"), dict(consigne="\ufeffTrouver le total."),
                       dict(contraintes=["Sans \u200bimport"])):
            b = dict(self.ex, **champs)
            self.assertNotEqual(empreinte(b), empreinte(self.ex))
            self.assertEqual(contenu_pedagogique(b), contenu_pedagogique(self.ex))

    def test_commentaire_seul_et_absence_de_code(self):
        self.assertEqual(contenu_pedagogique(dict(self.ex, code_initial="")),
                         contenu_pedagogique(dict(self.ex, code_initial="#")))

    def test_contrainte_repetee_ou_vide(self):
        b = dict(self.ex, contraintes=[" ", "Sans import", "Sans   import"])
        self.assertEqual(contenu_pedagogique(self.ex), contenu_pedagogique(b))

    def test_valeur_distincte_a_controle_pedagogique_separe(self):
        b = dict(self.ex, code_initial="n = 7 + 5")
        self.assertNotEqual(contenu_pedagogique(self.ex), contenu_pedagogique(b))

    def test_source_incomplete_sans_effet_du_commentaire(self):
        a = dict(self.ex, code_initial="if n ==")
        b = dict(self.ex, code_initial="if n ==  # autre nom")
        self.assertEqual(contenu_pedagogique(a), contenu_pedagogique(b))

    def test_source_incomplete_pas_de_fausse_identite_ast(self):
        a = dict(self.ex, code_initial="if n ==")
        b = dict(self.ex, code_initial="if seuil ==")
        self.assertNotEqual(contenu_pedagogique(a), contenu_pedagogique(b))


class Attribution(f.Cas):
    def setUp(self):
        super().setUp()
        self.t = self.essai(1, revision="autonome")
        self.cat["exercices"][-1].update(type="synthese", competences=["lire", "predire"])
        c = self.cat["competences"][1]
        c["exercices"].append(self.t["exercice_id"])
        self.s["revisions"][0]["competence_id"] = "predire"
        self.point = dict(competence_id="predire", critere=c["criteres_pratiques"][0], constat="reussi")

    def test_une_reussite_en_lecture_ne_prouve_pas_la_prediction(self):
        with self.assertRaises(ValueError):
            self.dossier()

    def test_constat_distinct_retenu(self):
        self.t["points_observes"].append(self.point)
        self.assertFalse(self.dossier().journal.errors)

    def test_critere_atteste_distinct_retenu(self):
        self.t["attestation"]["criteres_observes"].append(self.point["critere"])
        self.assertFalse(self.dossier().journal.errors)

    def test_ecart_contradictoire(self):
        self.t["points_observes"].append(dict(self.point, constat="ecart"))
        self.t["attestation"]["criteres_observes"].append(self.point["critere"])
        with self.assertRaises(ValueError):
            self.dossier()


class Comparaison(unittest.TestCase):
    def setUp(self):
        self.jobs = [[arm, "01", 1] for arm in ("nu", "1.2", "1.3")]
        self.obs = [dict(arm=a, case=c, repeat=r, answers=["ok"], status="ok", reads=[],
                         usage=dict(inputTokens=i+10, cachedInputTokens=2, outputTokens=3))
                    for i, (a, c, r) in enumerate(self.jobs)]
        self.scores = [dict(x, scores=[0, 1] if i == 0 else [1, 1]) for i, x in enumerate(self.obs)]

    def test_trois_groupes_trois_paires(self):
        p = summarize(self.obs, self.scores, self.jobs)["paired_full_pass"]
        self.assertEqual(len(p), 3)
        self.assertEqual(p["1.3-vs-1.2"]["historical_34"]["both_pass"], 1)
        self.assertEqual(p["nu-vs-1.3"]["historical_34"]["1.3_only"], 1)

    def test_cellule_entierement_perdue(self):
        with self.assertRaises(ValueError):
            summarize(self.obs[:-1], self.scores[:-1], self.jobs)

    def test_vote_manquant(self):
        partiel = summarize(self.obs, self.scores[:-1], self.jobs)
        self.assertEqual(partiel["arms"]["1.3"]["historical_34"]["incomplete"], [["01", 1]])
        self.assertFalse(partiel["paired_full_pass"]["1.3-vs-1.2"])

    def test_double_vote_ou_note_hors_bareme(self):
        for scores in [self.scores*2, [dict(self.scores[0], scores=[True, 1])],
                       [dict(self.scores[1], scores=[2, 0])]]:
            with self.assertRaises(ValueError):
                summarize(self.obs, scores, self.jobs)

    def test_contexte_par_paire_effective(self):
        r = usage(self.obs + [dict(self.obs[1], case="02")])
        self.assertEqual(r["1.2"]["n"], 2)
        self.assertEqual(r["1.3-minus-1.2-paired"]["n"], 1)
        self.assertEqual(r["1.3-minus-1.2-paired"]["median"]["uncached"], 1)

    def test_ressources_lues_sans_execution(self):
        _, (guide, fichiers) = load_arm("guide=" + str(Path(f.ROOT)/"SKILL.md"))
        self.assertEqual(guide, fichiers["SKILL.md"])
        self.assertIn("scripts/profil.py", fichiers)
        self.assertTrue(any(f.endswith(".html") for f in fichiers))
        self.assertFalse(any(f.startswith("evals/") for f in fichiers))
        self.assertEqual(load_arm("nu=none"), ("nu", ("", {})))


if __name__ == "__main__":
    unittest.main()
