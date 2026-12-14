"""T01, T02, T06, T14 et T19 sur un atelier et un service de réservation fictifs."""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import sys
import unittest

if __package__:
    from .test_cibles_13 import ROOT, exemple
else:
    from test_cibles_13 import ROOT, exemple

sys.path.insert(0, str(ROOT / "scripts"))
try:
    from parcours import (OBJECTIFS, agreger, cartographier, comparer_cibles, etat_notion,
                          moyens, progression, proposer, ratio)
    from regles import TACHES, empreinte_document
finally:
    sys.path.pop(0)


class Parcours(unittest.TestCase):
    def setUp(self):
        self.cat = exemple("catalogue")
        self.reg = exemple("ouvertures")
        self.s = exemple("suivi")
        self.plan = exemple("parcours")

    def calcul(self, plan=None):
        cible = self.plan if plan is None else plan
        return progression(cible, self.cat, self.s, self.reg, empreinte_confirmee=empreinte_document(cible))

    def test_soutenance_et_optimisation_avec_revision(self):
        debut = proposer(self.cat, "demo", ["optimiser", "soutenance", "soutenance"])
        self.assertNotIn("ecriture", debut["capacites"])
        self.assertEqual(debut["objectifs"], ["optimiser", "soutenance"])
        vue = progression(debut, self.cat)
        self.assertEqual(vue["diagnostic"]["capacites_sans_unite"], ["architecture", "optimisation"])
        suite = proposer(self.cat, "demo", ["creer_application", "python"], revision=2,
                         poids={"produire": 1, "predire": 2, "lire": 1})
        comparaison = comparer_cibles(debut, suite, self.cat)
        self.assertEqual(comparaison["stables"], ["lire"])
        self.assertEqual(comparaison["reponderees"], ["predire"])
        self.assertEqual(comparaison["ajoutees"], ["produire"])
        self.assertEqual(comparaison["retirees"], ["expliquer"])
        with self.assertRaises(ValueError):
            comparer_cibles(suite, debut, self.cat)
        with self.assertRaises(ValueError):
            comparer_cibles(debut, dict(suite, apprenant_id="autre"), self.cat)

    def test_huit_objectifs_et_huit_capacites_modifiables(self):
        self.assertEqual(len(OBJECTIFS), 8)
        self.assertEqual(len(TACHES), 8)
        for but in OBJECTIFS:
            with self.subTest(but=but):
                plan = proposer(self.cat, "demo", [but], capacites=TACHES)
                self.assertEqual(set(plan["capacites"]), TACHES.keys())
        sans_code = proposer(self.cat, "demo", ["python"], capacites=["comprehension"])
        self.assertEqual(sans_code["unites"], {"lire": 1})

    def test_cible_ponctuelle_et_prerequis_hors_cible(self):
        cible = proposer(self.cat, "demo", ["notion"], notion_id="borne", capacites=["prediction"])
        d = progression(cible, self.cat)["diagnostic"]
        self.assertIsNone(d["prochaine_unite"])
        self.assertEqual(d["prerequis_manquants"], {"predire": ["lire"]})
        self.assertEqual(self.calcul(cible)["global_parcours"]["validation"], ratio(1, 1))
        self.assertEqual(self.calcul(cible)["unites"]["lire"]["etat"], "hors_objectif")

    def test_capacite_ou_objectif_inconnu(self):
        for args in (dict(objectifs=[]), dict(objectifs=["tout"]), dict(objectifs=["python"], capacites=["tout"]),
                     dict(objectifs=["soutenance"], poids={"produire": 1})):
            with self.assertRaises(ValueError):
                proposer(self.cat, "demo", **args)

    def test_declaration_facultative_test_rapide_ou_progressif(self):
        a = progression(self.plan, self.cat)
        self.assertEqual(a["diagnostic"]["prochaine_action"], "positionnement_court")
        self.assertEqual(a["diagnostic"]["prochaine_unite"], "lire")
        self.assertIsNone(a["diagnostic"]["niveau_declare"])
        b = proposer(self.cat, "demo", ["python"], niveau="avance")
        d = progression(b, self.cat)
        self.assertEqual(d["diagnostic"]["prochaine_action"], "observation_en_activite")
        self.assertEqual(d["diagnostic"]["fondement"], "declaration")
        self.assertEqual(d["global_parcours"]["maitrise"], ratio(0, 4))
        self.assertIsNone(d["diagnostic"]["plus_haut_niveau_valide"])
        self.assertEqual(self.calcul(b)["diagnostic"]["plus_haut_niveau_valide"], "debutant")

    def test_recalibrage_apres_reussites_sur_pieces(self):
        plan = proposer(self.cat, "demo", ["python"], capacites=["comprehension", "explication"])
        d = self.calcul(plan)["diagnostic"]
        self.assertEqual(d["difficulte_suggeree"], "intermediaire")
        self.assertEqual(d["plus_haut_niveau_valide"], "debutant")
        self.assertEqual(d["prochaine_unite"], "expliquer")

    def test_deux_difficultes_sans_fausse_validation(self):
        s = self.s
        s["evaluations"], s["competences"] = [], []
        s["tentatives"] = s["tentatives"][:2]
        for t in s["tentatives"]:
            for cle in ("evaluation_id", "passage_id", "attestation"):
                t.pop(cle)
            t.update(autonome=False, indices_vus=[1], resultat="echec", score=25,
                     criteres_pratiques_respectes=False)
        plan = proposer(self.cat, "demo", ["python"], niveau="avance")
        res = progression(plan, self.cat, s, empreinte_confirmee=empreinte_document(plan))
        self.assertEqual(res["diagnostic"]["difficulte_suggeree"], "intermediaire")
        self.assertEqual(res["global_parcours"]["maitrise"], ratio(0, 4))
        self.assertEqual(res["global_parcours"]["autonomie"], ratio(0, 2))
        self.assertEqual(res["unites"]["lire"]["etat"], "en_cours")
        self.assertEqual(res["unites"]["lire"]["preuves"], [])

    def test_proportions_globales_domaines_notion_et_justificatifs(self):
        result = self.calcul()
        g = result["global_parcours"]
        self.assertEqual(g["couverture"], ratio(3, 3))
        self.assertEqual(g["validation"], ratio(2, 3))
        self.assertEqual(g["evaluation"], ratio(2, 3))
        self.assertEqual(g["maitrise"], ratio(1, 3))
        self.assertEqual(g["autonomie"], ratio(4, 4))
        self.assertEqual(g["retention"], ratio(0, 0))
        self.assertEqual(g["sans_mesure"], ["expliquer"])
        self.assertEqual(result["capacites"]["ecriture"]["maitrise"], ratio(0, 0))
        self.assertEqual(result["domaines"]["decisions"]["validation"], ratio(1, 2))
        self.assertEqual(result["domaines"]["valeurs"]["maitrise"], ratio(1, 1))
        self.assertEqual(result["notions"][0]["etat"], "en_cours")
        self.assertEqual(result["notions"][1]["etat"], "maitrise")
        self.assertEqual(result["unites"]["produire"]["etat"], "hors_objectif")
        self.assertEqual(result["unites"]["expliquer"]["etat"], "decouvert")
        self.assertEqual(result["unites"]["predire"]["etat"], "fragile")
        preuves = result["unites"]["lire"]["decisions_sur_pieces"]
        self.assertEqual(len(preuves), 2)
        self.assertEqual({p["score"] for p in preuves}, {"90", "100"})
        self.assertEqual({p["seuils"]["acquise"] for p in preuves}, {"90"})

    def test_exemple_cinq_unites_du_plan_approuve(self):
        etats = ("maitrise", "fragile", "en_cours", "decouvert", "non_evalue", "hors_objectif")
        lignes = [dict(id=str(i), poids=1, etat=e, evaluee=i < 3) for i, e in enumerate(etats)]
        bilan = agreger(lignes)
        for nom, attendu in zip(("couverture", "evaluation", "validation", "maitrise"), (80, 60, 40, 20)):
            self.assertEqual(bilan[nom]["pourcentage"], attendu)
        self.assertEqual(bilan["sans_mesure"], ["3", "4"])
        self.assertEqual(etat_notion(["fragile", "maitrise", "hors_objectif"]), "fragile")
        self.assertEqual(etat_notion(["maitrise", "non_evalue"]), "en_cours")
        self.assertEqual(etat_notion(["decouvert", "non_evalue"]), "decouvert")
        self.assertEqual(etat_notion(["non_evalue"]), "non_evalue")

    def test_cible_vide_et_ponderation(self):
        vide = proposer(self.cat, "demo", ["optimiser"], capacites=["optimisation"])
        vide_calc = self.calcul(vide)
        self.assertIsNone(vide_calc["global_parcours"]["maitrise"]["pourcentage"])
        self.assertEqual(vide_calc["diagnostic"]["capacites_sans_unite"], ["optimisation"])
        p = dict(self.plan, revision=2, unites={"lire": 2, "expliquer": 1, "predire": 1})
        self.assertEqual(self.calcul(p)["global_parcours"]["maitrise"], ratio(2, 4))
        for poids in (0, -1, 1.5, 1000001, True):
            with self.assertRaises(ValueError):
                self.calcul(dict(p, unites={"lire": poids}))

    def test_arrondi_exact_au_demi_superieur(self):
        self.assertEqual(ratio(1, 32)["pourcentage"], 3.13)
        self.assertEqual(ratio(2, 3)["pourcentage"], 66.67)
        for d in range(1, 128):
            for n in range(d + 1):
                attendu = int(Fraction(10000 * n, d) + Fraction(1, 2)) / 100
                self.assertEqual(ratio(n, d)["pourcentage"], attendu)
        for n, d in ((-1, 1), (10, 9), (1, 0)):
            with self.assertRaises(ValueError):
                ratio(n, d)

    def test_bilan_invariant_par_permutation_du_journal(self):
        attendu = self.calcul()
        for champ in ("evaluations", "competences", "tentatives"):
            self.s[champ].reverse()
        self.reg["passages"].reverse()
        self.assertEqual(attendu, self.calcul())

    def test_manipulation_apres_coup_et_pourcentage_impose(self):
        h = empreinte_document(self.plan)
        for faux in (dict(self.plan, unites={"lire": 1}), dict(self.plan, revision=2),
                     dict(self.plan, maitrise=100), dict(self.plan, apprenant_id="autre")):
            with self.assertRaises(ValueError):
                progression(faux, self.cat, self.s, self.reg, empreinte_confirmee=h)
        with self.assertRaises(ValueError):
            progression(self.plan, self.cat, self.s, self.reg)
        with self.assertRaises(ValueError):
            progression(self.plan, self.cat, self.s, empreinte_confirmee=h)
        self.cat["competences"][0]["branche"] = "autre"
        with self.assertRaises(ValueError):
            self.calcul()

    def test_code_hors_consentement_meme_non_reconnaissable(self):
        self.s["tentatives"][0]["code"] = "42"
        with self.assertRaises(ValueError):
            self.calcul()

    def test_aucun_credit_partiel_si_une_piece_invalide(self):
        self.s["tentatives"][-1]["indices_vus"] = [1]
        with self.assertRaises(ValueError):
            self.calcul()

    def test_retention_differee_autonome_et_aidee(self):
        # Une mesure différée exige deux exercices distincts, sans réutiliser la validation.
        if __package__:
            from .test_incidents_moteur import Observations
        else:
            from test_incidents_moteur import Observations
        for n, aide in enumerate((False, True), 2):
            t = Observations.trace(self, n, reussi=True, aide=aide)
            jour = f"2026-03-0{n}"
            t.update(id=f"rappel-{n}", debut=dict(date=jour+"T11:01:00Z", ordre=10*n),
                     date=jour+"T11:02:00Z", ordre=10*n+1, indices_vus=[1] if aide else [])
            self.plan["empreinte_catalogue"] = empreinte_document(self.cat)
            self.s["revisions"].append(dict(competence_id="lire", date=jour, tentative_id=t["id"],
                                            resultat="aidee" if aide else "autonome", origine="ciblee"))
        self.s["revisions"].append(dict(competence_id="lire", date="2026-03-05", resultat="echec", origine="ciblee"))
        vue = self.calcul()["global_parcours"]
        self.assertEqual(vue["autonomie"], ratio(5, 6))
        self.assertEqual(vue["retention"], ratio(1, 2))
        self.assertEqual(vue["revisions_non_mesurables"], 1)
        self.assertEqual(vue["maitrise"], ratio(1, 3))
        self.s["tentatives"][-1]["rappel_immediat"] = True
        self.assertEqual(self.calcul()["global_parcours"]["retention"], ratio(1, 1))
        self.s["revisions"].append(deepcopy(self.s["revisions"][0]))
        with self.assertRaises(ValueError):
            self.calcul()


