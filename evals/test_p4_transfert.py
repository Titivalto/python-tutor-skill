"""Deux projets, quatre portées et un dossier hors autorisation."""
from copy import deepcopy
import json
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from profil import migrer, nouveau
    from transfert import profil_global, transferer
finally:
    sys.path.pop(0)


class Transfert(f.Cas):
    def setUp(self):
        super().setUp()
        self.source = self.dossier()

    def lire(self, dest, **kw):
        return transferer([self.source], dest, autorise=True, contextes_confirmes=["lire"], **kw)["conseils"]["lire"]

    def test_sans_consentement(self):
        with self.assertRaises(PermissionError):
            profil_global([self.source])
        with self.assertRaises(PermissionError):
            transferer([self.source], self.projet("cible"))

    def test_acquis_general_deux_projets_meme_contenu(self):
        self.projet("four")
        autre = self.dossier()
        a = profil_global([self.source, autre, self.source], autorise=True)
        self.assertEqual(a["contenus_distincts"], 2)
        self.assertEqual(len(a["python"]), 1)
        self.assertEqual(a["python"][0]["capacite"], "comprehension")
        self.assertEqual(a, profil_global([autre, self.source], autorise=True))

    def test_dossier_non_original_refuse(self):
        for d in [nouveau("demo"), migrer(self.s, self.cat, self.reg),
                  f.Pieces(self.plan, self.cat), dict(maitrise=100)]:
            with self.subTest(d=type(d)), self.assertRaises(ValueError):
                profil_global([d], autorise=True)

    def test_origine_la_plus_recente_rectifiee_prime(self):
        ancien = self.instantane()
        self.retrait(1)
        apres = self.dossier()
        for sources in ([ancien, apres], [apres, ancien]):
            self.assertFalse(profil_global(sources, autorise=True)["python"])

    def test_contradiction_simultanee_refusee(self):
        self.retrait(1)
        with self.assertRaises(ValueError):
            profil_global([self.source, self.dossier()], autorise=True)

    def test_copie_rectifiee_dans_un_autre_catalogue(self):
        self.projet("theatre")
        self.retrait(1)
        self.assertEqual(profil_global([self.source, self.dossier()], autorise=True)["contenus_distincts"], 0)

    def test_eleves_distincts(self):
        dest = self.projet("bal", apprenant="autre")
        with self.assertRaises(ValueError):
            self.lire(dest)
        with self.assertRaises(ValueError):
            profil_global([self.source, self.dossier()], autorise=True)

    def test_reutilisation_compatible_sans_preuve_locale(self):
        dest = self.projet("bal")
        avant = deepcopy(dest.vue)
        self.assertEqual(self.lire(dest), "rappel_bref_puis_application")
        r = transferer([self.source], dest, autorise=True, contextes_confirmes=["lire"])
        self.assertEqual((r["validations_importees"], r["preuves_ajoutees"]), (0, 0))
        self.assertEqual(dest.vue, avant)
        self.assertEqual(dest.vue["global_parcours"]["maitrise"]["numerateur"], 0)
        self.assertEqual(r["conseils"]["predire"], "aucun_transfert")

    def test_contexte_inconnu(self):
        dest = self.projet("bal")
        c = transferer([self.source], dest, autorise=True)["conseils"]
        self.assertEqual(c["lire"], "tester_transfert")

    def test_difficulte_superieure(self):
        self.assertEqual(self.lire(self.projet("bal", niveau="avance")), "tester_transfert")

    def test_specificite_projet_et_noyau_global(self):
        self.projet("atelier", "projet.billets")
        self.source = self.dossier()
        self.assertFalse(profil_global([self.source], autorise=True)["python"])
        self.assertEqual(self.lire(self.projet("cible", "projet.billets")), "verifier_localement")
        self.assertEqual(self.lire(self.projet("cible", "projet.recettes")), "verifier_localement")
        self.assertEqual(self.lire(self.projet("cible", "python")), "diagnostic_cible")

    def test_bibliotheque_compatible_et_version_inconnue(self):
        nom = "bibliotheque.courbes"
        self.projet("atelier", nom)
        self.source = self.dossier()
        dest = self.projet("autre", nom)
        self.assertEqual(self.lire(dest), "verifier_version_et_usage")
        versions = {"atelier": {nom: "1.2"}}
        self.assertEqual(self.lire(dest, versions_sources=versions, versions_cibles={nom: "1.2"}),
                         "rappel_et_controle_local")
        self.assertEqual(self.lire(dest, versions_sources=versions, versions_cibles={nom: "1.3"}),
                         "verifier_version_et_usage")
        self.assertEqual(self.lire(self.projet("autre", "bibliotheque.grilles")), "diagnostic_cible")

    def test_confidentialite_de_la_projection_vers_la_destination(self):
        dest = self.projet("cible")
        t = json.dumps(transferer([self.source], dest, autorise=True, contextes_confirmes=["lire"]))
        for prive in ["atelier-du-livre", "essai", "demo", "reliure", "empreinte", "100", "expressions"]:
            self.assertNotIn(prive, t)

    def test_contexte_hors_parcours(self):
        with self.assertRaises(ValueError):
            transferer([self.source], self.projet("cible"), autorise=True, contextes_confirmes=["produire"])

    def test_reussites_aidees_ne_compensent_pas_retrait(self):
        self.retrait(1)
        self.serie(1, 1, 1, aide=True, estimation=100)
        self.assertEqual(profil_global([self.dossier()], autorise=True)["contenus_distincts"], 0)

    def test_acquis_general_conserve_apres_retrait_de_la_cible(self):
        ancien = self.instantane()
        self.plan["unites"].pop("lire")
        self.plan["revision"] = 2
        apres = self.dossier()
        self.assertEqual(apres.vue["unites"]["lire"]["etat"], "hors_objectif")
        self.assertEqual(profil_global([apres], autorise=True)["contenus_distincts"], 0)
        self.assertEqual(profil_global([ancien, apres], autorise=True)["contenus_distincts"], 2)

    def test_derniere_rectification_prime_sur_ancienne_cible(self):
        ancien = self.instantane()
        self.retrait(1)
        self.plan["unites"].pop("lire")
        self.plan["revision"] = 2
        self.assertEqual(profil_global([ancien, self.dossier()], autorise=True)["contenus_distincts"], 0)
