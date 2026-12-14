"""Rappels, aides et réactivations en dates locales."""
from copy import deepcopy
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from revisions import avancer, calendrier
finally:
    sys.path.pop(0)


class Rappels(f.Cas):
    def rappel(self, unite="lire"):
        return next(r for r in calendrier(self.dossier())["rappels"] if r["unite"] == unite)

    def mode(self, mode, **kwargs):
        self.s["rappels"] = [dict(competence_id="lire", mode=mode, palier=0, date_base="2026-03-01", **kwargs)]

    def test_initial_fragile_et_acquis(self):
        a = calendrier(self.dossier())
        self.assertEqual(a["dues"], ["predire", "lire"])
        self.assertEqual(self.rappel()["retard_jours"], 11)
        self.assertEqual(self.rappel()["echeance"], "2026-03-04")

    def test_sans_journal_aucune_invention(self):
        a = calendrier(f.Pieces(self.plan, self.cat))
        self.assertIsNone(a["date_locale"])
        self.assertFalse(a["dues"])

    def test_mobilisation_indirecte_et_ciblee(self):
        self.essai(1, revision="autonome")
        self.essai(2, revision="autonome", origine="ciblee")
        r = self.rappel()
        self.assertEqual((r["palier"], r["echeance"]), (2, "2026-03-19"))
        self.assertEqual([h["origine"] for h in r["historique"]], ["indirecte", "ciblee"])
        self.assertEqual(self.dossier().vue["unites"]["lire"]["preuves"], ["essai-reliure", "essai-tarif"])

    def test_syntaxe_ne_monte_pas(self):
        self.essai(1, revision="autonome")
        self.essai(2, aide=True, revision="aidee", soutien="syntaxe")
        r = self.rappel()
        self.assertEqual((r["palier"], r["echeance"]), (1, "2026-03-11"))
        self.assertEqual(r["historique"][-1]["aide"], "syntaxe")

    def test_strategie_redonnee_fait_reculer(self):
        self.essai(1, revision="autonome")
        self.essai(2, aide=True, revision="partielle", soutien="methode")
        self.assertEqual(self.rappel()["palier"], 0)

    def test_echec_travail_immediat_sans_destitution(self):
        self.essai(1, revision="autonome")
        self.essai(2, revision="echec", reussi=False)
        self.s["arrete_le"] = "2026-03-04T11:00:00Z"
        d = self.dossier()
        a = calendrier(d)
        r = self.rappel()
        self.assertEqual((a["dues"][0], r["reprise_ciblee"], r["due"], r["palier"]), ("lire", True, False, 0))
        self.assertEqual(d.vue["unites"]["lire"]["etat"], "maitrise")

    def test_reussite_immediate_ne_fait_pas_monter(self):
        t = self.essai(1, revision="autonome")
        t["rappel_immediat"] = True
        self.mode("automatique")
        r = self.rappel()
        self.assertEqual((r["base"], r["palier"]), ("2026-03-01", 0))
        self.assertEqual(self.dossier().vue["global_parcours"]["retention"]["denominateur"], 0)

    def test_donnee_de_recul_absente(self):
        t = self.essai(1, revision="autonome")
        del t["rappel_immediat"]
        self.assertEqual(self.rappel()["palier"], 0)

    def test_meme_jour_local_ne_fait_pas_deux_paliers(self):
        self.essai(1, revision="autonome")
        t = self.essai(2, revision="autonome", jour="2026-03-03")
        t["debut"]["date"] = "2026-03-03T10:03:00Z"
        t["date"] = "2026-03-03T10:04:00Z"
        self.assertEqual(self.rappel()["palier"], 1)

    def test_date_seule_reste_incertitude(self):
        self.s["revisions"].append(dict(competence_id="lire", resultat="echec", origine="ciblee",
                                        date="2026-03-14"))
        self.assertEqual(calendrier(self.dossier())["sans_trace"], ["lire"])
        self.assertEqual(self.rappel()["base"], "2026-03-01")

    def test_aide_deguisee_en_reussite(self):
        self.essai(1, revision="autonome", aide=True)
        with self.assertRaises(ValueError):
            self.dossier()

    def test_double_compte_integre_et_cible(self):
        self.essai(1, revision="autonome")
        self.s["revisions"].append(dict(self.s["revisions"][0], origine="ciblee"))
        with self.assertRaises(ValueError):
            self.dossier()

    def test_doublon_aide(self):
        self.essai(1, revision="aidee", aide=True)
        self.s["revisions"] *= 2
        with self.assertRaises(ValueError):
            self.dossier()

    def test_aide_omettre_depuis_evaluation_ne_suffit_pas(self):
        self.essai(1, revision="aidee", soutien="methode")
        with self.assertRaises(ValueError):
            self.dossier()

    def test_critere_inconnu_sans_palier(self):
        t = self.essai(1, revision="autonome", origine="ciblee")
        del t["criteres_pratiques_respectes"]
        with self.assertRaises(ValueError):
            self.dossier()

    def test_suspension_inclusive_sur_date_locale(self):
        self.mode("suspendu", suspendu_jusqu_au="2026-03-15")
        self.s["arrete_le"] = "2026-03-15T22:59:59Z"
        self.assertTrue(self.rappel()["masquee"])
        self.s["arrete_le"] = "2026-03-15T23:00:00Z"
        self.assertTrue(self.rappel()["due"])
        self.assertEqual(self.rappel()["echeance"], "2026-03-04")

    def test_heure_ete_en_date_locale(self):
        self.s["arrete_le"] = "2026-04-04T22:00:00Z"
        self.essai(1, revision="autonome", jour="2026-03-29")
        self.assertTrue(self.rappel()["due"])
        self.assertEqual(self.rappel()["echeance"], "2026-04-05")
        self.s["arrete_le"] = "2026-04-04T21:59:59Z"
        self.assertFalse(self.rappel()["due"])

    def test_desactive_cache_meme_apres_echec(self):
        self.mode("desactive")
        self.essai(1, revision="echec", reussi=False)
        r = self.rappel()
        self.assertFalse(r["due"] or r["reprise_ciblee"])
        self.assertEqual(len(r["historique"]), 1)

    def test_renforce_conserve_date_normale(self):
        self.mode("renforce")
        r = self.rappel()
        self.assertEqual((r["echeance_normale"], r["echeance"]), ("2026-03-04", "2026-03-02"))

    def test_rejeu_apres_rectification_sans_effacer_les_sources(self):
        self.essai(1, revision="autonome")
        self.retrait(1)
        copie = deepcopy(self.s)
        a = calendrier(self.dossier())
        self.assertEqual(a["rappels"], [])
        self.assertEqual(self.s, copie)

    def test_intervalles_configurables_et_plafonnes(self):
        self.s["intervalles_jours"] = [2, 9]
        self.serie(1, 1, 1, revision="autonome")
        r = self.rappel()
        self.assertEqual((r["palier"], r["echeance"]), (1, "2026-03-14"))
        self.s["revisions"].reverse()
        self.assertEqual(self.rappel(), r)

    def test_transition_invalide(self):
        for args in [(0, "autonome", 2, "syntaxe"), (2, "autonome", 2), (0, "flou", 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                avancer(*args)

    def test_palier_historique_apres_echec_recalcule(self):
        self.serie(1, 1, 1, revision="autonome")
        self.essai(4, reussi=False, revision="echec")
        self.s["rappels"] = [dict(competence_id="lire", mode="automatique", palier=3, date_base="2026-03-06")]
        r = self.rappel()
        self.assertEqual(r["palier"], 0)
        self.assertTrue(r["rappel_a_actualiser"])
        self.assertTrue(r["reprise_ciblee"])
