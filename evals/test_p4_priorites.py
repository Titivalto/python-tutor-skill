"""Contre-exemples de fin de phase. Ne pas contourner un arrêt ou un prérequis."""
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from bilans import bilan
    from conseil import conseiller
    from migration import migrer_projet
    from moteur import Budget
    from parcours import proposer
finally:
    sys.path.pop(0)


class Priorites(f.Cas):
    def setUp(self):
        super().setUp()
        self.couts = dict(expliquer=160, lire=90, predire=100)
        a = dict(projet="cadran", version="a", complet=True, modules={"m": "def duree(x):return x"})
        b = dict(a, version="b", modules={"m": "def duree(x):return x*2"})
        self.mig = dict(autorise=True, avant=a, apres=b, liens={"lire": ["m.duree"]})

    def conseil(self, **kw):
        return conseiller(self.dossier(), self.couts, budget=Budget(500), **kw)

    def test_reverifier_le_parent_avant_les_dependants(self):
        self.assertEqual(self.conseil(migration=self.mig, energie=1),
                         dict(action="preparer_reverification", unite="lire"))

    def test_meme_priorite_dans_le_bilan(self):
        d = self.dossier()
        for mode in ("court", "detaille"):
            self.assertEqual(bilan(d, dict(bilan=mode), migration=self.mig)["a_revoir"], ["lire"])

    def test_modification_directe_double_ne_saute_pas_le_parent(self):
        self.mig["liens"]["expliquer"] = ["m.duree"]
        self.assertEqual(self.conseil(migration=self.mig)["unite"], "lire")

    def test_parent_sans_sources_aucune_tache_en_aval(self):
        self.mig["apres"] = None
        self.assertEqual(self.conseil(migration=self.mig)["action"], "borner_aux_sources_verifiees")
        self.assertEqual(bilan(self.dossier(), migration=self.mig)["a_revoir"], [])

    def test_parent_archive_attendre_le_nouveau_perimetre(self):
        self.mig["apres"]["modules"] = {"m": "def autre(x):return x+1"}
        r = migrer_projet(self.dossier(), **self.mig)
        self.mig["constats"] = dict(comparaison=r["comparaison"], retraits=["m.duree"])
        self.assertEqual(self.conseil(migration=self.mig), {"action": "reviser_perimetre"})

    def test_pas_de_contournement_du_report_par_une_autre_etiquette(self):
        a = self.conseil(deja_travaille={"expliquer"}, reports={"predire", "lire"})
        self.assertNotIn("unite", a)
        self.assertEqual(a["action"], "bilan")

    def test_parent_reporte_pendant_la_migration(self):
        self.assertNotIn("unite", self.conseil(migration=self.mig, reports={"lire"}))

    def test_rappel_fragile_masque_sans_verrouiller_le_reste(self):
        self.s["rappels"] = [dict(competence_id="predire", palier=0, date_base="2026-03-01", mode="desactive")]
        self.assertNotIn("unite", self.conseil(deja_travaille={"expliquer", "lire"}))
        self.assertEqual(self.conseil()["unite"], "expliquer")
        self.assertEqual(self.conseil(evaluation=True, deja_travaille={"expliquer"})["unite"], "predire")

    def test_nouveaute_du_prerequis_avant_consolidation(self):
        for energie in (1, 5):
            a = self.conseil(nouveautes={"lire"}, energie=energie)
            self.assertEqual((a["unite"], a["action"]), ("lire", "expliquer_depuis_probleme"))

    def test_nouveaute_transitive_controle_avant_production(self):
        self.plan = proposer(self.cat, "demo", ["creer_application", "soutenance"],
                             poids=dict(lire=1, expliquer=1, predire=1, produire=4))
        self.couts["produire"] = 110
        self.assertEqual(self.conseil(nouveautes={"lire"})["unite"], "lire")

    def test_une_reprise_de_cours_seule_respecte_le_sans_code(self):
        self.plan = proposer(self.cat, "demo", ["creer_application", "soutenance"], poids=dict(produire=1))
        self.s["seances"].append(dict(id="cours", mode="cible", objectif="Écrire une fonction",
                                     statut="interrompue", debut="2026-03-02T09:55:00Z",
                                     fin="2026-03-02T10:06:00Z", tentatives=[], abordees=["produire"],
                                     competence_id="produire", prochaine_action="Écrire"))
        self.assertEqual(self.conseil(sans_code=True), {"action": "revoir_cible"})

    def test_une_reprise_reportee_ne_relance_pas(self):
        self.essai(1, aide=True)
        self.s["seances"][-1].update(statut="interrompue", etape="prédiction")
        self.assertNotEqual(self.conseil(reports={"lire"})["action"], "reprendre_etape")
