"""F05, F09, F12. Les altérations portent exclusivement sur les fixtures locales."""
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys
import unittest

if __package__:
    from .test_cibles_13 import ROOT, DEMO, exemple
else:
    from test_cibles_13 import ROOT, DEMO, exemple

sys.path.insert(0, str(ROOT / "scripts"))
try:
    from contrats import empreinte, forme
    from observations import VARIANTES
    from parcours import progression
    from regles import empreinte_document, empreinte_ouverture, sujet_public
    from suivi import note_ponderee
finally:
    sys.path.pop(0)


class Dossier(unittest.TestCase):
    def setUp(self):
        self.cat, self.s, self.reg, self.plan = [exemple(n) for n in
                                                ("catalogue", "suivi", "ouvertures", "parcours")]

    def calcul(self):
        self.plan["empreinte_catalogue"] = empreinte_document(self.cat)
        return progression(self.plan, self.cat, self.s, self.reg,
                           empreinte_confirmee=empreinte_document(self.plan))

    def ouverture(self, index=1):
        """Émetteur fictif, uniquement pour une règle fixée avant les copies de test."""
        ev = self.cat["evaluations"][index]
        ev["regle_validation"].update(incident_tuteur="neutraliser_sans_baisse", version="1.1.0")
        ex = {x["id"]: x for x in self.cat["exercices"]}
        o = self.reg["passages"][index]
        o.update(empreinte_sujet=empreinte_document(sujet_public(self.cat, ev, ex)), regle_version="1.1.0")
        self.s["evaluations"][index]["empreinte_ouverture"] = empreinte_ouverture(self.reg, o)

    def retrait(self, index=3, **options):
        t = self.s["tentatives"][index]
        r = next(i for i in self.s["evaluations"] if i["id"] == t["passage_id"])
        avis = dict(id=f"r-{index}", passage_id=t["passage_id"], exercice_id=t["exercice_id"],
                    date="2026-03-02T10:00:00Z", motif="question_erronee",
                    empreinte_ouverture=r["empreinte_ouverture"])
        avis.update(options)
        self.reg.setdefault("rectificatifs", []).append(avis)


