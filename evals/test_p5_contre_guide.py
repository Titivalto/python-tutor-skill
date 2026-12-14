"""Conflits relevés par le dernier auditeur. Dossiers entièrement synthétiques."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
sys.path.insert(0, str(f.ROOT / "evals"))
try:
    import ouverture_fictive
    from conseil import conseiller
    from contrats import empreinte, forme
    from migration import migrer_projet
    from moteur import Budget, ETAPES, Epreuve, planifier, prochaine_action
    from regles import empreinte_document
    from revisions import calendrier
    from verifier_liens import Verification
finally:
    del sys.path[:2]


class Remise(unittest.TestCase):
    def test_remise_avant_arret_ou_pause(self):
        for stop in ("pause", "arret"):
            for reste in (0, 60):
                with self.subTest(stop=stop, reste=reste):
                    e = Epreuve()
                    r = prochaine_action([], Budget(reste), 0, epreuve=e, acte="remise_finale", **{stop: True})
                    self.assertEqual(e.statut, "remise_finale")
                    self.assertEqual(r, "remise_recue_retour_differe")
                    self.assertEqual(e.traiter("remise_finale"), "cloturee")

    def test_incident_et_remise_sur_le_meme_tour(self):
        for pause in (False, True):
            with self.subTest(pause=pause):
                e = Epreuve()
                r = prochaine_action([], Budget(0), 0, epreuve=e, acte="remise_finale", incident=True, pause=pause)
                self.assertEqual((e.statut, e.incident), ("remise_finale", True))
                self.assertEqual(r, "remise_recue_retour_differe" if pause else "correction_apres_rectification")

    def test_une_pause_seule_ne_vaut_pas_remise(self):
        e = Epreuve()
        self.assertEqual(prochaine_action([], Budget(0), 0, epreuve=e, pause=True), "suspendre_sans_retour")
        self.assertEqual(e.traiter("indice"), "attendre_reprise")
        self.assertEqual(e.traiter("remise_finale"), "attendre_reprise")
        self.assertEqual(e.traiter("reprendre"), "reprendre_meme_regle")
        self.assertEqual(e.traiter("quitter"), "sortie_sans_validation")

    def test_aucune_reouverture_si_deja_cloturee(self):
        for decision in ("quitter", "remise_finale"):
            e = Epreuve()
            e.traiter(decision)
            r = prochaine_action([], Budget(0), 0, epreuve=e, arret=True, acte="remise_finale")
            self.assertEqual((r, e.statut), ("cloturee", decision))


class Nouveaute(f.Cas):
    def test_prefixe_non_attribue_ne_fait_sauter_aucune_etape(self):
        d = self.dossier()
        for k in range(len(ETAPES) + 1):
            with self.subTest(etapes=k):
                r = conseiller(d, {"lire": 100}, budget=Budget(500), nouveautes={"lire"},
                               etapes={"lire": ETAPES[:k]}, evaluation=True, delai_verifie=True)
                self.assertEqual(r["action"], "expliquer_depuis_probleme")

    def test_etapes_explicites_et_exception_diagnostique(self):
        d = self.dossier()
        params = dict(budget=Budget(500), nouveautes={"lire"}, etapes={"lire": ETAPES})
        for n, action in enumerate(("expliquer_depuis_probleme", "expliquer_depuis_utilite",
                                    "expliquer_depuis_mecanisme", "expliquer_depuis_exemple_resolu",
                                    "comprehension", "application", "variante_sans_production",
                                    "verifier_prerequis_et_regle")):
            r = conseiller(d, {"lire": 100}, etapes_nouvelles={"lire": ETAPES[:n]},
                           evaluation=True, delai_verifie=True, **params)
            self.assertEqual(r["action"], action)
        self.assertEqual(conseiller(d, {"lire": 100}, diagnostic=True, **params)["action"], "diagnostic")

    def choix(self, couts, **options):
        self.plan["empreinte_catalogue"] = empreinte_document(self.cat)
        return planifier(self.plan, self.cat, Budget(500), couts, self.s, self.reg,
                         empreinte_confirmee=empreinte_document(self.plan), nouveautes={"lire"}, **options)

    def test_planifier_revoit_le_prerequis_avant_ses_dependants(self):
        couts = dict.fromkeys(self.plan["unites"], 100)
        self.assertEqual(self.choix(couts)["unite"], "lire")

    def test_report_du_prerequis_ne_debloque_pas_le_dependant(self):
        self.assertIsNone(self.choix({"expliquer": 100}, deja_travaille={"lire"})["unite"])
        self.assertIsNone(self.choix({"lire": 800, "expliquer": 100})["unite"])


class Rappel(f.Cas):
    def rappel(self, meme):
        self.essai(1, revision="autonome")
        self.essai(2, meme=meme, revision="autonome")
        d = self.dossier()
        r = next(v for v in calendrier(d)["rappels"] if v["unite"] == "lire")
        return r, d.vue["global_parcours"]

    def test_meme_sujet_un_seul_palier_et_une_mesure(self):
        r, vue = self.rappel(1)
        self.assertEqual((r["palier"], r["base"]), (1, "2026-03-03"))
        self.assertEqual((vue["retention"]["numerateur"], vue["retention"]["denominateur"]), (1, 1))
        self.assertEqual(vue["revisions_non_mesurables"], 1)

    def test_deux_sujets_et_deux_jours_valides(self):
        r, vue = self.rappel(None)
        self.assertEqual(r["palier"], 2)
        self.assertEqual((vue["retention"]["numerateur"], vue["retention"]["denominateur"]), (2, 2))

    def test_refus_du_palier_fictif_a_l_import(self):
        self.rappel(1)
        self.s["rappels"] = [dict(competence_id="lire", mode="automatique", date_base="2026-03-04", palier=2)]
        with self.assertRaises(ValueError):
            self.dossier()


class Partage(f.Cas):
    def transfert(self, appel):
        def version(n):
            return dict(projet="atelier", version=str(n), complet=True, modules=dict(
                recette="from outils import fixer\nE=[0]\ndef init():\n    " + appel + "\ndef total():return E[0]",
                outils=f"def fixer(x): x[0]={n}"))
        r = migrer_projet(self.dossier(), version(2), version(3), autorise=True, liens={"lire": ["recette.total"]})
        u = r["unites"]["lire"]
        self.assertEqual(len(u["preuves_historiques"]), 2)
        return u["preuves_conservees"]

    def test_appel_par_alias_local(self):
        self.assertFalse(self.transfert("f=fixer\n    f(E)"))

    def test_transmission_nommee_et_indirecte(self):
        for s in ("f=fixer\n    f(x=E)", "f=fixer\n    z=E\n    f(z)", "[fixer][0](E)"):
            with self.subTest(appel=s):
                self.assertFalse(self.transfert(s))

    def test_alias_inutilise(self):
        self.assertEqual(len(self.transfert("f=fixer")), 2)


class AncienContrat(unittest.TestCase):
    # Valeurs calculées avec la copie officielle V1.2.2 sur le catalogue 2.2.0.
    doublon = "f3aa3cb3c16e6a5d13b86fc6804540414a131fa15cdad886bb56b8ea954d0b28"
    retour = "e4fc5c05741db88c2da7e77b7a7120c6806d2476e9e1e3aa7d75792982b0ad07"

    def historique(self, h, **valeurs):
        def lire(n):
            return json.loads((f.ROOT / "assets/templates" / (n + ".exemple.json")).read_text("utf8"))
        d = {k: lire(k) for k in ("catalogue", "examen", "ouvertures", "suivi")}
        ex = next(e for e in d["catalogue"]["exercices"] if e["id"] == "total-a")
        ex.update(valeurs)
        self.assertNotEqual(empreinte(ex), h)
        t = next(v for v in d["suivi"]["tentatives"] if v["exercice_id"] == ex["id"])
        t["attestation"]["empreinte_contenu"] = h
        ouverture_fictive.ouvrir(d, t["passage_id"])
        for k, objet in d.items():
            self.assertFalse(forme(k, objet))
        return d

    def verifier(self, d):
        v = Verification(d["catalogue"])
        v.catalogue_public()
        v.examen(d["examen"])
        v.registre(d["ouvertures"])
        v.suivi(d["suivi"])
        return v.erreurs

    def test_contraintes_historiques_distinctes_avant_normalisation(self):
        d = self.historique(self.doublon, contraintes=["Sans tri", " Sans tri "])
        self.assertFalse(self.verifier(d))

    def test_retour_chariot_historique(self):
        d = self.historique(self.retour, code_initial="total=0\rtotal+=1")
        self.assertFalse(self.verifier(d))

    def test_empreinte_fausse_toujours_refusee(self):
        d = self.historique("f" * 64, contraintes=["Sans tri", " Sans tri "])
        self.assertTrue(self.verifier(d))

    def test_commande_affiche_empreinte_du_contrat(self):
        d = self.historique(self.doublon, contraintes=["Sans tri", " Sans tri "])
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "exemple.json"
            p.write_text(json.dumps(d["catalogue"]), encoding="utf8")
            cmd = [sys.executable, "-B", str(f.ROOT / "scripts/verifier_liens.py"), str(p), "--empreintes"]
            r = subprocess.run(cmd, capture_output=True, encoding="utf8", check=True)
            self.assertIn("total-a " + self.doublon, r.stdout.splitlines())


class CasVoisins(f.Cas):
    def test_sortie_definitive_demandee_avec_arret(self):
        for incident in (False, True):
            with self.subTest(incident=incident):
                e = Epreuve()
                r = prochaine_action([], Budget(0), 0, epreuve=e, acte="quitter", arret=True, incident=incident)
                self.assertEqual((r, e.statut, e.incident), ("sortie_sans_validation", "quitter", incident))

    def test_transmission_par_import_local_ou_capture(self):
        for s in ("from outils import fixer as f\n    f(E)",
                  "match fixer:\n        case f: f(E)", "f, = [fixer]\n    f(E)"):
            with self.subTest(appel=s):
                self.assertFalse(Partage.transfert(self, s))

    def test_reactivation_explicitement_non_inedite_ou_non_verifiee(self):
        for champ in ("inedit", "contexte_verifie", "autonomie_annoncee"):
            with self.subTest(champ=champ):
                c = f.Cas()
                c.setUp()
                t = c.essai(1, revision="autonome")
                t["attestation"][champ] = False
                d = c.dossier()
                r = next(v for v in calendrier(d)["rappels"] if v["unite"] == "lire")
                self.assertEqual(r["palier"], 0)
                self.assertEqual(d.vue["global_parcours"]["retention"]["numerateur"], 0)

    def test_faisabilite_applique_la_convention_des_anciens_contrats(self):
        cat = json.loads((f.ROOT / "assets/templates/catalogue.exemple.json").read_text("utf8"))
        ex = {e["id"]: e for e in cat["exercices"]}
        a, b = ex["total-a"], ex["total-b"]
        a.update(contraintes=["Sans tri"])
        b.update(consigne=a["consigne"], code_initial=a["code_initial"], contraintes=["Sans tri", " Sans tri "])
        self.assertEqual(empreinte(a), empreinte(b))
        v = Verification(cat)
        v.catalogue_public()
        self.assertFalse(v.erreurs)

    def test_reprise_ambigue_si_visite_interrompue_masquee(self):
        from bilans import reprise
        self.essai(1)
        self.s["seances"][-1]["statut"] = "interrompue"
        self.s["seances"].append(dict(id="court", mode="cible", objectif="Lire une condition",
                                      statut="terminee", debut="2026-03-03T09:56:00Z", fin="2026-03-03T09:59:00Z",
                                      tentatives=[], abordees=["lire"], prochaine_action="Varier"))
        d = self.dossier()
        self.assertEqual(reprise(d)["action"], "point_ambigu")
        self.assertEqual(conseiller(d, {"lire": 100}, budget=Budget(500))["action"], "point_ambigu")


    def test_anciens_rappels_sur_la_copie_initiale_exclus(self):
        # Contre-exemple de l'ancien test de rétention, avec ses données d'origine.
        from copy import deepcopy
        for n, aide in enumerate((False, True), 2):
            t = deepcopy(self.s["tentatives"][0])
            for cle in ("attestation", "evaluation_id", "passage_id"):
                t.pop(cle)
            jour = f"2026-03-0{n}"
            t.update(id=f"rappel-{n}", debut=dict(date=jour+"T11:01:00Z", ordre=10*n),
                     date=jour+"T11:02:00Z", ordre=10*n+1, autonome=not aide,
                     indices_vus=[1] if aide else [])
            self.s["tentatives"].append(t)
            self.s["revisions"].append(dict(competence_id="lire", date=jour, tentative_id=t["id"],
                                            resultat="aidee" if aide else "autonome", origine="ciblee"))
        self.s["revisions"].append(dict(competence_id="lire", date="2026-03-05", resultat="echec", origine="ciblee"))
        vue = self.dossier().vue["global_parcours"]
        self.assertEqual(vue["autonomie"]["numerateur"], 5)
        self.assertEqual(vue["retention"], dict(numerateur=0, denominateur=0, pourcentage=None))
        self.assertEqual(vue["revisions_non_mesurables"], 3)
        self.assertEqual(vue["maitrise"]["numerateur"], 1)
        self.s["tentatives"][-1]["rappel_immediat"] = True
        self.assertEqual(self.dossier().vue["global_parcours"]["retention"]["denominateur"], 0)
        self.s["revisions"].append(deepcopy(self.s["revisions"][0]))
        with self.assertRaises(ValueError):
            self.dossier()


    def test_revision_ciblee_sans_attestation_formelle(self):
        for aide in (False, True):
            with self.subTest(aide=aide):
                c = f.Cas()
                c.setUp()
                t = c.essai(1, revision="aidee" if aide else "autonome", aide=aide, origine="ciblee")
                t.pop("attestation")
                d = c.dossier()
                r = next(v for v in calendrier(d)["rappels"] if v["unite"] == "lire")
                self.assertEqual(r["palier"], 0 if aide else 1)
                m = d.vue["global_parcours"]
                self.assertEqual(m["retention"]["numerateur"], 0 if aide else 1)
                self.assertEqual(m["retention"]["denominateur"], 1)
                self.assertEqual(m["maitrise"]["numerateur"], 1)

    def test_variation_sur_le_meme_contexte_reste_une_pratique(self):
        self.essai(1, revision="autonome")
        self.essai(2, revision="autonome")
        self.cat["exercices"][-1]["contexte_id"] = self.cat["exercices"][-2]["contexte_id"]
        d = self.dossier()
        r = next(v for v in calendrier(d)["rappels"] if v["unite"] == "lire")
        self.assertEqual(r["palier"], 1)
        self.assertEqual(d.vue["global_parcours"]["retention"]["denominateur"], 1)


    def test_bilan_personnel_ponctuel_sans_ouverture(self):
        d = self.dossier()
        avant = empreinte_document(self.s)
        a = conseiller(d, {}, ponctuel=True)
        self.assertEqual(a["action"], "reponse_directe")
        self.assertEqual(empreinte_document(self.s), avant)
        self.assertEqual(d.vue["global_parcours"]["maitrise"]["numerateur"], 1)

    def test_renommer_epreuve_en_carnet_ne_permet_pas_de_corriger(self):
        d = self.dossier()
        e = Epreuve()
        a = conseiller(d, {}, ponctuel=True, protection=e, budget=Budget(200))
        self.assertEqual(a["action"], "attendre_sans_jugement")
        e.traiter("pause")
        a = conseiller(d, {}, ponctuel=True, protection=e, budget=Budget(200))
        self.assertEqual(a["action"], "attendre_reprise")


    def test_entrainement_sans_identifiant_de_contexte(self):
        t = self.essai(1, revision="autonome", origine="ciblee")
        t.pop("attestation")
        ex = self.cat["exercices"][-1]
        ex["usage"] = "entrainement"
        ex["tests_publics"] = [dict(id="total", description="Un lot avec remise.", assertion_python="assert total == 8")]
        ex.pop("contexte_id")
        d = self.dossier()
        r = next(v for v in calendrier(d)["rappels"] if v["unite"] == "lire")
        self.assertEqual(r["palier"], 0)
        self.assertIsNone(d.vue["global_parcours"]["retention"]["pourcentage"])


if __name__ == "__main__":
    unittest.main()
