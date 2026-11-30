"""Régressions de publication sur les sujets, passages, séances et dossiers élèves fictifs."""

from copy import deepcopy
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from ouverture_fictive import ouvrir
from replay_audit import Probe, ROOT
from test_exercices import failures

sys.path.insert(0, str(ROOT / "scripts"))
try:
    from regles import empreinte_document, empreinte_ouverture, sujet_public
    from suivi import Suivi
    from verifier_liens import TYPES_PRATIQUES, Verification
finally:
    sys.path.pop(0)


def voir(rows, key, value):
    return next(x for x in rows if x[key] == value)


class Stabilisation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exemples = Probe(ROOT).examples

    def setUp(self):
        self.d = deepcopy(self.exemples)
        self.s = self.d["suivi"]
        self.cat = self.d["catalogue"]
        self.reg = self.d["ouvertures"]
        self.r = voir(self.s["evaluations"], "id", "resultat-valeurs")
        self.ev = voir(self.cat["evaluations"], "id", "validation-valeurs")
        self.copies = [voir(self.s["tentatives"], "id", k) for k in self.r["tentatives"]]
        self.e = {x["id"]: x for x in self.cat["exercices"]}

    def passage(self):
        return voir(self.reg["passages"], "passage_id", self.r["id"])

    def journal(self):
        v = Verification(self.cat)
        v.catalogue_public()
        v.reserve(self.d["prive"])
        v.examen(self.d["examen"])
        if "ouvertures" in self.d:
            v.registre(self.reg)
        s = Suivi(v, self.s, TYPES_PRATIQUES)
        s.run()
        return s

    def commande(self, kinds=None):
        with TemporaryDirectory() as directory:
            args = [sys.executable, "-B", str(ROOT / "scripts/verifier_liens.py")]
            for k in kinds or ("catalogue", "prive", "examen", "ouvertures", "suivi"):
                if k not in self.d:
                    continue
                path = Path(directory) / (k + ".json")
                path.write_text(json.dumps(self.d[k], ensure_ascii=False), encoding="utf-8")
                if k != "catalogue":
                    args.append("--" + k)
                args.append(str(path))
            if "--examen" in args and "--prive" in args:
                args.append("--diffusion")
            p = subprocess.run(
                args,
                capture_output=True,
                encoding="utf-8",
                timeout=20,
                env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            )
            return p.returncode, p.stderr

    def verrouille(self):
        s = self.journal()
        self.assertFalse(
            any(s.decisions[k] for k in ("valeurs", "conditions", "collections")), s.errors
        )
        return s

    def annoncer(self, low=94, high=98, n=3):
        self.d["examen"] = sujet_public(self.cat, self.ev, self.e)
        ouvrir(self.d, self.r["id"], dict(fragile=low, acquise=high, preuves_min=n))

    def test_sujet_trois_a_94_releve_deux_a_80(self):
        self.annoncer()
        tracker = self.verrouille()
        self.assertIn(self.r["id"], tracker.documented)
        self.assertEqual(self.r["score"], 93.5)
        self.assertEqual(
            [x["score"] for x in self.copies if tracker.admissible(x, "valeurs")], [95]
        )
        code, err = self.commande()
        self.assertEqual(code, 1)
        self.assertIn("contradiction entre les seuils du sujet", err)
        self.assertIn("note 93.5 %, valeurs : 1 copie", err)

    def test_contradiction_bloque_meme_deux_copies_excellentes(self):
        self.annoncer(90, 91, 2)
        tracker = self.verrouille()
        self.assertTrue(all(tracker.admissible(t, "valeurs") for t in self.copies))

    def test_regle_concordante_attribue_les_acquis(self):
        self.annoncer(90, 91, 2)
        self.r["seuils_appliques"] = dict(fragile=90, acquise=91, preuves_min=2)
        self.assertEqual(self.commande(), (0, ""))
        self.assertTrue(all(self.journal().decisions.values()))

    def test_registre_absent_ou_sans_ce_passage(self):
        self.reg["passages"].remove(self.passage())
        self.verrouille()
        del self.d["ouvertures"]
        self.assertEqual(self.commande()[0], 1)
        self.verrouille()

    def test_changement_apres_ouverture_meme_version(self):
        self.annoncer()
        self.ev["regle_validation"]["seuils"].update(fragile=80, acquise=90, preuves_min=2)
        self.d["examen"] = sujet_public(self.cat, self.ev, self.e)
        self.assertFalse(self.verrouille().admissible(self.copies[1], "valeurs"))
        self.assertIn("contradiction avec l'ouverture", self.commande()[1])

    def test_ancienne_version_et_ancien_recu_du_meme_sujet(self):
        ancien = self.r["empreinte_ouverture"]
        self.ev["regle_validation"]["version"] = "1.1.0"
        self.annoncer(80, 90, 2)
        self.assertNotEqual(ancien, self.r["empreinte_ouverture"])
        self.r["empreinte_ouverture"] = ancien
        self.verrouille()

    def test_recu_autre_passage_meme_evaluation(self):
        old = deepcopy(self.passage())
        old["passage_id"] = "autre-passage"
        self.reg["passages"].append(old)
        self.r["empreinte_ouverture"] = empreinte_ouverture(self.reg, old)
        self.verrouille()

    def test_registre_autre_apprenant_et_autre_catalogue(self):
        self.reg["apprenant_id"] = "autre-apprenant"
        self.verrouille()
        self.reg["apprenant_id"] = self.s["apprenant_id"]
        self.reg["catalogue_version"] = "1.2.1"
        self.verrouille()
        self.assertEqual(self.commande()[0], 1)

    def test_registre_duplique(self):
        self.reg["passages"].append(deepcopy(self.passage()))
        self.verrouille()

    def test_concordance_inconnue_ou_texte_contradictoire(self):
        for status in ("non_verifiee", "contradictoire"):
            with self.subTest(status=status):
                self.passage()["concordance_sujet"] = status
                self.r["empreinte_ouverture"] = empreinte_ouverture(self.reg, self.passage())
                self.verrouille()

    def test_modification_des_criteres_apres_ouverture(self):
        self.ev["regle_validation"]["criteres_pratiques"]["valeurs"].append("Justifier les unités.")
        self.verrouille()

    def test_critere_omis_malgre_attestation_globale(self):
        self.copies[0]["attestation"]["criteres_observes"].pop()
        self.assertTrue(self.copies[0]["criteres_pratiques_respectes"])
        self.assertFalse(self.verrouille().admissible(self.copies[0], "valeurs"))

    def test_retrait_du_prerequis_integre(self):
        ev = voir(self.cat["evaluations"], "id", "validation-conditions")
        ev["regle_validation"]["prerequis"] = []
        self.assertIn("prérequis du sujet absents", self.commande()[1])
        self.assertFalse(self.journal().decisions["conditions"])

    def test_prerequis_valide_apres_ouverture_avant_les_copies(self):
        ouvrir(
            self.d, "resultat-conditions", debut={"date": "2026-10-08T14:00:00+02:00", "ordre": 19}
        )
        tracker = self.journal()
        self.assertTrue(tracker.decisions["valeurs"])
        self.assertFalse(tracker.decisions["conditions"])

    def test_regle_apres_debut_meme_instant(self):
        o = self.passage()
        o["ordre"] += 1
        self.r["empreinte_ouverture"] = empreinte_ouverture(self.reg, o)
        self.verrouille()

    def test_criteres_aide_et_rappel_par_copie(self):
        self.ev["regle_validation"]["autonomie"]["rappel_differe"] = "chaque_preuve"
        self.annoncer(80, 90, 2)
        self.copies[0]["rappel_immediat"] = True
        self.copies[1].update(autonome=False, indices_vus=[1])
        t = self.verrouille()
        self.assertIn(self.r["id"], t.documented)
        self.assertFalse(any(t.admissible(x, "valeurs") for x in self.copies))

    def test_changement_texte_public_ou_ordre_apres_ouverture(self):
        self.ev["criteres"].append("Nouveau règlement.")
        self.verrouille()
        self.ev["criteres"].pop()
        self.ev["exercices"].reverse()
        self.verrouille()

    def test_ancienne_enveloppe_ne_peut_delivrer_une_maitrise(self):
        for d in self.d.values():
            d["schema_version"] = "2.1.0"
        del self.d["ouvertures"]
        for e in self.cat["evaluations"]:
            e.pop("regle_validation", None)
        self.d["examen"]["evaluation"].pop("regle_validation", None)
        for r in self.s["evaluations"]:
            r.pop("empreinte_ouverture")
            r.pop("soumission_finale")
        for t in self.s["tentatives"]:
            t.get("attestation", {}).pop("criteres_observes", None)
        self.verrouille()
        self.assertIn("ouverture indépendante manquante", self.commande()[1])

    def mixte(self):
        ev = self.ev
        ev["mode"] = "synthese"
        ev["exercices"].insert(0, "valeur-panier")
        ev["bareme"].insert(0, {"exercice_id": "valeur-panier", "points": 2})
        self.d["examen"] = sujet_public(self.cat, ev, self.e)

    def test_synthese_mixte_projettee(self):
        self.mixte()
        self.assertEqual(self.commande(("catalogue", "prive", "examen")), (0, ""))

    def test_entrainement_pas_une_preuve_autonome(self):
        self.mixte()
        t = deepcopy(self.copies[0])
        t.update(id="copie-panier", exercice_id="valeur-panier", ordre=15, score=100)
        t["debut"] = {"ordre": 14, "date": t["date"]}
        t.pop("attestation")
        t.pop("temps_actif_s")
        t.pop("temps_ecoule_s")
        self.s["tentatives"].append(t)
        self.r["tentatives"].append(t["id"])
        self.r["score"] = 94.58  # (92*5 + 95*5 + 100*2)/12
        ouvrir(self.d, self.r["id"])
        tracker = self.journal()
        self.assertEqual(tracker.errors, [])
        self.assertFalse(tracker.admissible(t, "valeurs"))

    def test_mauvais_usage_renvoie_un_diagnostic_metier(self):
        self.mixte()
        self.ev["mode"] = "validation"
        code, err = self.commande(("catalogue",))
        self.assertEqual(code, 1)
        self.assertIn("exercice d'entraînement dans une épreuve", err)

    def pratique(self):
        t = deepcopy(self.copies[0])
        for k in ("evaluation_id", "passage_id", "attestation"):
            t.pop(k)
        t.update(
            id="pratique-fraiche",
            exercice_id="borne-mesures",
            score=100,
            date="2026-10-20T14:10:00+02:00",
            ordre=82,
            debut={"date": "2026-10-20T14:00:00+02:00", "ordre": 81},
        )
        self.s["tentatives"].append(t)
        self.s["revisions"].append(
            dict(
                competence_id="conditions",
                date="2026-10-20",
                resultat="autonome",
                origine="ciblee",
                tentative_id=t["id"],
            )
        )
        recall = self.s["rappels"][0]
        recall["mode"] = "automatique"
        recall.pop("suspendu_jusqu_au", None)
        rec = self.s["recommandations"][0]
        rec.update(statut="proposee", echeance="2026-10-13")
        return recall, rec

    def test_revision_13_20_27_et_historique(self):
        recall, rec = self.pratique()
        self.assertEqual(self.commande()[0], 1)
        self.s["recommandations"].append(dict(rec, id="historique", statut="reportee"))
        recall.update(date_base="2026-10-20", palier=1)
        rec["echeance"] = "2026-10-27"
        self.assertEqual(self.commande(), (0, ""))

    def test_observations_contradictoires_ne_peuvent_masquer_la_revision(self):
        recall, rec = self.pratique()
        recall.update(date_base="2026-10-20", palier=0)
        rec["echeance"] = "2026-10-23"
        vrai = self.s["revisions"][-1]
        self.s["revisions"].append(dict(vrai, resultat="aidee"))
        for _ in range(2):
            code, diagnostic = self.commande()
            self.assertEqual(code, 1)
            self.assertIn("résultats de révision contradictoires", diagnostic)
            self.s["revisions"].reverse()

    def test_suspension_et_desactivation_conservent_nouvelle_base(self):
        recall, rec = self.pratique()
        rec["statut"] = "reportee"
        for mode in ("desactive", "suspendu"):
            recall.update(mode=mode, date_base="2026-10-10", palier=0)
            if mode == "suspendu":
                recall["suspendu_jusqu_au"] = "2026-11-02"
            self.assertTrue(self.journal().errors)
            recall.update(date_base="2026-10-20", palier=1)
            self.assertEqual(self.journal().errors, [])
            rec["statut"] = "proposee"
            self.assertTrue(self.journal().errors)
            rec["statut"] = "reportee"

    def test_utilisation_significative_sans_augmentation_du_palier(self):
        rec, action = self.pratique()
        self.s["revisions"].pop()
        self.s["competences"][1]["derniere_utilisation"] = "2026-10-20"
        self.assertTrue(self.journal().errors)
        rec["date_base"] = "2026-10-20"
        action["echeance"] = "2026-10-23"
        self.assertEqual(self.journal().errors, [])

    def seance(self, statut="soumise"):
        session = dict(
            id="seance-valeurs",
            mode="cible",
            objectif="Bilan",
            statut="interrompue",
            debut=self.copies[0]["debut"]["date"],
            fin="2026-10-08T15:10:00+02:00",
            evaluation_id=self.ev["id"],
            passage_id=self.r["id"],
            statut_evaluation=statut,
            tentatives=self.r["tentatives"][:],
            prochaine_action="Reprendre la séance.",
        )
        self.s["seances"].append(session)
        return session

    def test_temps_actifs_disjoints(self):
        sess = self.seance()
        for seconds, ok in ((0, False), (479, False), (480, True)):
            with self.subTest(seconds=seconds):
                sess["temps_actif_s"] = seconds
                self.assertEqual(not self.journal().errors, ok)

    def test_temps_chevauchants_et_mesure_inconnue(self):
        from suivi import temps_minimal

        def t(a, b, s):
            d = lambda m: f"2026-10-03T08:{m:02}:00Z"
            return {"debut": {"date": d(a)}, "date": d(b), "temps_actif_s": s}

        self.assertEqual(temps_minimal([t(0, 8, 480), t(4, 12, 480)], "temps_actif_s"), 720)
        self.assertEqual(temps_minimal([t(0, 8, 240), t(4, 12, 240)], "temps_actif_s"), 240)
        sess = self.seance()
        self.assertEqual(self.journal().errors, [])
        self.assertNotIn("temps_actif_s", sess)

    def test_soumise_avant_interruption_corrigee_plus_tard(self):
        self.seance()
        self.r["date"] = "2026-10-08T15:40:00+02:00"
        self.assertEqual(self.commande(), (0, ""))

    def test_epreuve_abandonnee_avec_resultat_final_bloque(self):
        self.seance("abandonnee")
        self.assertIn("incompatible avec la remise", self.commande()[1])
        self.verrouille()

    def test_etat_interrompu_avant_reprise(self):
        sess = self.seance("interrompue")
        sess.update(tentatives=[self.copies[0]["id"]], fin="2026-10-07T15:10:00+02:00")
        self.assertEqual(self.journal().errors, [])
        sess["fin"] = "2026-10-08T15:10:00+02:00"
        self.verrouille()

    def test_mode_generique_et_vraie_fuite(self):
        crit = self.d["prive"]["evaluations"][0]["criteres_prives"]
        crit.append("Validation")
        self.assertEqual(self.commande(), (0, ""))
        ev = self.d["examen"]["evaluation"]
        ev["soumission"] += " Le mot à répondre est Validation."
        cat_ev = voir(self.cat["evaluations"], "id", ev["id"])
        cat_ev["soumission"] = ev["soumission"]
        self.assertIn("Contenu réservé", self.commande(("catalogue", "prive", "examen"))[1])

    def test_ordre_exact_du_dossier_eleve(self):
        self.d["examen"]["exercices"].reverse()
        self.assertIn("ordre des exercices", self.commande()[1])

    def test_mutations_valeurs_identiques_et_premiere_gare(self):
        variants = {
            "total-a": "def total(prix, quantite):\n import math\n return math.prod(set((prix, quantite)))",
            "valeur-panier": "def panier(a,b): return sum(set((a,b)))",
            "liste-lecture": "def depart(gares): return min(gares) if isinstance(gares,list) and gares else None",
        }
        for k, code in variants.items():
            with self.subTest(k=k):
                row = voir(self.d["prive"]["exercices"], "exercice_id", k)
                self.assertTrue(failures(code, row["tests_prives"]))
                corr = row["correction"]
                for source in (corr["solution_reference"], *corr["alternatives_valides"]):
                    self.assertEqual(failures(source, row["tests_prives"]), [])

    def test_deux_definitions_incompatibles_de_meme_version(self):
        autre = voir(self.cat["evaluations"], "id", "validation-conditions")
        autre["regle_validation"]["id"] = self.ev["regle_validation"]["id"]
        self.assertIn("une même version de règle a deux définitions", self.commande()[1])
        self.verrouille()

    def test_version_du_releve_differente_du_catalogue(self):
        self.s["catalogue_version"] = "1.2.1"
        self.assertIn("catalogue_version incompatible", self.commande()[1])
        self.verrouille()

    def test_champs_natifs_dans_une_enveloppe_ancienne(self):
        self.cat["schema_version"] = "2.1.0"
        self.assertEqual(self.commande(("catalogue",))[0], 1)

    def test_note_sans_ouverture_ni_revendication(self):
        del self.d["ouvertures"]
        for r in self.s["evaluations"]:
            r["competences_demontrees"] = []
        self.s["competences"] = [
            dict(competence_id=c["competence_id"], statut="non_acquise", preuves=[])
            for c in self.s["competences"]
        ]
        for k in ("rappels", "recommandations", "projets", "revisions"):
            self.s[k] = []
        # An isolated root result has no dependent sitting whose prerequisite needs evidence.
        self.s["evaluations"] = [self.r]
        self.s["tentatives"] = self.copies
        self.assertEqual(self.commande(), (0, ""))
        self.assertEqual(self.r["score"], 93.5)
        self.verrouille()

    def test_brouillon_posterieur_a_soumission(self):
        t = deepcopy(self.copies[-1])
        t.update(
            id="brouillon-apres",
            remise="brouillon",
            resultat="en_cours",
            date="2026-10-08T15:15:00+02:00",
            ordre=28,
            debut={"date": "2026-10-08T15:05:00+02:00", "ordre": 27},
        )
        t.pop("attestation")
        t.pop("score")
        self.s["tentatives"].append(t)
        self.verrouille()
        self.assertIn("postérieur à la remise finale", self.commande()[1])

    def test_minima_de_competence_figes_avec_le_sujet(self):
        self.ev["regle_validation"]["seuils_par_competence"] = {
            "valeurs": {"fragile": 94, "acquise": 98, "preuves_min": 3}
        }
        self.annoncer(80, 90, 2)
        tracker = self.verrouille()
        self.assertEqual([x["score"] for x in self.copies if tracker.admissible(x, "valeurs")], [95])
        self.assertEqual(self.r["score"], 93.5)
        self.ev["regle_validation"]["seuils_par_competence"].clear()
        self.assertFalse(self.verrouille().admissible(self.copies[1], "valeurs"))

    def test_minimum_particulier_ne_peut_abaisser_la_regle_commune(self):
        self.ev["regle_validation"]["seuils_par_competence"] = {
            "valeurs": {"fragile": 79, "acquise": 96, "preuves_min": 3}
        }
        code, diagnostic = self.commande(("catalogue",))
        self.assertEqual(code, 1)
        self.assertIn("seuils particuliers incompatibles", diagnostic)

    def test_autonomie_obligatoire_dans_la_regle(self):
        self.ev["regle_validation"]["autonomie"]["sans_aide"] = False
        code, diagnostic = self.commande(("catalogue",))
        self.assertEqual(code, 1)
        self.assertIn("contrainte de forme", diagnostic)

    def test_empreinte_numerique_exacte(self):
        self.assertEqual(
            empreinte_document({"poids": 5}), empreinte_document({"poids": Decimal("0.05e2")})
        )
        self.assertNotEqual(
            empreinte_document({"poids": 5}),
            empreinte_document({"poids": Decimal("5.0000000000000000000000001")}),
        )
