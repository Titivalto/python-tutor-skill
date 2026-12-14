"""Test des hypothèses et du droit de retrait, sans modifier la note ni les validations."""
from copy import deepcopy
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from moteur import Reglages
    from personnalisation import adapter, choix_locaux, tendances
    from profil import fusionner, migrer, nouveau, preferences, verifier_profil
finally:
    sys.path.pop(0)


class Methodes(f.Cas):
    def deux(self, n=3):
        self.serie(*([1]*n))
        self.serie(*([0]*n), debut=n+1, methode="texte")

    def test_isole_ne_fixera_pas_de_profil(self):
        self.essai(1)
        g = tendances(self.dossier())["groupes"][0]
        self.assertEqual(g["methodes"]["trace"]["n"], 1)
        self.assertIsNone(g["essai"])

    def test_deux_par_methode_insuffisant(self):
        self.deux(2)
        self.assertEqual(tendances(self.dossier())["groupes"][0]["raison"], "donnees_insuffisantes")

    def test_comparaison_contextuelle_reversible(self):
        self.deux()
        d = self.dossier()
        a = tendances(d)
        self.assertEqual(adapter(a, "lire", "debutant", "lecture")["methode"], "trace")
        for autre in [("predire", "debutant", "lecture"), ("lire", "intermediaire", "lecture"),
                      ("lire", "debutant", "lecture", "examen"), ("lire", "debutant", "fonction")]:
            self.assertIsNone(adapter(a, *autre)["methode"])
        self.assertIsNone(tendances(d, reglages=Reglages(observations_min=4))["groupes"][0]["essai"])

    def test_fenetre_recente_oublie_ancienne_hypothese(self):
        self.deux()
        self.serie(0, 0, 0, debut=7)
        self.serie(1, 1, 1, methode="texte", debut=10)
        d = self.dossier()
        self.assertIsNone(tendances(d)["groupes"][0]["essai"])
        self.assertEqual(tendances(d, reglages=Reglages(fenetre=3))["groupes"][0]["essai"], "texte")

    def test_aucun_effet_de_la_repetition_du_contenu(self):
        self.serie(1, 1, 1, meme=23)
        self.assertEqual(tendances(self.dossier())["groupes"][0]["methodes"]["trace"]["n"], 1)

    def test_un_meme_creneau_ne_simule_pas_trois_seances(self):
        self.deux()
        visites = self.s["seances"][1:4]
        visites[0].update(fin=visites[-1]["fin"], tentatives=sum([v["tentatives"] for v in visites], []))
        del self.s["seances"][2:4]
        self.assertIsNone(tendances(self.dossier())["groupes"][0]["essai"])

    def test_une_seance_ambigue_est_ecartee(self):
        self.essai(1)
        self.s["seances"].append(dict(self.s["seances"][-1], id="copie"))
        self.assertEqual(tendances(self.dossier())["groupes"], [])

    def test_journal_sans_lien_de_seance(self):
        self.essai(1)
        self.s["seances"].pop()
        self.assertEqual(tendances(self.dossier())["groupes"], [])

    def test_aide_reussie_est_visible_sans_bonus_autonome(self):
        self.essai(1, aide=True, revision="aidee", soutien="syntaxe")
        m = tendances(self.dossier())["groupes"][0]["methodes"]["trace"]
        self.assertEqual((m["aides"], m["reussites"], m["reussites_autonomes"]), (1, 1, 0))
        self.assertEqual(m["retention"]["pourcentage"], 0)

    def test_un_resultat_differe_contradictoire_suspend_la_suggestion(self):
        self.essai(1, reussi=False, revision="echec")
        self.serie(1, 1, debut=2)
        self.essai(4, methode="texte", revision="autonome")
        self.serie(0, 0, methode="texte", debut=5)
        g = tendances(self.dossier())["groupes"][0]
        self.assertEqual(g["raison"], "signaux_contradictoires")
        self.assertIsNone(g["essai"])

    def test_choix_manuel_prime_puis_retrait(self):
        self.deux()
        d = self.dossier()
        p = preferences(nouveau("demo"), methode="analogie")
        a = choix_locaux(d, p, autorise=True)
        self.assertEqual(adapter(tendances(d, a), "lire", "debutant", "lecture")["methode"], "analogie")
        self.assertEqual(choix_locaux(d, p), {})
        a = choix_locaux(d, preferences(p, methode=None), autorise=True)
        self.assertEqual(adapter(tendances(d, a), "lire", "debutant", "lecture")["methode"], "trace")
        self.assertEqual(p["preferences"]["methode"], "analogie")

    def test_profil_tiers_ne_transmet_rien(self):
        with self.assertRaises(ValueError):
            choix_locaux(self.dossier(), nouveau("autre"), autorise=True)

    def test_fusion_pas_de_preference_heritee(self):
        source = preferences(nouveau("demo"), methode="schema", confiance=True)
        self.assertNotIn("preferences", fusionner(nouveau("demo"), source))

    def test_donnees_anciennes_et_preferences_distinctes(self):
        p = migrer(self.s, self.cat, self.reg)
        self.assertEqual(p["schema_version"], "1.0.0")
        ajoute = preferences(p, bilan="detaille")
        self.assertEqual(ajoute["archives"], p["archives"])
        self.assertEqual(verifier_profil(ajoute)["schema_version"], "1.1.0")

    def test_import_ne_modifie_pas_les_preuves(self):
        self.essai(1, estimation=100, aide=True, revision="aidee", soutien="methode")
        p = migrer(self.s, self.cat, self.reg)
        self.assertEqual(p["schema_version"], "1.1.0")
        self.assertEqual(tendances(f.Pieces(self.dossier().plan, self.cat), choix_locaux(
            self.dossier(), p, autorise=True))["groupes"], [])

    def test_preferences_fermees(self):
        for modif in (dict(methode="profil_fixe"), dict(bilan="toujours"), dict(confiance="oui"),
                      dict(seuils=1), dict(questions_facultatives=1)):
            with self.subTest(modif=modif), self.assertRaises(ValueError):
                preferences(nouveau("demo"), **modif)


