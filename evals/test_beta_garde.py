"""Une note documentée ne remplace jamais le reçu d’ouverture indépendant."""
import sys
if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / 'scripts'))
try:
    from bilans import reprise, bilan
    from conseil import conseiller
    from moteur import ETAPES, Budget, planifier
finally:
    sys.path.pop(0)


class Garde(f.Cas):
    def reduire(self):
        self.s['competences'] = []
        self.s['seances'] = []
        self.s['tentatives'] = self.s['tentatives'][:2]
        self.s['evaluations'] = self.s['evaluations'][:1]
        self.s['evaluations'][0]['competences_demontrees'] = []
        self.reg = None

    def test_resultat_sans_ouverture_ni_copie(self):
        self.reduire()
        e = self.s["evaluations"][0]
        self.s["tentatives"] = []
        self.s["evaluations"] = [dict(id=e["id"], evaluation_id=e["evaluation_id"], date=e["date"],
                                      ordre=e["ordre"], tentatives=[], competences_demontrees=[],
                                      observations=[], statut_preuve="insuffisante", remise_finale=False)]
        self.assertEqual(reprise(self.dossier())["action"], "verifier_passage_sans_retour")

    def test_bilan_isole_du_suivi(self):
        for mode in ("court", "detaille"):
            with self.subTest(mode=mode):
                from copy import deepcopy
                d = self.dossier()
                avant = deepcopy(d.vue)
                copie = bilan(d, dict(bilan=mode))
                copie["maitrise"]["pourcentage"] = 100
                copie["couverture"].clear()
                if mode == "detaille":
                    copie["domaines"].clear()
                    copie["indicateurs"]["validation"].clear()
                self.assertEqual(d.vue, avant)
                self.assertEqual(bilan(d)["maitrise"], avant["global_parcours"]["maitrise"])

    def test_sans_registre_avec_empreinte(self):
        self.reduire()
        d = self.dossier()
        self.assertIn("passage-lire", d.journal.documented)
        self.assertNotIn("passage-lire", d.journal.regles)
        self.assertEqual(reprise(d), dict(action="verifier_passage_sans_retour", passage="passage-lire"))
        self.assertEqual(bilan(d), dict(mode="protege", reprise=reprise(d)))

    def test_sans_registre_ni_empreinte(self):
        self.reduire()
        self.s['evaluations'][0].pop('empreinte_ouverture', None)
        self.assertEqual(bilan(self.dossier())['mode'], 'protege')

    def test_pas_de_contournement_ponctuel(self):
        self.reduire()
        for secondes in (0, 240):
            with self.subTest(secondes=secondes):
                action = conseiller(self.dossier(), {}, budget=Budget(secondes), ponctuel=True)
                self.assertIn('sans_retour', action['action'])

    def test_pas_de_plan_sans_recu(self):
        self.reduire()
        couts = dict.fromkeys(self.plan["unites"], 120)
        action = planifier(self.plan, self.cat, Budget(240), couts, self.s, self.reg,
                           empreinte_confirmee=f.empreinte_document(self.plan))
        self.assertIn('sans_retour', action['action'])

    def test_avec_registre_et_remise_normale(self):
        d = self.dossier()
        self.assertTrue(d.journal.regles and d.journal.documented)
        self.assertNotEqual(bilan(d)['mode'], 'protege')
        self.assertEqual(conseiller(d, {}, budget=Budget(240), ponctuel=True)['action'], 'reponse_directe')

    def test_reperes_officiels_sans_texte_libre(self):
        self.essai(1, aide=True)
        for repere in (*ETAPES, 'utilité', 'mécanisme', 'NE_PAS_RECOPIER'):
            with self.subTest(repere=repere):
                self.s["seances"][-1].update(statut="interrompue", etape=repere)
                point = reprise(self.dossier())
                self.assertEqual(point['etape'], None if repere == 'NE_PAS_RECOPIER' else repere)
