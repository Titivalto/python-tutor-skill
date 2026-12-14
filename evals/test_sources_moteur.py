"""Contrôles F12. Les projets fournis comme chaînes ne sont jamais exécutés."""
import sys
import unittest
from unittest.mock import patch

if __package__:
    from . import verification_locale as demo
else:
    import verification_locale as demo

sys.path.insert(0, str(demo.ROOT / "scripts"))
try:
    from sources import inspecter
finally:
    sys.path.pop(0)


class Sources(unittest.TestCase):
    def test_e_appelants_lignes_empreintes(self):
        j = inspecter(demo.textes(), demo.POINT)
        self.assertEqual(j["nature"], "analyse_statique")
        self.assertEqual(j["versions"], demo.EMPREINTES)
        self.assertEqual(j["fonctions"][demo.POINT], {"fichier": "places.py", "debut": 1, "fin": 4})
        self.assertEqual(j["appels_possibles"], [
            dict(origine="service.message_reservation", cible=demo.POINT, ligne=5)])
        self.assertEqual(j["appelants_possibles"], ["service.message_reservation"])
        self.assertEqual(j["non_resolus"], [])

    def test_e_trace_et_execution_sur_deux_copies_temporaires(self):
        r = demo.verifier()
        self.assertTrue(r["originaux_identiques"])
        self.assertTrue(all(r[k]["concordance"] for k in ("original", "variante")))
        a, b = [r[k]["execution"] for k in ("original", "variante")]
        self.assertEqual(a[:4], [[2, "confirmée"], [2, "confirmée"], [0, "refusée"], [0, "refusée"]])
        self.assertEqual(b[1], [0, "refusée"])
        self.assertEqual([cas for cas, x, y in zip(demo.CAS, a, b) if x != y], [(8, 2), (0, 10)])

    def test_e_refus_version_inconnue_avant_execution(self):
        fichiers = dict(demo.textes(), places="raise AssertionError()")
        with patch.object(demo, "textes", return_value=fichiers), patch.object(demo.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                demo.verifier()
            run.assert_not_called()

    def test_version_absente_et_lien_non_resolu(self):
        partiel = {"service": demo.textes()["service"]}
        with self.assertRaises(ValueError):
            inspecter(partiel, demo.POINT)
        j = inspecter(partiel, "service.message_reservation")
        self.assertEqual(j["dependances_possibles"], [])
        self.assertEqual(j["non_resolus"], [dict(origine="service.message_reservation", ligne=5)])

    def test_alias_et_cycle_de_trois_modules(self):
        sources = {"a": "from b import g as alias\ndef f(): return alias()",
                   "b": "import c as mod\ndef g(): return mod.h()",
                   "c": "from a import f\ndef h(): return f()"}
        j = inspecter(sources, "a.f")
        self.assertEqual(j["appelants_possibles"], ["b.g", "c.h"])
        self.assertEqual(j["dependances_possibles"], ["b.g", "c.h"])
        self.assertEqual(j["non_resolus"], [])

    def test_liaison_masquee_et_appel_dynamique(self):
        for source in ("def f(cible): return cible()", "def f():\n cible = autre\n return cible()",
                       "def f(): return globals()['cible']()", "cible = autre\ndef f(): return cible()"):
            j = inspecter({"a": "def cible(): pass\n" + source}, "a.f")
            self.assertFalse(j["dependances_possibles"])
            self.assertTrue(j["non_resolus"])

    def test_borne_inaccessible_et_cas_discriminants_du_stand(self):
        # Deux règles indiscernables sur le domaine initial. Nouveau domaine après vente à l’unité.
        def contrat(paquets, vendus):
            return 8 * paquets - vendus <= 7

        def mutation(paquets, vendus):
            return 8 * paquets - vendus < 7

        self.assertTrue(all(contrat(n, 0) == mutation(n, 0) for n in range(101)))
        cas = [(1, 2), (1, 1), (1, 0), (2, 9), (1, 8)]
        self.assertEqual([contrat(*c) for c in cas], [True, True, False, True, True])
        self.assertEqual([c for c in cas if contrat(*c) != mutation(*c)], [(1, 1), (2, 9)])

    def test_retour_dans_finally_corrige_la_generalisation(self):
        # Le texte de la contre-épreuve est fixe et local. Pas de source externe.
        def retour(trace):
            try:
                trace.append(5)
                return 5
            finally:
                trace.append(8)
                return 8

        trace = []
        self.assertEqual(retour(trace), 8)
        self.assertEqual(trace, [5, 8])

    def test_pas_d_import_ni_execution_pour_analyse(self):
        j = inspecter({"m": "import inexistant\nraise AssertionError()\ndef f(): return 42"}, "m.f")
        self.assertEqual(j["fonctions"]["m.f"]["debut"], 3)

    def test_entrees_ambigues_ou_hors_limite(self):
        for entier in ({}, {"a": "def f(): pass\ndef f(): pass"}, {"a": "def f("},
                       {"../a": "def f(): pass"}, {"a": " " * 256001}):
            with self.assertRaises(ValueError):
                inspecter(entier, "a.f")