class Calibration(f.Cas):
    def lire(self, r=Reglages()):
        return tendances(self.dossier(), dict(confiance=True), reglages=r)["groupes"][0]["calibration"]

    def test_desactive_par_defaut_et_sur_refus(self):
        self.serie(0, 0, 0, estimation=100)
        for choix in ({}, dict(confiance=False)):
            self.assertIsNone(tendances(self.dossier(), choix)["groupes"][0]["calibration"])

    def test_surestimation_repetee(self):
        self.serie(0, 0, 0, estimation=70)
        c = self.lire()
        self.assertEqual(c["ecart_moyen_points"], 50)
        self.assertEqual(c["suggestion"], "predire_et_justifier_un_cas_limite")
        self.assertIsNone(self.lire(Reglages(ecart_confiance=51))["suggestion"])

    def test_sous_estimation_repetee_et_seuil_inclusif(self):
        self.serie(1, 1, 1, estimation=75)
        self.assertEqual(self.lire()["suggestion"], "expliciter_une_reussite_puis_varier")

    def test_sans_confiance_ni_conseil(self):
        self.serie(1, 1, 1)
        self.assertIsNone(self.lire())

    def test_deux_erreurs_et_une_aide(self):
        self.serie(0, 0, estimation=95)
        self.essai(3, aide=True, estimation=95, reussi=False)
        self.assertEqual((self.lire()["n"], self.lire()["suggestion"]), (2, None))

    def test_variation_incoherente(self):
        self.serie(0, 0, 0, estimation=100)
        self.essai(4, estimation=10)
        self.assertIsNone(self.lire()["suggestion"])

    def test_sans_score_sur_un_tiers_du_groupe(self):
        self.serie(1, 1, 1, estimation=5)
        del self.s["tentatives"][-1]["score"]
        self.assertEqual(self.lire()["n"], 2)

    def test_rappel_immediat_ecarte(self):
        self.serie(1, 1, 1, estimation=10)
        self.s["tentatives"][-1]["rappel_immediat"] = True
        self.assertEqual(self.lire()["n"], 2)

    def test_confiance_ne_change_ni_acquis_ni_note_ni_autorisations(self):
        self.serie(0, 0, 0, estimation=95)
        avant = self.dossier()
        score = deepcopy(self.s["evaluations"])
        for t in self.s["tentatives"]:
            t["debut"].update(confiance_avant_pct=20, methode="exemple")
        apres = self.dossier()
        self.assertEqual(avant.vue, apres.vue)
        self.assertEqual(score, self.s["evaluations"])
        self.assertEqual(avant.journal.documented, apres.journal.documented)
        self.assertIsNone(self.lire()["suggestion"])

    def test_estimation_hors_bornes(self):
        t = self.essai(1)
        for invalide in [-1, 101, True, 50.5]:
            t["debut"]["confiance_avant_pct"] = invalide
            with self.subTest(invalide=invalide), self.assertRaises(ValueError):
                self.dossier()

    def test_trois_creneaux_superposes_comptent_pour_une_seance(self):
        self.serie(1, 1, 1, estimation=5)
        for s in self.s["seances"][1:]:
            s["debut"] = "2026-03-03T08:00:00Z"
        self.assertEqual(self.lire()["seances"], 1)
        self.assertIsNone(self.lire()["suggestion"])
