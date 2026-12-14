"""Registre, protection avant remise, délai de réactivation et intégrité des indicateurs."""
from copy import deepcopy
import sys
import unittest

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from bilans import bilan, evolution, reprise
    from conseil import conseiller
    from contrats import empreinte, forme
    from moteur import Budget, ETAPES, planifier
    from parcours import Pieces, progression
    from personnalisation import tendances
    from profil import migrer
    from regles import empreinte_document
    from revisions import calendrier
finally:
    sys.path.pop(0)


class Preuves(f.Cas):
    def test_premiere_delivrance_sans_tentative(self):
        for r in self.reg["passages"]:
            r["ordre"] += 1
        for t in self.s["tentatives"]:
            t["debut"]["ordre"] += 1
            t["ordre"] += 1
        for i, r in enumerate(self.s["evaluations"]):
            r["ordre"] += 1
            r["soumission_finale"]["ordre"] += 1
            self.ouverture(i)
        self.dossier()
        self.reg["passages"].append(dict(self.reg["passages"][0], passage_id="ancien",
                                        date="2026-02-28T17:02:00Z", ordre=1))
        with self.assertRaises(ValueError):
            self.dossier()

    def test_recu_sans_resultat_lie_au_sujet(self):
        for champ in ("evaluation_id", "regle_id", "empreinte_sujet", "regle_version"):
            with self.subTest(champ=champ), self.assertRaises(ValueError):
                o = dict(self.reg["passages"][0], passage_id="nouveau",
                         date="2026-03-08T10:01:00Z", ordre=45)
                o[champ] = {"empreinte_sujet": "0"*64, "regle_version": "4.0.0"}.get(champ, "absent")
                self.reg["passages"] = self.reg["passages"][:2] + [o]
                self.dossier()

    def test_aide_entre_copie_et_remise_globale(self):
        # Placer un nouveau brouillon aux ordres 6 et 7, après l'essai 1 et pendant le 2.
        self.s["tentatives"][1]["ordre"] = 8
        self.s["evaluations"][0]["soumission_finale"]["ordre"] = 9
        self.s["evaluations"][0]["ordre"] = 10
        x = dict(id="autre", exercice_id="reliure", exercice_version="1.0.0",
                 debut=dict(date="2026-03-01T10:05:01Z", ordre=6), date="2026-03-01T10:06:00Z",
                 ordre=7, remise="brouillon", resultat="en_cours", autonome=False, indices_vus=[],
                 correction_vue=False)
        self.s["tentatives"].append(x)
        self.assertEqual(self.dossier().vue["unites"]["lire"]["etat"], "maitrise")
        x["correction_vue"] = True
        with self.assertRaises(ValueError):
            self.dossier()
        x.update(debut=dict(date="2026-03-06T10:05:01Z", ordre=36),
                 date="2026-03-06T10:06:00Z", ordre=37)
        self.assertEqual(self.dossier().vue["unites"]["lire"]["etat"], "maitrise")

    def test_assistance_consignee_seulement_dans_la_revision(self):
        self.s["tentatives"][1]["ordre"] = 8
        self.s["evaluations"][0]["soumission_finale"]["ordre"] = 9
        self.s["evaluations"][0]["ordre"] = 10
        x = dict(id="autre", exercice_id="reliure", exercice_version="1.0.0",
                 debut=dict(date="2026-03-01T10:05:01Z", ordre=6), date="2026-03-01T10:06:00Z",
                 ordre=7, remise="finale", resultat="reussite", autonome=False, indices_vus=[],
                 correction_vue=False, rappel_immediat=True)
        self.s["tentatives"].append(x)
        r = dict(competence_id="lire", tentative_id=x["id"], date="2026-03-01",
                 origine="indirecte", resultat="aidee")
        self.s["revisions"].append(r)
        for soutien in ({}, {"aide": "methode"}):
            r.update(soutien)
            with self.subTest(soutien=soutien), self.assertRaises(ValueError):
                self.dossier()
        x.update(debut=dict(date="2026-03-06T10:05:01Z", ordre=36),
                 date="2026-03-06T10:06:00Z", ordre=37)
        r.update(date="2026-03-06")
        self.assertEqual(self.dossier().vue["unites"]["lire"]["etat"], "maitrise")

    def test_fins_de_ligne_ne_creent_pas_un_contenu(self):
        ex = self.cat["exercices"][0]
        codes = [dict(ex, code_initial=sep.join(["total = 3", "print(total)"]))
                 for sep in ("\r", "\r\n", "\n")]
        self.assertEqual(len(set(map(empreinte, codes))), 1)

    def test_identifiant_termine_par_un_saut_de_ligne(self):
        for doc, items, champ in [(self.cat, "exercices", "contexte_id"), (self.reg, "passages", "passage_id"),
                                  (self.s, "tentatives", "id")]:
            with self.subTest(champ=champ):
                doc[items][0][champ] += "\n"
                self.assertTrue(forme(doc["type"], doc))

    def test_empreinte_independante_detecte_retrait_omis(self):
        self.retrait()
        sceau = empreinte_document([self.cat, self.s, self.reg])
        args = dict(empreinte_confirmee=empreinte_document(self.plan), empreinte_dossier=sceau)
        original = Pieces(self.plan, self.cat, self.s, self.reg, **args)
        self.reg.pop("rectificatifs")
        self.assertTrue(original.journal.ecartees)
        with self.assertRaises(ValueError):
            progression(self.plan, self.cat, self.s, self.reg, **args)

    def test_protection_des_la_delivrance(self):
        self.pause_epreuve()
        self.s["seances"].clear()
        self.s["arrete_le"] = self.reg["passages"][1]["date"]
        d = self.dossier()
        self.assertEqual(bilan(d)["mode"], "protege")
        self.assertNotIn("unite", conseiller(d, {"predire": 100}, budget=Budget(400)))
        p = planifier(self.plan, self.cat, Budget(400), {"predire": 100}, self.s, self.reg,
                      empreinte_confirmee=empreinte_document(self.plan))
        self.assertIn("sans_retour", p["action"])
        self.s["arrete_le"] = "2026-03-01T10:10:59Z"
        self.assertEqual(bilan(self.dossier())["mode"], "court")

    def test_abandon_anterieur_ou_chevauchant(self):
        self.pause_epreuve()
        s = self.s["seances"][-1]
        s["fin"] = "2026-03-01T10:25:00Z"
        abandon = dict(s, id="sortie", statut="terminee", statut_evaluation="abandonnee",
                       debut="2026-03-01T10:12:00Z", fin="2026-03-01T10:13:00Z")
        self.s["seances"] = [s, abandon]
        self.assertEqual(reprise(self.dossier())["action"], "verifier_passage_sans_retour")
        self.s["seances"] = [abandon]
        self.assertEqual(bilan(self.dossier())["mode"], "court")
        abandon.update(debut="2026-03-01T10:09:00Z", fin="2026-03-01T10:10:00Z")
        self.assertEqual(bilan(self.dossier())["mode"], "protege")

    def test_prerequis_a_la_date_du_recu_avant_premier_essai(self):
        self.pause_epreuve()
        self.reg["passages"][1].update(date="2026-03-01T10:06:00Z", ordre=6)
        self.assertEqual(reprise(self.dossier())["action"], "verifier_passage_sans_retour")

    def test_copie_non_soumise_ne_modifie_ni_diagnostic_ni_export(self):
        copie = self.s["tentatives"][2]
        self.pause_epreuve()
        self.s["seances"] = []
        avant = self.dossier().vue
        self.s["tentatives"].append(copie)
        for resultat, score in [("reussite", 100), ("echec", 5)]:
            copie.update(resultat=resultat, score=score)
            self.assertEqual(avant, self.dossier().vue)
            with self.assertRaises(ValueError):
                migrer(self.s, self.cat, self.reg)

    def test_score_declare_pendant_epreuve_sans_copie(self):
        self.pause_epreuve()
        self.s.update(arrete_le="2026-03-01T10:16:00Z", seances=[], rappels=[],
                      revisions=[], projets=[], recommandations=[])
        self.s["evaluations"].append(dict(id="passage-predire", evaluation_id="validation-predire",
            date="2026-03-01T10:15:00Z", ordre=15, score_declare=40, tentatives=[],
            competences_demontrees=[], observations=[], statut_preuve="insuffisante", remise_finale=False))
        self.assertEqual(bilan(self.dossier())["mode"], "protege")
        with self.assertRaises(ValueError):
            migrer(self.s, self.cat, self.reg)

    def test_resultat_sans_registre_sans_revendication(self):
        self.pause_epreuve()
        self.s["competences"].clear()
        self.s["evaluations"][0]["competences_demontrees"].clear()
        self.s["seances"] = [dict(self.s["seances"][1], debut="2026-03-01T10:01:00Z",
                                   fin="2026-03-01T10:08:00Z", statut_evaluation="soumise",
                                   evaluation_id="validation-lire", passage_id="passage-lire",
                                   tentatives=["essai-reliure", "essai-tarif"])]
        self.reg = None
        self.assertEqual(reprise(self.dossier())["action"], "verifier_passage_sans_retour")

    def test_criteres_en_contradiction_meme_hors_revision(self):
        t = self.essai(1)
        t["attestation"].pop("criteres_observes")
        self.dossier()
        t["points_observes"][0]["constat"] = "ecart"
        with self.assertRaises(ValueError):
            self.dossier()

    def test_requalification_par_changement_de_seuil(self):
        avant = self.instantane()
        self.s["competences"][0].update(statut="fragile", seuils_appliques=dict(
            fragile=80, acquise=95, preuves_min=2))
        self.assertEqual(evolution(avant, self.dossier())["motif"], "regle_modifiee")


