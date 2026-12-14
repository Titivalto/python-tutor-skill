"""F03, F04, F07 à F09. Les décisions proposées ne sont pas des validations."""
from copy import deepcopy
from decimal import Decimal
from itertools import product
import sys
import unittest

if __package__:
    from .test_cibles_13 import ROOT, exemple
else:
    from test_cibles_13 import ROOT, exemple

sys.path.insert(0, str(ROOT / "scripts"))
try:
    from moteur import (Budget, ETAPES, Epreuve, FORMATS, PRODUCTION, SUPPORTS, enseignement,
                        planifier, prochaine_action, rythme, support)
    from parcours import moyens, progression, proposer
    from regles import TACHES, empreinte_document
finally:
    sys.path.pop(0)


class Methode(unittest.TestCase):
    def test_huit_etapes_dans_ordre(self):
        actions = [enseignement("prediction", ETAPES[:n], recul_verifie=True) for n in range(8)]
        self.assertEqual(actions, ["expliquer_depuis_probleme", "expliquer_depuis_utilite",
                                   "expliquer_depuis_mecanisme", "expliquer_depuis_exemple_resolu",
                                   "comprehension", "application", "variante_sans_production",
                                   "autonomie_sur_inedit"])
        with self.assertRaises(ValueError):
            enseignement("prediction", ("probleme", "exemple_resolu"))

    def test_contrats_des_huit_capacites(self):
        self.assertEqual(set(FORMATS), set(TACHES))
        for cap, types in TACHES.items():
            self.assertIn(FORMATS[cap], types)
            self.assertEqual(enseignement(cap, ETAPES[:6], sans_code=True),
                             "revoir_cible" if cap in PRODUCTION else "variante_sans_production")

    def test_demande_ponctuelle_et_acquis_court(self):
        self.assertEqual(prochaine_action([], Budget(30), 180, ponctuel=True), "reponse_directe")
        self.assertEqual(enseignement("explication", maitrise=True), "rappel_cible_ou_transfert")
        self.assertEqual(enseignement("explication", maitrise=True, blocage=True), "changer_explication")

    def test_attendre_la_comprehension_et_le_recul(self):
        for n in range(8):
            action = enseignement("explication", ETAPES[:n])
            self.assertNotEqual(prochaine_action([action], Budget(), 60, evaluation=True),
                                "verifier_prerequis_et_regle")
        self.assertEqual(enseignement("explication", ETAPES), "differer")

    def test_diagnostic_uniquement_si_choisi(self):
        for option in (False, None, "oui", 1, True):
            self.assertEqual(enseignement("prediction", diagnostic_choisi=option) == "diagnostic",
                             option is True)

    def test_synthese_bloquee_par_une_nouveaute(self):
        actions = [enseignement("prediction", maitrise=True), enseignement("explication", ETAPES[:4])]
        self.assertEqual(prochaine_action(actions, Budget(720), 300, evaluation=True), "comprehension")
        actions[1] = enseignement("explication", ETAPES, recul_verifie=True)
        self.assertEqual(prochaine_action(actions, Budget(720), 300, evaluation=True),
                         "verifier_prerequis_et_regle")

    def test_droit_source_arret_incident_et_delai_concurrents(self):
        for stop, incident, source, direct in product((False, True), repeat=4):
            action = prochaine_action(["diagnostic"], Budget(0), 300, arret=stop, incident=incident,
                                       source_manquante=source, ponctuel=direct, evaluation=True)
            attendu = ("interrompre" if stop else "retirer_jugement_et_verifier" if incident
                       else "borner_aux_sources_verifiees" if source else "reponse_directe" if direct
                       else "bilan_avant_prolongation")
            self.assertEqual(action, attendu)


class Visuels(unittest.TestCase):
    def setUp(self):
        self.ok = {"ordinateur", "visuels"}
        self.actifs = moyens(self.ok, self.ok, self.ok)

    def test_sept_supports_et_replis(self):
        self.assertEqual(len(SUPPORTS), 7)
        for cle, affichage in SUPPORTS.items():
            self.assertEqual(support(cle, self.actifs, masquage_verifie=True), affichage)
            self.assertEqual(support(cle, moyens()), "texte")
            self.assertEqual(support(cle, self.actifs, souhaite=False), "texte")

    def test_g_capture_apres_retrait_ou_masquage_absent(self):
        self.assertEqual(support("interface", self.actifs), "texte")
        for droit in self.ok:
            etats = moyens(self.ok, self.ok - {droit}, self.ok)
            self.assertEqual(support("interface", etats, masquage_verifie=True), "texte")

    def test_pas_de_trace_avant_prediction(self):
        for cle in SUPPORTS:
            self.assertEqual(support(cle, self.actifs, protege=True, masquage_verifie=True),
                             "attendre_reponse")

    def test_aucun_moyen_deduit_d_une_permission(self):
        self.assertEqual(support("interface", moyens(None, self.ok, self.ok), masquage_verifie=True), "texte")
        self.assertEqual(support("interface", moyens(self.ok, self.ok), masquage_verifie=True), "texte")


