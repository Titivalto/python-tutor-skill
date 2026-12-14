"""Vérifier à chaque régression les invariants du plan croisé."""
import unittest

if __package__:
    from .croiser_decisions import executer
else:
    from croiser_decisions import executer


class Croisements(unittest.TestCase):
    def test_soixante_quatre_configurations(self):
        donnees = executer()
        self.assertEqual(len(donnees["facteurs"]), 20)
        self.assertEqual(len({x["facteurs"] for x in donnees["essais"]}), 64)
        self.assertEqual(donnees["couverture"][2], dict(groupes=190, modalites=4, repetitions=16))
        self.assertEqual(donnees["couverture"][3], dict(groupes=1140, modalites=8, repetitions=8))
        actions = {x["etape"]["action"] for x in donnees["essais"]}
        self.assertTrue({"rappel_cible", "attendre_sans_jugement", "expliquer_depuis_probleme",
                         "bilan_avant_prolongation", "variante_sans_production", "fonction"} <= actions)
