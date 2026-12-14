"""Reprise après rappel de méthode. Aucune réponse à une épreuve ne doit filtrer."""
import sys
import unittest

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


class Rappel(f.Cas):
    def dossier_suspendu(self, rappel, *, aide=False):
        jeu = f.Cas()
        jeu.setUp()
        t = jeu.essai(1, aide=aide, revision="aidee" if aide else "autonome", origine="ciblee")
        if rappel is None:
            t.pop("rappel_immediat", None)
        else:
            t["rappel_immediat"] = rappel
        jeu.s["seances"][-1].update(statut="interrompue")
        return jeu.dossier()

    def test_rappel_conserve_dans_les_trois_vues(self):
        for immediat in (True, False):
            with self.subTest(immediat=immediat):
                d = self.dossier_suspendu(immediat)
                point = reprise(d)
                self.assertEqual(point["action"], "verifier_retour_sur_remise")
                self.assertIn("rappel_immediat", point)
                self.assertIs(point["rappel_immediat"], immediat)
                self.assertEqual(conseiller(d, {}, budget=Budget(400)), point)
                self.assertEqual(bilan(d, dict(bilan="aucun"))["reprise"], point)
                retention = d.vue["global_parcours"]["retention"]
                self.assertEqual(retention["denominateur"], 0 if immediat else 1)

    def test_absence_du_champ_ne_signifie_pas_absence_de_rappel(self):
        d = self.dossier_suspendu(None)
        point = reprise(d)
        self.assertIn("rappel_immediat", point)
        self.assertIsNone(point["rappel_immediat"])
        self.assertIsNone(d.vue["global_parcours"]["retention"]["pourcentage"])

    def test_correction_vue_et_rappel_restent_distincts(self):
        for immediat in (True, False):
            with self.subTest(immediat=immediat):
                d = self.dossier_suspendu(immediat, aide=True)
                point = reprise(d)
                self.assertEqual(point["action"], "reprendre_etape")
                self.assertTrue(point["correction_vue"])
                self.assertIs(point.get("rappel_immediat"), immediat)
                self.assertEqual(d.vue["global_parcours"]["retention"]["numerateur"], 0)

    def test_aide_de_methode_sans_indice_ni_corrige(self):
        for aide in (True, False):
            with self.subTest(aide=aide):
                jeu = f.Cas()
                jeu.setUp()
                t = jeu.essai(1, aide=aide, revision="aidee" if aide else "autonome",
                              soutien="methode" if aide else None)
                t.update(indices_vus=[], correction_vue=False, rappel_immediat=False)
                jeu.s["seances"][-1].update(statut="interrompue")
                point = reprise(jeu.dossier())
                self.assertIs(point.get("aide_signalee"), aide)
                self.assertFalse(point["correction_vue"])
                self.assertIs(point["rappel_immediat"], False)

    def test_aucun_detail_supplementaire_sur_une_epreuve_ouverte(self):
        self.pause_epreuve()
        d = self.dossier()
        point = reprise(d)
        self.assertEqual(point["action"], "reprendre_sans_retour")
        self.assertEqual(set(point), {"action", "seance", "passage", "regle", "version", "evaluation", "etat"})
        self.assertEqual(bilan(d)["mode"], "protege")

    def test_fiche_separe_aide_exterieure_et_modalites_de_remise(self):
        lignes = (f.ROOT / "assets/templates/reprise.md").read_text("utf8").lower().splitlines()
        for termes in (("aide", "tuteur", "fil"), ("aide extérieure", "inconnue", "déclaration"),
                       ("remise", "échéance", "durée maximale")):
            with self.subTest(termes=termes):
                self.assertTrue(any(all(m in ligne for m in termes) for ligne in lignes))

    def test_fiche_distingue_avant_pendant_et_inconnu(self):
        texte = (f.ROOT / "assets/templates/reprise.md").read_text("utf8").lower()
        for champ in ("rappel immédiat", "avant", "aide pendant", "inconnu", "différée", "registre"):
            with self.subTest(champ=champ):
                self.assertIn(champ, texte)
