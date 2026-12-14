"""Reprendre un travail sans transformer des informations de suivi en preuves."""
from copy import deepcopy
import json
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from bilans import bilan, reprise
    from conseil import conseiller
    from moteur import Budget
finally:
    sys.path.pop(0)


class NuancesReprise(f.Cas):
    def pause(self, **champs):
        self.s["seances"][-1].update(statut="interrompue", **champs)
        return self.dossier()

    def sans_detail(self, point):
        champs = {"autonomie_consignee", "aide_exterieure", "aides_revision", "indices"}
        self.assertFalse(champs.intersection(point))

    def test_aide_de_revision_sans_indice_ni_corrige(self):
        for nature in ("syntaxe", "methode", None):
            with self.subTest(nature=nature):
                jeu = f.Cas()
                jeu.setUp()
                t = jeu.essai(1, aide=True, revision="aidee", soutien=nature)
                t.update(correction_vue=False, indices_vus=[])
                jeu.s["seances"][-1]["statut"] = "interrompue"
                dossier = jeu.dossier()
                for point in (reprise(dossier), bilan(dossier, {"bilan": "aucun"})["reprise"],
                              conseiller(dossier, {}, budget=Budget(400))):
                    self.assertTrue(point["aide_signalee"])
                    self.assertFalse(point["correction_vue"])
                    self.assertEqual(point["indices"], [])
                    self.assertEqual(point.get("aides_revision"), {"lire": nature})
                    self.assertIs(point["autonomie_consignee"], False)
                    self.assertIsNone(point["aide_exterieure"])

    def test_autonomie_consignee_reste_distincte_de_la_reussite(self):
        self.essai(1, reussi=False)
        dossier = self.pause()
        avant = deepcopy(dossier.vue)
        point = reprise(dossier)
        self.assertIs(point.get("autonomie_consignee"), True)
        self.assertFalse(point["aide_signalee"])
        self.assertIsNone(point["aide_exterieure"])
        self.assertEqual(point["aides_revision"], {})
        self.assertEqual(dossier.vue, avant)
        self.assertNotIn(point["tentative"], dossier.vue["unites"]["lire"]["preuves"])

    def test_rappel_inconnu_ne_devient_pas_absence_a_la_relecture(self):
        t = self.essai(1)
        t.pop("rappel_immediat")
        point = json.loads(json.dumps(reprise(self.pause())))
        self.assertIsNone(point["rappel_immediat"])
        self.assertIn("aide_exterieure", point)
        self.assertIsNone(point["aide_exterieure"])

    def test_rappel_avant_et_indice_pendant_restent_distincts(self):
        t = self.essai(1, aide=True)
        t.update(indices_vus=[1], rappel_immediat=True, correction_vue=False)
        point = reprise(self.pause())
        self.assertTrue(point["rappel_immediat"])
        self.assertEqual(point["indices"], [1])
        self.assertTrue(point["aide_signalee"])
        self.assertEqual(point.get("aides_revision"), {})

    def test_modifier_le_bilan_ne_modifie_pas_le_journal(self):
        t = self.essai(1, aide=True, revision="aidee", soutien="syntaxe")
        t.update(indices_vus=[1], correction_vue=False)
        d = self.pause()
        point = bilan(d)["reprise"]
        point["indices"].append(3)
        self.assertEqual(d.journal.ts[t["id"]]["indices_vus"], [1])
        point["aides_revision"]["lire"] = "methode"
        suivant = reprise(d)
        self.assertEqual(suivant["indices"], [1])
        self.assertEqual(suivant["aides_revision"], {"lire": "syntaxe"})

    def test_une_aide_ancienne_ne_se_transmet_pas_a_un_essai_distinct(self):
        self.essai(1, aide=True, revision="aidee", soutien="methode")
        courant = self.essai(2)
        point = reprise(self.pause())
        self.assertEqual(point["tentative"], courant["id"])
        self.assertFalse(point["aide_signalee"])
        self.assertEqual(point.get("aides_revision"), {})
        self.assertIs(point["autonomie_consignee"], True)

    def test_pas_de_reprise_du_texte_libre(self):
        marque = "LIEN_PRIVE_HORS_SUJET"
        self.essai(1, aide=True, revision="aidee", soutien="methode")
        point = reprise(self.pause(etape=marque, prochaine_action=marque))
        self.assertNotIn(marque, json.dumps(point))
        self.assertIsNone(point["etape"])

    def test_nouvel_exercice_sans_essai(self):
        self.essai(1, aide=True, revision="aidee", soutien="methode")
        p = self.pause(exercice_id="stock", exercice_version="1.0.0", etape="lecture")
        point = reprise(p)
        self.assertEqual(point["exercice_id"], "stock")
        self.sans_detail(point)

    def test_suspension_epreuve_ne_partage_pas_le_bilan(self):
        self.pause_epreuve()
        d = self.dossier()
        for point in (reprise(d), bilan(d, {"bilan": "detaille"})["reprise"],
                      conseiller(d, {}, budget=Budget(400))):
            self.assertEqual(point["action"], "reprendre_sans_retour")
            self.sans_detail(point)
