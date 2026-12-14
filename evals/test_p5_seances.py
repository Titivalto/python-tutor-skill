"""Décisions correspondant au contre-audit de tutorat. Les dialogues sont évalués à part."""
import sys
import unittest

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from moteur import Budget, Epreuve, ETAPES, enseignement, prochaine_action, rythme
    from revisions import calendrier
finally:
    sys.path.pop(0)


class Seance(unittest.TestCase):
    def test_premiere_activite_sans_attendre_les_notes(self):
        for energie, motivation in ((None, None), (4, None), (None, 5)):
            choix = rythme(Budget(450), energie=energie, motivation=motivation, sans_relance=True)
            self.assertEqual((choix["activite"], choix["relances_max"]), ("progressive", 0))
        for energie, motivation, activite in ((5, 1, "but_concret"), (1, 5, "consolidation")):
            choix = rythme(Budget(450), energie=energie, motivation=motivation)
            self.assertEqual((choix["longueur"], choix["activite"]), ("courte", activite))

    def test_un_controle_puis_une_seule_application(self):
        etapes = [enseignement("prediction", ETAPES[:n], sans_code=True) for n in (4, 5)]
        self.assertEqual(prochaine_action(etapes, Budget(470), 80), "comprehension")
        self.assertEqual(prochaine_action(etapes[1:], Budget(390), 160), "application")

    def test_bilan_sur_estimation_puis_prolongation(self):
        reste = Budget(540).apres(420)
        self.assertEqual((reste.disponible, reste.origine), (120, "estime"))
        self.assertEqual(prochaine_action(["application"], reste, 75), "bilan_avant_prolongation")
        with self.assertRaises(ValueError):
            reste.prolonger(180)
        suite = reste.prolonger(180, accord=True)
        self.assertEqual((prochaine_action(["application"], suite, 75), suite.origine), ("application", "estime"))

    def test_arret_apres_retour_prime_sur_relance(self):
        for secondes in (0, 40, 1000):
            self.assertEqual(prochaine_action(["application"], Budget(secondes), 50, arret=True), "interrompre")

    def test_retrait_et_interruption_au_milieu_du_passage(self):
        examen = Epreuve()
        self.assertEqual(prochaine_action([], Budget(15), 60, incident=True, arret=True, epreuve=examen),
                         "suspendre_sans_retour")
        self.assertEqual(examen.traiter("reprendre"), "reprendre_meme_regle")
        self.assertEqual(examen.traiter("copie_partielle"), "attendre_sans_jugement")
        self.assertEqual(examen.traiter("remise_finale"), "correction_apres_rectification")


class Conseil(f.Cas):
    def test_revision_conseillee_sans_modification_du_verdict(self):
        pieces = self.dossier()
        avant = pieces.vue["unites"]["predire"]
        preuves = list(avant["preuves"])
        self.assertEqual((avant["etat"], len(preuves)), ("fragile", 2))
        rappel = next(t for t in calendrier(pieces)["rappels"] if t["unite"] == "predire")
        self.assertTrue(rappel["due"])
        apres = pieces.vue["unites"]["predire"]
        self.assertEqual((apres["etat"], apres["preuves"]), ("fragile", preuves))