class Incidents(Dossier):
    def trois_copies(self, minimum=2):
        ev = self.cat["evaluations"][1]
        r = self.s["evaluations"][1]
        ex = dict(self.cat["exercices"][2], id="voyage", contexte_id="voyage",
                  consigne="Prédire la disponibilité du billet.", code_initial="disponible = places >= 2")
        self.cat["exercices"].append(ex)
        self.cat["competences"][1]["exercices"].append(ex["id"])
        ev["exercices"].append(ex["id"])
        ev["bareme"].append(dict(exercice_id=ex["id"], points=10))
        ev["regle_validation"]["seuils_par_competence"] = {
            "predire": dict(self.s["seuils"], preuves_min=minimum)}
        self.ouverture()
        t = deepcopy(self.s["tentatives"][2])
        t.update(id="essai-voyage", exercice_id=ex["id"], score=100,
                 debut=dict(date="2026-03-01T10:20:00Z", ordre=20), date="2026-03-01T10:21:00Z", ordre=21)
        t["attestation"]["empreinte_contenu"] = empreinte(ex)
        self.s["tentatives"].append(t)
        r.update(soumission_finale=dict(date="2026-03-01T10:22:00Z", ordre=22),
                 date="2026-03-01T10:23:00Z", ordre=23, score=90)
        r["tentatives"].append(t["id"])
        self.s["competences"][1]["preuves"].append(t["id"])
        self.assertEqual(self.calcul()["unites"]["predire"]["etat"], "fragile")

    def test_retrait_du_score_faible_ne_promeut_pas(self):
        self.trois_copies()
        self.retrait()
        j = self.calcul()
        self.assertEqual(j["unites"]["predire"]["etat"], "fragile")
        self.assertEqual(j["unites"]["predire"]["preuves"], ["essai-colis", "essai-voyage"])
        self.assertEqual(j["rectification"]["fragiles_maintenues"], ["predire"])
        self.assertEqual(j["rectification"]["notes"]["passage-predire"]["retenue"], "95.00")

    def test_trois_preuves_restent_exigees_apres_retrait(self):
        self.trois_copies(3)
        self.retrait()
        self.assertEqual(self.calcul()["unites"]["predire"]["preuves"], [])

    def test_retrait_seule_preuve_sans_rappel(self):
        self.trois_copies()
        for i in (2, 4):
            self.s["tentatives"][i]["rappel_immediat"] = True
        self.retrait()
        self.assertEqual(self.calcul()["unites"]["predire"]["preuves"], [])

    def test_deux_cli_rejouent_le_meme_retrait(self):
        self.ouverture()
        self.retrait()
        attendu = self.calcul()
        with TemporaryDirectory() as dossier:
            for nom, o in zip(("catalogue", "suivi", "ouvertures", "parcours"),
                              (self.cat, self.s, self.reg, self.plan)):
                (Path(dossier) / nom).write_text(json.dumps(o), encoding="utf-8")

            def commande(script, *args):
                proc = subprocess.run([sys.executable, "-B", ROOT / "scripts" / script, *args],
                                      cwd=dossier, capture_output=True, timeout=30)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return proc.stdout

            commun = ["--suivi", "suivi", "--ouvertures", "ouvertures"]
            sortie = commande("verifier_liens.py", "catalogue", *commun)
            projection = json.loads(sortie.splitlines()[0].split(b" ", 2)[2])
            self.assertEqual(projection, attendu["rectification"])
            vue = commande("profil.py", "progression", "catalogue", "parcours", *commun,
                           "--empreinte-confirmee", empreinte_document(self.plan))
            self.assertEqual(json.loads(vue), attendu)
            self.assertEqual(len(list(Path(dossier).iterdir())), 4)

    def test_sans_clause_pas_de_zero_ni_de_normalisation(self):
        self.retrait()
        j = self.calcul()
        note = j["rectification"]["notes"]["passage-predire"]
        self.assertEqual((note["initiale"], note["recalculee"], note["retenue"]), ("85.00", None, None))
        self.assertEqual(j["unites"]["predire"]["etat"], "en_cours")
        self.assertEqual(j["unites"]["predire"]["observations"], ["essai-colis"])

    def test_avis_entre_prerequis_et_dependants(self):
        self.ouverture(0)
        self.retrait(1)
        j = self.calcul()
        v = j["rectification"]
        self.assertEqual([x["unite"] for x in v["validations_suspendues"]], ["lire", "predire"])
        self.assertIsNone(v["notes"]["passage-predire"]["retenue"])
        self.assertEqual(v["notes"]["passage-lire"]["retenue"], "100.00")
        self.assertFalse(j["unites"]["predire"]["evaluee"])
        self.assertEqual(j["diagnostic"]["prerequis_manquants"]["predire"], ["lire"])
        self.assertEqual(j["diagnostic"]["prochaine_unite"], "lire")

    def test_rectification_limitee_aux_effets_et_originaux_intacts(self):
        self.ouverture()
        avant = self.calcul()
        self.retrait()
        copie = deepcopy((self.cat, self.s, self.reg, self.plan))
        j = self.calcul()
        self.assertEqual(copie, (self.cat, self.s, self.reg, self.plan))
        self.assertEqual(j, self.calcul())
        self.assertEqual(j["unites"]["lire"], avant["unites"]["lire"])
        self.assertEqual(j["rectification"]["tentatives_ecartees"], ["essai-reservation"])
        self.assertEqual(j["rectification"]["notes"]["passage-predire"]["retenue"], "90.00")
        self.assertEqual(j["unites"]["predire"]["preuves"], [])

    def test_rappels_et_recommandations_concernes_signales_separement(self):
        for u in ("lire", "predire"):
            self.s["rappels"].append(dict(competence_id=u, mode="automatique", palier=0, date_base="2026-03-01"))
            self.s["recommandations"].append(dict(id="conseil-"+u, competence_id=u, type="pratique",
                                                  priorite="normale", raison="Nouveau cas", statut="proposee"))
        self.retrait()
        j = self.calcul()
        self.assertEqual(j["rectification"]["a_revoir"], dict(rappels=["predire"],
                        recommandations=["conseil-predire"], projets=[]))
        self.assertEqual(len(self.s["rappels"]), 2)

    def test_plancher_sans_baisse(self):
        self.ouverture()
        self.retrait(2, motif="aide_revelee")
        note = self.calcul()["rectification"]["notes"]["passage-predire"]
        self.assertEqual((note["recalculee"], note["retenue"]), ("80.00", "85.00"))

    def test_toutes_les_questions_annulees(self):
        self.ouverture()
        self.retrait(2)
        self.retrait(3, motif="dependance")
        note = self.calcul()["rectification"]["notes"]["passage-predire"]
        self.assertIsNone(note["recalculee"])
        self.assertIsNone(note["retenue"])

    def test_ponderation_decimale_et_demi_centieme(self):
        self.assertEqual(note_ponderee({"b": {"score": 80}, "c": {"score": 80.01}},
                                       {"a": 100, "b": 0.1, "c": 0.1}), Fraction(8001, 100))
        self.assertEqual(note_ponderee({"x": {"score": 60}, "y": {"score": 100}},
                                       {"x": 1, "y": 3}), 90)

    def test_erreur_ne_masque_pas_note_incompatible(self):
        self.retrait()
        self.s["evaluations"][1]["score"] = 100
        with self.assertRaises(ValueError):
            self.calcul()

    def test_clause_ajoutee_apres_ouverture(self):
        self.retrait()
        self.cat["evaluations"][1]["regle_validation"]["incident_tuteur"] = "neutraliser_sans_baisse"
        with self.assertRaises(ValueError):
            self.calcul()

    def test_avis_duplique_ou_rattachement_faux(self):
        for opts in (dict(id="r-3"), dict(exercice_id="reservation"), dict(exercice_id="tarif"),
                     dict(passage_id="passage-lire"), dict(empreinte_ouverture="1" * 64),
                     dict(date="2026-03-01T10:18:59Z"), dict(date="2027-03-01T10:00:00Z")):
            with self.subTest(opts=opts):
                self.reg["rectificatifs"] = []
                self.retrait(3)
                self.retrait(2, **opts)
                with self.assertRaises(ValueError):
                    self.calcul()

    def test_rectification_par_eleve_ou_registre_ancien_refusee(self):
        self.retrait()
        self.s["rectificatifs"] = self.reg["rectificatifs"]
        self.assertTrue(forme("suivi", self.s))
        self.reg["schema_version"] = "2.2.0"
        self.assertTrue(forme("ouvertures", self.reg))
        cat = exemple("catalogue", DEMO.parent)
        cat["evaluations"][0]["regle_validation"]["incident_tuteur"] = "neutraliser_sans_baisse"
        self.assertTrue(forme("catalogue", cat))

    def test_pas_de_recevabilite_sans_registre(self):
        self.retrait()
        self.reg = None
        with self.assertRaises(ValueError):
            self.calcul()


