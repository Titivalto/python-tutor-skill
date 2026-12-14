"""Reprise après changement d'exercice dans une seule séance, hors épreuve."""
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
    from personnalisation import tendances
finally:
    sys.path.pop(0)


class ExerciceEnCours(f.Cas):
    def interrompre(self, *, supplement=False):
        ex = next(x for x in self.cat["exercices"] if x["id"] == "stock")
        if supplement:
            ev = next(v for v in self.cat["evaluations"] if "stock" in v["exercices"])
            ex["prerequis"].append("produire")
            ev["regle_validation"]["prerequis"].append("produire")
        self.s["seances"][-1].update(statut="interrompue", exercice_id="stock",
                                     exercice_version=ex["version"], etape="lecture",
                                     competence_id="expliquer", abordees=["lire", "expliquer"])
        return self.dossier()

    def conseil(self, p, secondes=200, **options):
        return conseiller(p, {"lire": 110, "expliquer": 120}, budget=Budget(secondes), **options)

    def test_prerequis_hors_cible_sans_preuve(self):
        p = self.interrompre(supplement=True)
        self.assertFalse(p.journal.decisions.get("produire"))
        self.assertEqual(p.vue["unites"]["produire"]["etat"], "hors_objectif")
        for a in (reprise(p), bilan(p)["reprise"], self.conseil(p, 500)):
            self.assertEqual(a["action"], "revoir_prerequis")
            self.assertNotIn("cout_estime_s", a)

    def test_prerequis_deja_demontre(self):
        p = self.interrompre()
        self.assertTrue(p.journal.decisions.get("lire"))
        self.assertEqual(reprise(p)["action"], "reprendre_etape")
        self.assertEqual(self.conseil(p, 180)["cout_estime_s"], 120)

    def test_exercice_explicite_apres_travail_corrige(self):
        self.essai(1, aide=True)
        p = self.interrompre()
        for a in (reprise(p), bilan(p)["reprise"], self.conseil(p, 500)):
            self.assertEqual(a["action"], "reprendre_etape")
            self.assertEqual(a.get("exercice_id"), "stock")
            self.assertEqual(a["cibles"], ["expliquer"])
            self.assertEqual(a["etape"], "lecture")
            for champ in ("correction_vue", "indices", "tentative", "rappel_immediat", "aide_signalee"):
                self.assertNotIn(champ, a)

    def test_cout_de_la_seule_etape_en_cours(self):
        self.essai(1, aide=True)
        p = self.interrompre()
        for secondes in (180, 200, 500):
            with self.subTest(secondes=secondes):
                self.assertEqual(self.conseil(p, secondes).get("cout_estime_s"), 120)
        self.assertEqual(self.conseil(p, 179)["action"], "bilan_avant_prolongation")

    def test_renseignement_de_l_etape_anterieure_facultatif(self):
        self.essai(1, aide=True)
        p = self.interrompre()
        a = conseiller(p, {"expliquer": 120}, budget=Budget(200))
        self.assertEqual(a["action"], "reprendre_etape")

    def test_ancienne_remise_en_attente_ne_pas_trancher(self):
        self.essai(1)
        p = self.interrompre()
        self.assertEqual(reprise(p)["action"], "point_ambigu")
        self.assertEqual(self.conseil(p)["action"], "point_ambigu")

    def test_protection_prioritaire_sur_un_autre_exercice(self):
        self.pause_epreuve()
        self.s["seances"][-1].update(exercice_id="stock", exercice_version="1.0.0")
        p = self.dossier()
        for a in (reprise(p), self.conseil(p)):
            self.assertIn("sans_retour", a["action"])
            self.assertNotIn("correction_vue", a)

    def test_changement_ne_supprime_pas_historique_ni_aide(self):
        t = self.essai(1, aide=True)
        p = self.interrompre()
        avant = repr(p.journal.data)
        self.conseil(p)
        self.assertEqual(repr(p.journal.data), avant)
        self.assertIn(t["id"], p.journal.aides)
        self.assertIn(t["id"], p.journal.ts)

    def cours(self, prealables, *, avec_exercice):
        self.cat["cours"] = [dict(id="justifier", titre="Justifier", competences=["expliquer"],
                                  prerequis=prealables, probleme="Comment justifier cette quantité ?",
                                  cours_markdown="Lire puis vérifier les étapes du calcul.",
                                  exercices_generaux=[], application_projet=[], approfondissement=[],
                                  validations=["stock", "retard"])]
        s = self.s["seances"][-1]
        s.update(statut="interrompue", cours_id="justifier", etape="lecture")
        if avec_exercice:
            s.update(exercice_id="stock", exercice_version="1.0.0")
        return self.dossier()

    def test_cours_avec_prerequis_supplementaire(self):
        for ex in (False, True):
            with self.subTest(exercice=ex):
                p = self.cours(["lire", "produire"], avec_exercice=ex)
                self.assertEqual(reprise(p)["action"], "revoir_prerequis")
                self.assertEqual(self.conseil(p)["action"], "revoir_prerequis")

    def test_cours_et_exercice_accessibles(self):
        for ex in (False, True):
            with self.subTest(exercice=ex):
                p = self.cours(["lire"], avec_exercice=ex)
                self.assertEqual(self.conseil(p)["cout_estime_s"], 120)

    def test_arret_avant_toute_reprise(self):
        p = self.interrompre(supplement=True)
        self.assertNotIn(self.conseil(p, arret=True)["action"], ("revoir_prerequis", "reprendre_etape"))
        self.assertEqual(self.conseil(p, 60)["action"], "bilan_avant_prolongation")



class Recul(f.Cas):
    def test_six_seances_le_jour_de_la_validation(self):
        for i in range(1, 7):
            t = self.essai(i, estimation=5, jour="2026-03-01", methode="trace" if i <= 3 else "texte", reussi=i <= 3)
            h = f"2026-03-01T{10+i}:"
            t["debut"]["date"], t["date"] = h+"00:00Z", h+"02:00Z"
            self.s["seances"][-1].update(debut=h+"00:00Z", fin=h+"03:00Z")
        p = self.dossier()
        g = tendances(p, dict(confiance=True))["groupes"][0]
        self.assertEqual(g["essai"], "trace")
        self.assertIsNone(g["calibration"])

    def test_reprise_breve_conserve_les_limites_du_solde(self):
        fiche = (f.ROOT / "assets/templates/reprise.md").read_text(encoding="utf-8")
        self.assertIn("en fin d’épreuve", fiche)
        self.assertIn("ne dit pas combien il reste", fiche)
        guide = (f.ROOT / "references/seances-suivi.md").read_text(encoding="utf-8")
        self.assertIn("sans annoncer combien de preuves", guide)
        self.assertIn("consulte le [modèle de reprise]", guide)
