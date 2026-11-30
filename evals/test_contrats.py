"""Regression tests for the audit probes, valid evidence and chronological boundaries."""
import copy
import unittest

from replay_audit import CASES, Probe, ROOT, make_case


class Contrats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.probe = Probe(ROOT)

    def setUp(self):
        self.docs = copy.deepcopy(self.probe.examples)
        self.s = self.docs["suivi"]

    def test_originaux(self):
        self.assertEqual(self.probe.errors(self.docs), [])

    def test_note_declaree_sans_preuve_est_conservee(self):
        self.s["evaluations"].append({
            "id": "ancien-releve", "evaluation_id": "validation-valeurs",
            "date": self.s["arrete_le"], "ordre": 100, "score_declare": 100,
            "statut_preuve": "insuffisante", "remise_finale": False, "tentatives": [],
            "competences_demontrees": [], "observations": ["Note importée sans pièces justificatives."]})
        self.assertEqual(self.probe.errors(self.docs), [])

    def test_note_documentee_apres_echec(self):
        r = next(x for x in self.s["evaluations"] if x["id"] == "resultat-conditions")
        r["score"] = 72.5
        r["competences_demontrees"] = []
        t = next(x for x in self.s["tentatives"] if x["id"] == "tent-a")
        t.update(resultat="echec", score=60)
        self.s["competences"][1] = {"competence_id": "conditions", "statut": "non_acquise", "preuves": []}
        self.s["rappels"] = []
        self.s["projets"] = []
        self.assertEqual(self.probe.errors(self.docs), [])

    def test_aide_apres_la_remise(self):
        make_case("aide-meme-instant", self.docs)
        helped = self.s["tentatives"][-1]
        submitted = next(x for x in self.s["tentatives"] if x["id"] == "tent-a")
        helped["debut"] = {"date": submitted["date"], "ordre": submitted["ordre"] + 1}
        helped["ordre"] = submitted["ordre"] + 2
        self.assertEqual(self.probe.errors(self.docs), [])

    def test_ordre_independant_du_tableau(self):
        self.s["tentatives"].reverse()
        self.s["evaluations"].reverse()
        self.s["competences"].reverse()
        self.assertEqual(self.probe.errors(self.docs), [])

    def test_rappel_suspendu_borne_incluse(self):
        recall = self.s["rappels"][0]
        recall["suspendu_jusqu_au"] = self.s["arrete_le"][:10]
        rec = self.s["recommandations"][0]
        rec.update(statut="proposee", echeance="2026-10-13")
        self.assertTrue(self.probe.errors(self.docs))
        recall["suspendu_jusqu_au"] = "2026-10-21"
        self.assertEqual(self.probe.errors(self.docs), [])

    def test_rappel_renforce_et_historique(self):
        recall = self.s["rappels"][0]
        recall.update(mode="renforce")
        del recall["suspendu_jusqu_au"]
        rec = self.s["recommandations"][0]
        rec.update(statut="proposee", echeance="2026-10-11")
        self.assertEqual(self.probe.errors(self.docs), [])
        rec["echeance"] = "2026-10-18"
        self.assertTrue(self.probe.errors(self.docs))
        rec["statut"] = "reportee"
        self.assertEqual(self.probe.errors(self.docs), [])

    def test_aide_declaree_sur_ancien_essai_au_meme_instant(self):
        make_case("aide-meme-instant", self.docs)
        self.assertTrue(any("preuve non admissible" in x for x in self.probe.errors(self.docs)))

    def test_revision_sans_action_rejetee(self):
        self.s["recommandations"][0]["statut"] = "proposee"
        self.s["recommandations"][0].pop("recuperation")
        self.assertTrue(self.probe.errors(self.docs))

    def test_diagnostic_anonyme_admis(self):
        self.s["tentatives"][0]["diagnostics"] = ["borne"]
        self.assertEqual(self.probe.errors(self.docs), [])

    def test_diagnostic_consentement_avec_donnee_personnelle(self):
        self.s["conservation_code"] = True
        self.s["tentatives"][0]["diagnostics"] = ["learner" + "@" + "example.invalid"]
        self.assertTrue(self.probe.errors(self.docs))

    def test_seuil_de_demonstration_du_resultat(self):
        # No mastery record is involved; the evaluation itself still needs qualifying evidence.
        self.s["evaluations"][0]["seuils_appliques"] = {"fragile": 98, "acquise": 99, "preuves_min": 2}
        from ouverture_fictive import ouvrir
        ouvrir(self.docs, self.s["evaluations"][0]["id"], dict(fragile=98, acquise=99, preuves_min=2))
        self.assertTrue(any("sans preuve autonome" in x for x in self.probe.errors(self.docs)))

    def test_exercice_hors_evaluation(self):
        self.s["evaluations"][0]["tentatives"][0] = "tent-c"
        self.assertTrue(self.probe.errors(self.docs))

    def test_solution_reservee_dans_une_epreuve_hors_projection(self):
        exam_ids = {ex["id"] for ex in self.docs["examen"]["exercices"]}
        exercise = next(ex for ex in self.docs["catalogue"]["exercices"]
                        if ex["usage"] != "entrainement" and ex["id"] not in exam_ids)
        private = next(x for x in self.docs["prive"]["exercices"] if x["exercice_id"] == exercise["id"])
        exercise["code_initial"] = private["correction"]["solution_reference"]
        self.assertTrue(any("Catalogue des épreuves" in x for x in self.probe.errors(self.docs)))

    def test_projet_et_revision_dans_le_futur(self):
        self.s["projets"][0]["date"] = "2099-01-01"
        self.s["revisions"][0]["date"] = "2099-01-02"
        errors = self.probe.errors(self.docs)
        self.assertTrue(any("projet postérieur" in x for x in errors))
        self.assertTrue(any("révision postérieure" in x for x in errors))

    def test_derniere_utilisation_future_meme_sans_maitrise(self):
        self.s["competences"][0] = {"competence_id": "valeurs", "statut": "non_acquise",
                                    "preuves": [], "derniere_utilisation": "2099-01-01"}
        self.assertTrue(any("dernière utilisation future" in x for x in self.probe.errors(self.docs)))


def regression(case):
    def test(self):
        self.assertTrue(make_case(case, self.docs))
        issues = self.probe.errors(self.docs)
        self.assertTrue(issues, case)
    return test


for case in CASES:
    setattr(Contrats, "test_audit_" + case.replace("-", "_"), regression(case))