class Carte(unittest.TestCase):
    def setUp(self):
        self.cat = exemple("catalogue")
        self.carte = exemple("carte")

    def analyser(self):
        return cartographier(self.carte, self.cat, "places-acceptables")

    def test_ancres_rattachees_aux_deux_modules(self):
        for liste in ("noeuds", "relations", "ancrages"):
            for item in self.carte[liste]:
                ref = item["source"]
                doc = (ROOT / "evals/benchmark/projet" / ref["document"]).read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(sha256(doc).hexdigest(), ref["revision"])
                self.assertLessEqual(ref["ligne"], len(doc.splitlines()))
        vue = self.analyser()
        self.assertEqual(vue["unites_a_examiner"], ["expliquer", "lire", "predire"])
        self.assertIn("service", vue["dependants_et_point_initial"])
        self.assertEqual(vue["prerequis"]["predire"], ["lire"])

    def test_cycle_technique_termine_et_cycle_pedagogique_refuse(self):
        r = self.carte["relations"][3]
        self.carte["relations"].append(dict(r, de=r["vers"], vers=r["de"]))
        vue = self.analyser()
        self.assertEqual(len(vue["dependants_et_point_initial"]), 5)
        self.cat["competences"][0]["prerequis"] = ["predire"]
        self.cat["competences"][1]["suites"].append("lire")
        with self.assertRaises(ValueError):
            self.analyser()

    def test_appel_dynamique_hypothetique_isole(self):
        self.carte["relations"][3]["source"]["methode"] = "hypothese"
        vue = self.analyser()
        self.assertEqual(vue["relations_incertaines"], 1)
        self.assertEqual(vue["unites_a_examiner"], ["lire"])
        self.carte["ancrages"][0]["source"]["methode"] = "hypothese"
        self.assertFalse(self.analyser()["unites_a_examiner"])
        self.carte["noeuds"][2]["source"]["methode"] = "hypothese"
        self.assertFalse(self.analyser()["dependants_et_point_initial"])

    def test_fausse_version_noeud_inconnu_ou_relation_repetee(self):
        for champ in ("relations", "ancrages", "noeuds"):
            self.carte = exemple("carte")
            self.carte[champ].append(self.carte[champ][0])
            with self.assertRaises(ValueError):
                self.analyser()
        self.carte = exemple("carte")
        self.carte["relations"][0]["vers"] = "inconnu"
        with self.assertRaises(ValueError):
            self.analyser()
        self.carte = dict(exemple("carte"), catalogue_version="1.0.1")
        with self.assertRaises(ValueError):
            self.analyser()