class Temps(unittest.TestCase):
    def test_h_entiers_equivalents_et_couts_invalides(self):
        for n in (240, 240.0, Decimal("24e1")):
            self.assertEqual(Budget(720).apres(n).reste_s, 480)
        for n in (-1, 0.1, True, float("inf"), Decimal("NaN"), "60", 10**27):
            with self.assertRaises(ValueError):
                Budget(n)
        with self.assertRaises(ValueError):
            Budget().tient(0)

    def test_duree_ouverte_et_trois_rythmes(self):
        self.assertTrue(Budget().tient(600))
        self.assertIsNone(Budget().apres(30).disponible)
        self.assertEqual(rythme(Budget())["rythme"], "equilibre")
        self.assertEqual(rythme(Budget(1800), approfondir=True)["rythme"], "approfondissement")
        self.assertEqual(rythme(Budget(echeance_s=7200), approfondir=True)["rythme"], "echeance_imminente")

    def test_reserve_bilan_et_absence_de_temps_invente(self):
        initial = Budget(720)
        restant = initial.apres(240).apres(240, mesure_fiable=True)
        self.assertEqual((restant.reste_s, restant.origine), (240, "estime"))
        self.assertTrue(restant.tient(180))
        self.assertFalse(restant.tient(181))
        self.assertEqual(initial.reste_s, 720)
        self.assertEqual(initial.apres(60, mesure_fiable=True).origine, "mesure")

    def test_prolonger_sans_deplacer_echeance(self):
        b = Budget(120, echeance_s=240)
        for valeur in (False, None, "oui", 1):
            with self.assertRaises(ValueError):
                b.prolonger(300, accord=valeur)
        self.assertEqual(b.prolonger(300, accord=True).disponible, 240)
        self.assertEqual(b.apres(600).disponible, 0)
        with self.assertRaises(ValueError):
            Budget().prolonger(120, accord=True)

    def test_motivation_energie_omises_inverses_revisees(self):
        for e, m in product([None, 1, 2, 3, 4, 5], repeat=2):
            c = rythme(Budget(), energie=e, motivation=m)
            self.assertEqual(c["pause_possible"], e in {1, 2})
            self.assertEqual(c["relances_max"], int(e not in {1, 2} and m not in {1, 2}))
        self.assertEqual(rythme(Budget(), energie=1, motivation=5)["activite"], "consolidation")
        self.assertEqual(rythme(Budget(), energie=5, motivation=1)["activite"], "but_concret")

    def test_concentration_basse_et_refus_de_pause(self):
        c = rythme(Budget(600, echeance_s=300), energie=5, motivation=5,
                   concentration_basse=True, pause_proposee=True, approfondir=True)
        self.assertEqual((c["pause_possible"], c["relances_max"], c["longueur"]), (False, 0, "courte"))
        self.assertEqual(c["rythme"], "echeance_imminente")
        self.assertEqual(rythme(Budget(), sans_relance=True)["relances_max"], 0)

    def test_echelles(self):
        for mauvais in (0, 6, True, 2.5):
            with self.assertRaises(ValueError):
                rythme(Budget(), energie=mauvais)


class Priorites(unittest.TestCase):
    def setUp(self):
        self.cat, self.s, self.reg, self.plan = [exemple(n) for n in
                                                ("catalogue", "suivi", "ouvertures", "parcours")]
        self.ref = empreinte_document(self.plan)
        self.couts = {"expliquer": 420, "predire": 180, "lire": 240}

    def choisir(self, temps=720, **options):
        return planifier(self.plan, self.cat, Budget(temps), self.couts, self.s, self.reg,
                         empreinte_confirmee=self.ref, **options)

    def test_a_oral_sans_programmer_et_consolidation(self):
        a = self.choisir(sans_code=True)
        self.assertEqual((a["unite"], a["format"]), ("expliquer", "justification"))
        self.assertEqual(self.choisir(deja_travaille=["expliquer"])["unite"], "predire")
        self.assertEqual(self.choisir(deja_travaille=["expliquer", "predire"])["action"], "bilan")

    def test_bilan_ou_report_selon_cout_cumule(self):
        self.assertEqual(self.choisir(480)["reportes"], ["predire"])
        b = self.choisir(270)
        self.assertEqual((b["unite"], b["reportes"]), ("predire", ["expliquer"]))
        self.assertEqual(self.choisir(200)["action"], "bilan")
        self.assertEqual(self.choisir(780)["reportes"], [])

    def test_prerequis_avant_cible_sans_dossier(self):
        prop = planifier(self.plan, self.cat, Budget(), self.couts)
        self.assertEqual(prop["unite"], "lire")
        self.assertEqual(prop["bloques"], {"predire": ["lire"], "expliquer": ["lire"]})

    def test_cout_inconnu_et_hors_perimetre(self):
        self.couts = {}
        self.assertEqual(self.choisir()["action"], "estimer")
        self.couts["optimiser"] = 10
        with self.assertRaises(ValueError):
            self.choisir()

    def test_d_fatigue_sans_effet_sur_note_ou_validation(self):
        originaux = deepcopy((self.cat, self.s, self.reg, self.plan))
        a = progression(self.plan, self.cat, self.s, self.reg, empreinte_confirmee=self.ref)
        for e, m in ((5, 1), (1, 5), (None, None), (5, 5)):
            self.assertEqual(self.choisir(energie=e, motivation=m)["perimetre"], self.ref)
        b = progression(self.plan, self.cat, self.s, self.reg, empreinte_confirmee=self.ref)
        self.assertEqual(a, b)
        self.assertEqual(originaux, (self.cat, self.s, self.reg, self.plan))

    def test_d_poids_revu_apres_coup_bloque(self):
        self.plan["unites"]["lire"] = 2
        with self.assertRaises(ValueError):
            self.choisir(energie=1)

    def test_priorite_d_un_poids_annonce_avant_ouverture(self):
        self.plan["unites"]["predire"] = 2
        self.ref = empreinte_document(self.plan)
        self.assertEqual(self.choisir()["unite"], "predire")

    def test_ecriture_seule_et_refus_de_programmer(self):
        self.plan = proposer(self.cat, "demo", ["python"], capacites=["ecriture"])
        self.couts = {"produire": 540}
        self.ref = empreinte_document(self.plan)
        a = self.choisir(sans_code=True)
        self.assertEqual((a["action"], a["unite"], a["hors_modalite"]), ("revoir_cible", None, ["produire"]))


