"""Conflits entre contraintes. Toujours une seule action à la fois."""
from copy import deepcopy
import json
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from bilans import bilan
    from conseil import conseiller
    from moteur import Budget, DEFAUTS, ETAPES, Epreuve, Reglages, rythme
    from parcours import proposer
finally:
    sys.path.pop(0)


class Arbitrage(f.Cas):
    def setUp(self):
        super().setUp()
        self.couts = {"expliquer": 160, "lire": 90, "predire": 100}

    def action(self, secondes=500, **kw):
        kw.setdefault("budget", Budget(secondes))
        kw.setdefault("integration_s", {"lire": 40})
        return conseiller(self.dossier(), self.couts, **kw)

    def test_integration_sous_reserve_incluse(self):
        a = self.action(260)
        self.assertEqual((a["unite"], a["revision"], a["cout_estime_s"]),
                         ("expliquer", dict(unite="lire", origine="indirecte"), 200))
        self.assertEqual(a["action"], "expliquer_depuis_probleme")
        self.assertEqual(self.s["revisions"], [])

    def test_pas_de_depassement(self):
        self.assertIsNone(self.action(259)["revision"])
        self.assertIsNotNone(self.action(259, reglages=Reglages(reserve_s=59))["revision"])
        self.assertEqual(self.action(59)["action"], "bilan_avant_prolongation")

    def test_integration_sans_lien_refusee(self):
        self.assertIsNone(self.action(integration_s={"predire": 0})["revision"])

    def test_deja_travaille_et_report_volontaire(self):
        for cle in ["deja_travaille", "reports"]:
            self.assertIsNone(self.action(**{cle: ["lire"]})["revision"])

    def test_suspension_prime_sur_revision(self):
        self.s["rappels"] = [dict(competence_id="lire", palier=0, date_base="2026-03-01", mode="desactive")]
        self.assertIsNone(self.action()["revision"])

    def test_urgence_primant_sur_approfondissement(self):
        b = Budget(500, echeance_s=3600)
        a = self.action(budget=b, approfondir=True)
        self.assertEqual((a["longueur"], a["revision"]), ("courte", None))
        autre = self.action(budget=b, approfondir=True, reglages=Reglages(urgence_s=3599))
        self.assertEqual(autre["longueur"], "detaillee")
        self.assertIsNotNone(autre["revision"])

    def test_fatigue_forte_motivation(self):
        a = self.action(energie=1, motivation=5, pause_proposee=True, approfondir=True)
        self.assertEqual(a["revision"], dict(unite="predire", origine="ciblee"))
        self.assertEqual((a["longueur"], a["relances_max"], a["pause_possible"]), ("courte", 0, False))

    def test_question_ponctuelle_sans_administration(self):
        self.assertEqual(self.action(None, ponctuel=True, energie=2, solliciter_confiance=True),
                         {"action": "reponse_directe"})

    def test_temps_non_repondu_une_seule_relance(self):
        premiere = self.action(None, choix=dict(questions_facultatives=False))
        self.assertEqual(premiere["question"], "temps_disponible")
        a = self.action(None, temps_demande=True)
        self.assertNotIn("question", a)
        self.assertIsNone(a["revision"])

    def test_confiance_une_seule_invitation_sans_tour_separe(self):
        opts = dict(choix={"confiance": True}, solliciter_confiance=True, etapes={"expliquer": ETAPES[:6]})
        a = self.action(**opts)
        self.assertEqual(a["question"], "confiance_facultative_avec_reponse")
        self.assertNotIn("question", self.action(**opts, confiance_proposee=True))
        self.assertNotIn("question", self.action(**opts, energie=1))
        opts["choix"]["questions_facultatives"] = False
        self.assertNotIn("question", self.action(**opts))

    def test_diagnostic_explicitement_choisi_uniquement(self):
        self.assertEqual(self.action(diagnostic=True)["action"], "diagnostic")
        self.assertEqual(self.action(evaluation=True)["action"], "expliquer_depuis_probleme")
        a = self.action(evaluation=True, etapes={"expliquer": ETAPES}, delai_verifie=True)
        self.assertEqual(a["action"], "verifier_prerequis_et_regle")
        self.assertIsNone(a["revision"])

    def test_protection_suspendue_prioritaire(self):
        self.pause_epreuve()
        a = self.action(None, ponctuel=True, energie=1, visuel="branche",
                        choix=dict(confiance=True, methode="trace"), solliciter_confiance=True)
        self.assertEqual(a["action"], "reprendre_sans_retour")
        for cle in ("methode", "revision", "question", "support", "cout_estime_s"):
            self.assertNotIn(cle, a)
        self.assertEqual(self.action(0)["action"], "suspendre_sans_retour")

    def test_incident_et_pause_en_epreuve(self):
        self.pause_epreuve()
        a = self.action(arret=True, incident=True)
        self.assertEqual(a, dict(action="isoler_travaux_touches_et_rectifier", suspendre=True))

    def test_epreuve_vivante_et_demande_de_solution(self):
        e = Epreuve(oral=True)
        self.assertEqual(self.action(protection=e, ponctuel=True), dict(action="attendre_sans_jugement"))
        self.assertEqual(self.action(protection=e, pause=True), dict(action="suspendre_sans_retour"))
        self.assertEqual(self.action(protection=e, visuel="branche"), dict(action="attendre_reprise"))

    def test_arret_avant_toute_optimisation(self):
        self.assertEqual(self.action(0, arret=True, ponctuel=True), dict(action="interrompre"))
        self.assertEqual(self.action(0, source_manquante=True, ponctuel=True),
                         dict(action="borner_aux_sources_verifiees"))

    def test_pas_de_production_en_mode_sans_code(self):
        self.plan = proposer(self.cat, "demo", ["creer_application", "soutenance"], poids={"produire": 4, "lire": 1})
        self.couts = {"produire": 85, "lire": 60}
        a = self.action(sans_code=True)
        self.assertEqual(a["unite"], "lire")
        self.assertEqual(a["format"], "lecture")

    def test_preference_visuelle_outil_non_verifie(self):
        a = self.action(choix={"methode": "schema"})
        self.assertEqual((a["support"], a["motif"]), ("texte", "repli_texte"))
        a = self.action(choix={"methode": "schema"}, moyens={"visuels": {"etat": "verifie"}})
        self.assertEqual(a["support"], "logigramme")
        self.assertEqual(self.action(visuel="interface", moyens={"visuels": {"etat": "verifie"}})["support"],
                         "texte")

    def test_preference_texte_prime_sur_visuel(self):
        a = self.action(choix={"methode": "texte"}, visuel="branche", moyens={"visuels": {"etat": "verifie"}})
        self.assertEqual(a["support"], "texte")

    def test_une_migration_veto_sur_ancien_rappel_et_bilan(self):
        a = dict(projet="base", version="a", complet=True, modules={"m": "def gain(x):return x"})
        b = dict(a, version="b", modules={"m": "def gain(x):return x*2"})
        options = dict(autorise=True, avant=a, apres=b, liens={"lire": ["m.gain"]})
        resultat = self.action(migration=options, energie=1)
        self.assertEqual(resultat["action"], "preparer_reverification")
        self.assertNotIn("revision", resultat)
        self.assertEqual(bilan(self.dossier(), migration=options)["maitrise"]["numerateur"], 0)

    def test_sources_manquantes_ancien_acquis_non_revendique(self):
        options = dict(autorise=True, avant=None, apres=None, liens={"lire": ["m.gain"]})
        a = self.action(migration=options)
        self.assertNotIn("revision", a)
        self.assertEqual(bilan(self.dossier(), migration=options)["maitrise"]["numerateur"], 0)

    def test_transfert_n_annule_pas_explication_ni_prerequis(self):
        origine = self.dossier()
        dest = self.projet("cible")
        partage = dict(dossiers=[origine], autorise=True, contextes_confirmes=["lire"])
        a = conseiller(dest, self.couts, budget=Budget(400), partage=partage)
        self.assertEqual(a["transfert"], "rappel_bref_puis_application")
        self.assertEqual(a["action"], "expliquer_depuis_probleme")
        self.assertFalse(dest.vue["global_parcours"]["maitrise"]["numerateur"])

    def test_profils_sans_pouvoir_sur_les_notes(self):
        d = self.dossier()
        avant = deepcopy(d.vue)
        for i in [1, 3, 5]:
            conseiller(d, self.couts, budget=Budget(300), energie=i, choix={"confiance": True, "methode": "texte"})
        self.assertEqual(d.vue, avant)

    def test_parametres_par_defaut_reproductibles(self):
        self.assertEqual(vars(DEFAUTS), json.loads((f.ROOT / "assets/reglages.json").read_text("utf8")))
        self.assertEqual(rythme(Budget(10), energie=3, reglages=Reglages(bas=3))["longueur"], "courte")

    def test_parametres_intrusifs_ou_aberrants(self):
        for options in (dict(reserve_s=True), dict(reserve_s=-1), dict(urgence_s=10**10),
                        dict(bas=4), dict(haut=0), dict(observations_min=2), dict(fenetre=201),
                        dict(seances_min=1), dict(ecart_methodes=101), dict(ecart_confiance=0)):
            with self.subTest(options=options), self.assertRaises(ValueError):
                Reglages(**options)
        with self.assertRaises(TypeError):
            Reglages(preuves_min=1)

    def test_nouvel_operateur_dans_une_capacite_deja_validee(self):
        for evaluation in (False, True):
            a = self.action(deja_travaille={"predire", "expliquer"}, etapes={"lire": ETAPES}, delai_verifie=True,
                            nouveautes={"lire"}, evaluation=evaluation)
            self.assertEqual(a["action"], "expliquer_depuis_probleme")
            self.assertIsNone(a["revision"])
        d = self.action(deja_travaille={"predire", "expliquer"}, nouveautes={"lire"}, diagnostic=True)
        self.assertEqual(d["action"], "diagnostic")

    def test_isolement_du_bilan_epreuve_non_encore_consignee(self):
        for statut in ("ouverte", "suspendue"):
            b = bilan(self.dossier(), dict(bilan="detaille"), protection=Epreuve(statut=statut))
            self.assertEqual(b, dict(mode="protege", reprise=dict(action="attendre_sans_retour")))