class Moyens(unittest.TestCase):
    def test_aucun_outil_presume_en_chat_texte(self):
        inconnu = moyens()
        self.assertEqual(len(inconnu), 6)
        self.assertTrue(all(x["etat"] == "inconnu" and x["repli"] for x in inconnu.values()))
        sans = moyens(absents={"stockage", "python"})
        self.assertEqual(sans["python"]["etat"], "indisponible")
        self.assertIn("fiche", sans["stockage"]["repli"])

    def test_isolation_preuve_et_retrait_d_autorisation(self):
        outils = {"python", "ordinateur", "visuels", "lecture", "stockage", "analyse"}
        permis = outils - {"stockage"}
        essayes = permis - {"analyse"}
        vue = moyens(outils, permis, essayes)
        self.assertEqual(vue["python"]["etat"], "isolation_non_etablie")
        self.assertEqual(vue["visuels"]["etat"], "verifie")
        self.assertEqual(vue["analyse"]["etat"], "a_verifier")
        self.assertEqual(vue["stockage"]["etat"], "non_autorise")
        vue = moyens(outils, permis - {"ordinateur", "visuels"}, essayes, isolation=True)
        self.assertEqual(vue["python"]["etat"], "verifie")
        self.assertTrue(vue["ordinateur"]["repli"])
        self.assertTrue(vue["visuels"]["repli"])