class Retention(f.Cas):
    def test_revision_chevauchant_minuit(self):
        t = self.essai(1, revision="autonome", jour="2026-03-02")
        t["debut"]["date"], t["date"] = "2026-03-01T22:59:00Z", "2026-03-01T23:01:00Z"
        self.s["seances"][-1].update(debut="2026-03-01T22:59:00Z", fin="2026-03-01T23:02:00Z")
        rappel = next(x for x in calendrier(self.dossier())["rappels"] if x["unite"] == "lire")
        self.assertEqual((rappel["base"], rappel["palier"]), ("2026-03-01", 0))
        self.s["rappels"] = [dict(competence_id="lire", mode="automatique", date_base=rappel["base"],
                                   palier=rappel["palier"])]
        self.dossier()
        self.s["rappels"][0].update(palier=1, date_base="2026-03-02")
        with self.assertRaises(ValueError):
            self.dossier()

    def test_ancienne_aide_meme_contenu_hors_retenue(self):
        t = self.essai(1, aide=True, revision="aidee", soutien="syntaxe")
        self.essai(2, meme=1, revision="autonome")
        for marque in [False, True]:
            t.update(indices_vus=[] if marque else [1], correction_vue=marque)
            d = self.dossier()
            r = next(x for x in calendrier(d)["rappels"] if x["unite"] == "lire")
            self.assertEqual(r["palier"], 0)
            self.assertEqual(d.vue["global_parcours"]["retention"]["numerateur"], 0)
            self.assertEqual(d.vue["global_parcours"]["autonomie"]["numerateur"], 4)

    def test_relecture_apres_aide_sans_indice_numerote(self):
        t = self.essai(1, aide=True, revision="aidee", soutien="methode")
        t.update(indices_vus=[], correction_vue=False)
        self.essai(2, meme=1, revision="autonome")
        d = self.dossier()
        r = next(x for x in calendrier(d)["rappels"] if x["unite"] == "lire")
        self.assertEqual(r["palier"], 0)
        self.assertEqual(d.vue["global_parcours"]["retention"]["numerateur"], 0)
        self.assertEqual(d.vue["global_parcours"]["autonomie"]["numerateur"], 4)

    def test_echec_meme_avec_aide(self):
        self.essai(1, revision="autonome")
        self.essai(2, revision="aidee", reussi=False, aide=True, soutien="syntaxe", score=0)
        d = self.dossier()
        r = next(x for x in calendrier(d)["rappels"] if x["unite"] == "lire")
        self.assertTrue(r["reprise_ciblee"])
        self.assertEqual(r["palier"], 0)

    def test_echec_recent_prioritaire_sans_urgence(self):
        self.essai(1, reussi=False, revision="echec")
        self.s["arrete_le"] = "2026-03-03T11:00:00Z"
        d = self.dossier()
        for energie in (1, 5):
            a = conseiller(d, {"lire": 100, "predire": 100}, budget=Budget(400), energie=energie)
            self.assertEqual((a["unite"], a["action"]), ("lire", "rappel_cible"))

    def test_nouvelle_notation_dans_une_notion_connue(self):
        d = self.dossier()
        regle = dict(nouveautes={"lire"}, budget=Budget(500), evaluation=True, delai_verifie=True)
        for n, action in [(0, "expliquer_depuis_probleme"), (4, "comprehension"),
                          (5, "application"), (7, "verifier_prerequis_et_regle")]:
            a = conseiller(d, {"lire": 100}, etapes_nouvelles={"lire": ETAPES[:n]}, **regle)
            self.assertEqual(a["action"], action)

    def test_report_sans_cout_ni_rappel_indirect(self):
        rep = conseiller(self.dossier(), dict(expliquer=120), budget=Budget(700), integration_s=dict(lire=30),
                         etapes=dict(expliquer=ETAPES), delai_verifie=False)
        self.assertEqual(rep["action"], "differer")
        self.assertIsNone(rep.get("revision"))
        self.assertIsNone(rep.get("cout_estime_s"))
        self.assertEqual(self.s["revisions"], [])

    def test_calibration_sans_recul_local(self):
        for i in range(1, 4):
            t = self.essai(i, estimation=5, jour="2026-03-01")
            date = "2026-03-01T%d:" % (10+i)
            t["debut"]["date"], t["date"] = date+"00:00Z", date+"02:00Z"
            self.s["seances"][-1].update(debut=date+"00:00Z", fin=date+"03:00Z")
        g = tendances(self.dossier(), dict(confiance=True))["groupes"][0]
        self.assertIsNone(g["calibration"])
