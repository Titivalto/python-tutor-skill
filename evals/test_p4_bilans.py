"""Reprise, versions d'objectifs et absence de fuite avant remise."""
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from bilans import bilan, evolution, reprise
    from conseil import conseiller
    from moteur import Budget
finally:
    sys.path.pop(0)


class Suivre(f.Cas):
    def test_deux_vues_meme_dossier(self):
        d = self.dossier()
        court = bilan(d)
        detail = bilan(d, dict(bilan="detaille"))
        self.assertEqual(court["reprise"], detail["reprise"])
        self.assertEqual(court["maitrise"], detail["indicateurs"]["maitrise"])
        self.assertEqual(detail["indicateurs"]["validation"]["numerateur"], 2)
        self.assertEqual(court["maitrise"]["numerateur"], 1)
        self.assertEqual(detail["etudiees"], {"lire": "maitrise", "predire": "fragile", "expliquer": "decouvert"})
        self.assertEqual(court["a_revoir"], detail["revisions"]["dues"][:1])
        self.assertNotIn("observations", court)
        self.assertEqual(detail["progression"], {"motif": "historique_insuffisant"})

    def test_refus_statistiques(self):
        self.assertEqual(set(bilan(self.dossier(), dict(bilan="aucun"))), {"mode", "reprise"})

    def test_pas_de_journal_pas_de_zero_invente(self):
        self.assertEqual(bilan(f.Pieces(self.plan, self.cat))["reprise"]["action"], "historique_indisponible")

    def test_point_de_reprise_apres_remise(self):
        t = self.essai(1)
        self.s["seances"][-1].update(statut="interrompue", prochaine_action="Ouvrir des données privées")
        d = self.dossier()
        point = reprise(d)
        self.assertEqual(point["action"], "verifier_retour_sur_remise")
        self.assertEqual((point["tentative"], point["version"]), (t["id"], "1.0.0"))
        self.assertNotIn("prochaine_action", point)
        self.assertEqual(conseiller(d, {}, budget=Budget(400)), point)

    def test_interruption_pratique_avec_correction(self):
        self.essai(1, aide=True)
        self.s["seances"][-1].update(statut="interrompue", etape="prédiction")
        point = reprise(self.dossier())
        self.assertEqual((point["action"], point["etape"], point["correction_vue"]),
                         ("reprendre_etape", "prédiction", True))

    def test_reprise_hors_objectif(self):
        self.essai(1)
        self.s["seances"][-1].update(statut="interrompue")
        self.plan["unites"].pop("lire")
        self.assertEqual(reprise(self.dossier())["action"], "objectif_modifie")

    def test_ambiguite_debut_de_seance(self):
        self.s["seances"].append(dict(self.s["seances"][0], id="double"))
        self.assertEqual(reprise(self.dossier())["action"], "point_ambigu")

    def test_ajout_reel_sur_perimetre_repondere(self):
        self.essai(1)
        avant = self.instantane()
        self.plan.update(revision=2, unites={"predire": 2, "lire": 1})
        e = evolution(avant, self.dossier())
        self.assertEqual(e["motif"], "comparable")
        self.assertEqual(e["perimetre"]["stables"], ["lire"])
        self.assertEqual(e["perimetre"]["reponderees"], ["predire"])
        self.assertEqual(e["perimetre"]["retirees"], ["expliquer"])
        self.assertEqual(e["nouvelles_tentatives"], ["trace-1"])
        self.assertEqual(e["avant"], e["apres"])

    def test_ajout_objectif_avec_preuves_anterieures(self):
        self.plan["unites"].pop("lire")
        avant = self.instantane()
        self.plan.update(revision=2)
        self.plan["unites"]["lire"] = 1
        e = evolution(avant, self.dossier())
        self.assertEqual(e["perimetre"]["ajoutees"], ["lire"])
        self.assertFalse(e["nouvelles_preuves"])

    def test_chronologie_inversee(self):
        a = self.dossier()
        self.assertEqual(evolution(a, self.instantane())["motif"], "chronologie_insuffisante")

    def test_historique_recompose_est_non_comparable(self):
        self.essai(1)
        avant = self.instantane("2026-03-04", 5)
        self.s["tentatives"][-1]["score"] = 95
        self.assertEqual(evolution(avant, self.dossier())["motif"], "historique_non_comparable")

    def test_rectification_pas_une_regression(self):
        avant = self.instantane()
        self.retrait()
        avec = bilan(self.dossier(), dict(bilan="detaille"), avant=avant)
        self.assertEqual(avec["progression"]["motif"], "rectification")
        self.assertTrue(avec["rectification"]["tentatives_ecartees"])

    def test_progres_mesure_seulement_apres_nouvelles_preuves(self):
        apres = self.dossier()
        self.pause_epreuve()
        self.s["seances"].clear()
        self.s["arrete_le"] = "2026-03-01T10:10:00Z"
        avant = self.dossier()
        e = evolution(avant, apres)
        self.assertEqual(e["motif"], "comparable")
        self.assertEqual(e["nouvelles_preuves"], ["essai-colis", "essai-reservation"])
        self.assertEqual([e[u]["validation"]["numerateur"] for u in ("avant", "apres")], [1, 2])

    def test_reprise_epreuve_apres_autre_seance(self):
        self.pause_epreuve()
        point = reprise(self.dossier())
        self.assertEqual((point["action"], point["passage"]), ("reprendre_sans_retour", "passage-predire"))
        self.assertEqual(point["version"], "1.0.0")
        self.assertNotIn("maitrise", bilan(self.dossier(), dict(bilan="detaille")))

    def test_sans_ouverture_seule_verification_possible(self):
        self.pause_epreuve()
        self.reg["passages"].pop()
        self.assertEqual(reprise(self.dossier())["action"], "verifier_passage_sans_retour")

    def test_changement_de_regle_avant_reprise(self):
        self.pause_epreuve()
        self.reg["passages"][1]["regle_version"] = "1.1.0"
        self.assertEqual(reprise(self.dossier())["action"], "verifier_passage_sans_retour")

    def test_apres_soumission_explicite_avant_restitution(self):
        self.s["seances"] = [dict(self.s["seances"][0], debut="2026-03-01T10:11:00Z", fin="2026-03-01T10:18:00Z",
                                  evaluation_id="validation-predire", statut="interrompue", statut_evaluation="soumise",
                                  passage_id="passage-predire", tentatives=["essai-colis", "essai-reservation"])]
        point = reprise(self.dossier())
        self.assertEqual((point["action"], point["passage"]), ("restituer_apres_remise", "passage-predire"))
        self.assertEqual(self.s["evaluations"][1]["score"], 85)

    def test_oublier_une_tentative_precedente_ne_cree_pas_un_gain(self):
        self.essai(1)
        avant = self.instantane("2026-03-04", 5)
        self.s["tentatives"].pop()
        self.s["seances"].pop()
        self.assertEqual(evolution(avant, self.dossier())["motif"], "historique_non_comparable")

    def test_decouverte_antedatee_ne_devient_pas_un_progres(self):
        avant = self.instantane()
        self.s["seances"].append(dict(self.s["seances"][0], id="anticipee", abordees=["lire"]))
        self.assertEqual(evolution(avant, self.dossier())["motif"], "historique_non_comparable")