class Observations(Dossier):
    def trace(self, n, reussi=False, cause=None, aide=False, contexte=None, meme=None):
        origine = self.cat["exercices"][0]
        ex = dict(origine, id=f"calcul-{n}", contexte_id=contexte or f"atelier-{n}",
                  consigne=f"Décris le calcul du prix de {meme or n} lots incluant une remise.",
                  code_initial=f"total = {meme or n} * (10 - 2)")
        co = self.cat["competences"][0]
        co["exercices"].append(ex["id"])
        self.cat["exercices"].append(ex)
        critere = co["criteres_pratiques"][0]
        point = dict(competence_id="lire", critere=critere, constat="reussi" if reussi else "ecart")
        if cause:
            point["hypothese"] = cause
        t = dict(id=f"trace-{n}", exercice_id=ex["id"], exercice_version=ex["version"],
                 debut=dict(date=f"2026-03-0{n+2}T10:00:00Z", ordre=30+n*2),
                 date=f"2026-03-0{n+2}T10:02:00Z", ordre=31+n*2, remise="finale",
                 resultat="reussite" if reussi else "echec", autonome=not aide, indices_vus=[],
                 correction_vue=aide, criteres_pratiques_respectes=reussi, rappel_immediat=False,
                 attestation=dict(empreinte_contenu=empreinte(ex), inedit=True, autonomie_annoncee=True,
                                  contexte_verifie=True), points_observes=[point])
        if reussi:
            t["attestation"]["criteres_observes"] = [critere]
        self.s["tentatives"].append(t)
        return t

    def point(self):
        return self.calcul()["difficultes"][0]

    def test_isole_hypothese_et_pas_de_diagnostic_automatique(self):
        t = self.trace(1)
        p = self.point()
        self.assertEqual(p["etat"], "isole")
        self.assertIsNone(p["hypothese"])
        self.assertEqual(p["ecarts_distincts"], [t["id"]])

    def test_neuf_hypotheses_sans_malus_sur_note(self):
        t = self.trace(1)
        suivi = self.calcul()
        self.assertEqual(len(VARIANTES), 9)
        for cause in VARIANTES:
            with self.subTest(cause=cause):
                t["points_observes"][0].update(hypothese=cause, fatigue_declaree=cause == "fatigue_declaree")
                j = self.calcul()
                self.assertEqual(j["difficultes"][0]["suggestion"], VARIANTES[cause])
                self.assertEqual(j["global_parcours"], suivi["global_parcours"])
                self.assertEqual(j["unites"], suivi["unites"])

    def test_fatigue_sans_declaration_refusee(self):
        self.trace(1, cause="fatigue_declaree")
        with self.assertRaises(ValueError):
            self.calcul()

    def test_recurrence_deux_reussites_et_rechute(self):
        avant = self.calcul()["unites"]["lire"]
        self.trace(1, cause="calcul")
        self.trace(2, cause="consigne")
        self.assertEqual(self.point()["etat"], "recurrent")
        self.trace(3, True)
        self.assertEqual(self.point()["controles"], ["trace-3"])
        self.trace(4, True)
        self.assertEqual(self.point()["etat"], "veille")
        self.trace(5, cause="vocabulaire")
        p = self.point()
        self.assertEqual((p["etat"], p["controles"], p["hypothese"]), ("rechute", [], "vocabulaire"))
        self.trace(6, True)
        self.trace(7, True)
        self.assertEqual(self.point()["controles"], ["trace-6", "trace-7"])
        self.assertEqual(self.calcul()["unites"]["lire"]["preuves"], avant["preuves"])

    def test_travail_renomme_une_seule_occurrence(self):
        self.trace(1)
        self.trace(2, meme=1)
        self.assertEqual(self.point()["etat"], "isole")
        self.trace(3, True, meme=1)
        self.assertEqual(self.point()["controles"], [])

    def test_contextes_identiques_aide_et_immediat_exclus(self):
        self.trace(1)
        self.trace(2)
        self.trace(3, True, aide=True)
        self.trace(4, True)["rappel_immediat"] = True
        self.trace(5, True, contexte="courrier")
        self.trace(6, True, contexte="courrier")
        self.trace(7, True)["attestation"]["inedit"] = False
        p = self.point()
        self.assertEqual((p["etat"], p["controles"]), ("recurrent", ["trace-5"]))

    def test_doublon_contradiction_critere_invente_refuses(self):
        t = self.trace(1, True)
        point = t["points_observes"][0]
        for points in ([point, point], [dict(point, constat="ecart")],
                       [dict(point, critere="Autre")], [dict(point, competence_id="predire")]):
            t["points_observes"] = points
            with self.assertRaises(ValueError):
                self.calcul()

    def test_incident_tuteur_retracte_observation(self):
        t = self.s["tentatives"][3]
        critere = t["attestation"]["criteres_observes"].pop(0)
        t["points_observes"] = [dict(competence_id="predire", critere=critere, constat="ecart")]
        t.update(resultat="echec", score=60, criteres_pratiques_respectes=False)
        self.s["competences"].pop(1)
        self.s["evaluations"][1].update(score=75, competences_demontrees=[])
        self.assertEqual(self.point()["ecarts_distincts"], [t["id"]])
        self.retrait()
        self.assertNotIn("difficultes", self.calcul())
        t["attestation"]["criteres_observes"].insert(0, critere)
        with self.assertRaises(ValueError):
            self.calcul()

    def test_ancien_suivi_inchange(self):
        old = exemple("suivi", DEMO.parent)
        old["tentatives"][0]["points_observes"] = self.trace(1)["points_observes"]
        self.assertTrue(forme("suivi", old))