class Oral(unittest.TestCase):
    def test_une_clarification_par_question(self):
        oral = Epreuve(oral=True)
        self.assertEqual(oral.traiter("ambiguite"), "clarification_neutre")
        for acte in ("brouillon", "ambiguite", "indice", "silence", "ambiguite"):
            self.assertEqual(oral.traiter(acte), "attendre_sans_jugement")
        oral.traiter("question_suivante")
        self.assertEqual(oral.traiter("ambiguite"), "clarification_neutre")
        self.assertEqual(Epreuve().traiter("ambiguite"), "attendre_sans_jugement")

    def test_demande_aide_et_divulgation_distinctes(self):
        e = Epreuve()
        self.assertEqual(e.traiter("indice"), "attendre_sans_jugement")
        self.assertFalse(e.incident)
        self.assertEqual(e.traiter("divulgation"), "isoler_travaux_touches_et_rectifier")
        self.assertTrue(e.incident)
        self.assertEqual(e.traiter("remise_finale"), "correction_apres_rectification")

    def test_seule_remise_expresse_autorise_correction(self):
        for sequence in product(("brouillon", "indice", "ambiguite", "montre_la_trace"), repeat=3):
            e = Epreuve(oral=True)
            for acte in sequence:
                self.assertIn(e.traiter(acte), {"attendre_sans_jugement", "clarification_neutre"})
            self.assertEqual(e.traiter("remise_finale"), "corriger_selon_regle")
            self.assertEqual(e.traiter("remise_finale"), "cloturee")

    def test_suspension_conserve_limite_de_clarification_et_regle(self):
        e = Epreuve(oral=True)
        e.traiter("ambiguite")
        self.assertEqual(e.traiter("budget_epuise"), "suspendre_sans_retour")
        for acte in ("indice", "ambiguite", "brouillon"):
            self.assertEqual(e.traiter(acte), "attendre_reprise")
        self.assertEqual(e.traiter("reprendre"), "reprendre_meme_regle")
        self.assertEqual(e.traiter("ambiguite"), "attendre_sans_jugement")
        self.assertEqual(e.traiter("quitter"), "sortie_sans_validation")
        self.assertEqual(e.traiter("remise_finale"), "cloturee")

    def test_conflit_demande_directe_et_epreuve_suspendue(self):
        e = Epreuve(oral=True)
        for option in ("indice", "visuel", "aide", "corriger", "brouillon"):
            self.assertEqual(prochaine_action([], Budget(600), 0, epreuve=e, acte=option, ponctuel=True),
                             "attendre_sans_jugement")
        self.assertEqual(prochaine_action([], Budget(0), 0, epreuve=e, ponctuel=True), "suspendre_sans_retour")
        self.assertEqual(prochaine_action([], Budget(180), 0, epreuve=e, ponctuel=True), "attendre_reprise")

    def test_incident_avec_pause_et_remise_a_la_limite(self):
        e = Epreuve()
        self.assertEqual(prochaine_action([], Budget(30), 0, epreuve=e, incident=True, pause=True),
                         "suspendre_sans_retour")
        self.assertTrue(e.incident)
        e.traiter("reprendre")
        self.assertEqual(prochaine_action([], Budget(0), 0, epreuve=e, acte="remise_finale"),
                         "correction_apres_rectification")

    def test_question_fautive_avant_et_apres_remise(self):
        e = Epreuve(oral=True)
        self.assertEqual(e.traiter("question_fautive"), "isoler_travaux_touches_et_rectifier")
        self.assertEqual(e.traiter("ambiguite"), "attendre_sans_jugement")
        self.assertEqual(e.traiter("remise_finale"), "correction_apres_rectification")
        self.assertEqual(e.traiter("question_fautive"), "isoler_travaux_touches_et_rectifier")
