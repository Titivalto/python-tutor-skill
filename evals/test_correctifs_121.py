"""Contrats de publication. Comparaison facultative de deux distributions locales de confiance."""

import argparse
from copy import deepcopy
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from replay_audit import Probe, ROOT
from ouverture_fictive import ouvrir, preparer_regle

TARGET = ROOT
FIXTURES = None


def index(rows, field="id"):
    return {r[field]: r for r in rows}


class Contrats121(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.probe = Probe(TARGET)
        cls.engine = cls.probe.verification.suivi.__globals__["Suivi"]
        cls.types = cls.probe.verification.suivi.__globals__["TYPES_PRATIQUES"]
        cls.originals = {
            k: json.loads(
                ((FIXTURES or TARGET) / "assets/templates" / f"{k}.exemple.json").read_text(encoding="utf-8")
            )
            for k in ("catalogue", "prive", "examen", "suivi", "ouvertures")
            if ((FIXTURES or TARGET) / "assets/templates" / f"{k}.exemple.json").is_file()
        }

    def setUp(self):
        self.docs = deepcopy(self.originals)
        self.s = self.docs["suivi"]
        self.cat = self.docs["catalogue"]
        self.ex = index(self.cat["exercices"])
        self.assessments = index(self.cat["evaluations"])
        self.t = index(self.s["tentatives"])
        self.rs = index(self.s["evaluations"])
        self.states = index(self.s["competences"], "competence_id")

    def journal(self):
        verification = self.probe.verification(self.cat)
        if "ouvertures" in self.docs:
            verification.registre(self.docs["ouvertures"])
        tracker = self.engine(verification, self.s, self.types)
        tracker.run()
        return tracker

    def catalogue(self):
        verification = self.probe.verification(self.cat)
        verification.catalogue_public()
        return verification.erreurs

    def conditions(self, a, b, low=90, high=96, count=2):
        r = self.rs["resultat-conditions"]
        self.t["tent-a"]["score"], self.t["tent-b"]["score"] = a, b
        r.update(score=(a + b) / 2, seuils_appliques=dict(fragile=low, acquise=high, preuves_min=count))
        ouvrir(self.docs, r["id"], dict(fragile=low, acquise=high, preuves_min=count))
        # Keep the upper cut-off equal in both records unless it is the subject of
        # the test. This isolates the individual lower cut-off and proof count.
        self.states["conditions"].update(
            score=min(a, b),
            statut="acquise" if min(a, b) >= high else "fragile",
            seuils_appliques=dict(fragile=80, acquise=high, preuves_min=2),
        )

    def eligible(self, tracker, skill, *ids):
        return [i for i in ids if tracker.admissible(self.t[i], skill)]

    def unclaimed(self, skill):
        self.states[skill].clear()
        self.states[skill].update(competence_id=skill, statut="non_acquise", preuves=[])
        self.s["rappels"] = [r for r in self.s["rappels"] if r["competence_id"] != skill]
        self.s["recommandations"] = [r for r in self.s["recommandations"] if r.get("competence_id") != skill]
        self.s["projets"] = []

    def export(self, kinds=("catalogue", "prive", "examen", "suivi"), transform=None):
        if "ouvertures" in self.docs and "suivi" in kinds:
            kinds = (*kinds, "ouvertures")
        with TemporaryDirectory() as work:
            args = [sys.executable, "-B", str(TARGET / "scripts/verifier_liens.py")]
            for k in kinds:
                path = Path(work) / f"{k}.json"
                body = json.dumps(self.docs[k], ensure_ascii=False)
                path.write_text(transform(k, body) if transform else body, encoding="utf-8")
                if k != "catalogue":
                    args.append("--" + k)
                args.append(str(path))
            if "prive" in kinds and "examen" in kinds:
                args.append("--diffusion")
            result = subprocess.run(
                args,
                capture_output=True,
                encoding="utf-8",
                timeout=20,
                env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            )
            return result.returncode, result.stderr

    def test_01_94_85_seuil_90_une_preuve(self):
        self.conditions(94, 85)
        j = self.journal()
        self.assertEqual(self.eligible(j, "conditions", "tent-a", "tent-b"), ["tent-a"])
        self.assertFalse(j.decisions["conditions"])
        self.unclaimed("conditions")
        self.assertEqual(self.export(), (0, ""))  # 89.5, one supported objective, no mastery

    def test_02_94_95_deux_preuves(self):
        self.conditions(94, 95)
        j = self.journal()
        self.assertEqual(self.eligible(j, "conditions", "tent-a", "tent-b"), ["tent-a", "tent-b"])
        self.assertTrue(j.decisions["conditions"])
        self.assertEqual(self.export(), (0, ""))

    def test_03_trois_exigees_deux_disponibles(self):
        self.conditions(94, 95, count=3)
        j = self.journal()
        self.assertFalse(j.decisions["conditions"])
        self.assertEqual(len(self.eligible(j, "conditions", "tent-a", "tent-b")), 2)
        self.assertEqual(self.export()[0], 1)

    def test_04_racine_seuil_94_verrouille_les_deux_branches(self):
        self.rs["resultat-valeurs"]["seuils_appliques"].update(fragile=94, acquise=97)
        ouvrir(self.docs, "resultat-valeurs", dict(fragile=94, acquise=97, preuves_min=2))
        j = self.journal()
        self.assertEqual(self.eligible(j, "valeurs", "tent-c", "tent-d"), ["tent-d"])
        self.assertFalse(any(j.decisions[k] for k in ["valeurs", "conditions", "collections"]))
        self.assertFalse(self.eligible(j, "conditions", "tent-a", "tent-b"))
        self.assertEqual(self.export()[0], 1)

    def test_05_general_80_epreuve_90(self):
        self.conditions(89, 90)
        j = self.journal()
        self.assertFalse(j.admissible(self.t["tent-a"], "conditions"))
        self.assertTrue(j.admissible(self.t["tent-b"], "conditions"))

    def test_06_egalite_au_seuil_incluse(self):
        self.conditions(90, 90)
        j = self.journal()
        self.assertEqual(self.eligible(j, "conditions", "tent-a", "tent-b"), ["tent-a", "tent-b"])
        self.assertEqual(self.export(), (0, ""))

    def test_07_aide_au_dessus_du_seuil_note_conservee(self):
        self.conditions(99, 95)
        self.t["tent-a"].update(autonome=False, indices_vus=[1])
        self.unclaimed("conditions")
        j = self.journal()
        self.assertEqual(self.eligible(j, "conditions", "tent-a", "tent-b"), ["tent-b"])
        self.assertFalse(j.decisions["conditions"])
        self.assertEqual(self.export(), (0, ""))  # grade 97

    def test_08_prerequis_acquis_pendant_le_passage(self):
        # The second copy starts after the prerequisite, but this sitting was open earlier.
        self.t["tent-a"]["debut"] = {"date": "2026-10-08T14:51:00+02:00", "ordre": 20}
        ouvrir(self.docs, "resultat-conditions")
        j = self.journal()
        self.assertFalse(self.eligible(j, "conditions", "tent-a", "tent-b"))
        self.assertFalse(j.decisions["conditions"])
        self.assertEqual(self.export()[0], 1)

    def test_seuil_competence_plus_exigeant(self):
        self.conditions(91, 95, low=85)
        self.states["conditions"]["seuils_appliques"] = dict(fragile=93, acquise=97, preuves_min=2)
        j = self.journal()
        self.assertEqual(self.eligible(j, "conditions", "tent-a", "tent-b"), ["tent-b"])
        self.assertFalse(j.decisions["conditions"])

    def test_seuil_haut_individuel_garde_fragile(self):
        self.conditions(94, 95, low=90, high=96)
        self.states["conditions"]["seuils_appliques"]["acquise"] = 90
        self.assertEqual(self.export(), (0, ""))
        self.states["conditions"]["statut"] = "acquise"
        j = self.journal()
        self.assertFalse(j.decisions["conditions"])
        self.assertEqual(self.export()[0], 1)

    def test_passages_distincts_ont_leurs_propres_seuils(self):
        self.conditions(93, 98, low=91, high=92)
        first = self.rs["resultat-conditions"]
        first["tentatives"], first["score"] = ["tent-a"], 93
        left = self.assessments["validation-conditions"]
        right = deepcopy(left)
        right.update(id="epreuve-distincte", exercices=["livraison"], bareme=[right["bareme"][1]])
        left["exercices"], left["bareme"] = ["acces-atelier"], [left["bareme"][0]]
        self.cat["evaluations"].append(right)
        if "regle_validation" in right:
            right["regle_validation"]["id"] = "regle-distincte"
        b = self.t["tent-b"]
        b.update(evaluation_id=right["id"], passage_id="passage-distinct")
        self.s["evaluations"].append(
            dict(
                first,
                id=b["passage_id"],
                evaluation_id=right["id"],
                ordre=45,
                score=98,
                tentatives=["tent-b"],
                seuils_appliques=dict(fragile=96, acquise=98, preuves_min=2),
            )
        )
        ouvrir(self.docs, "resultat-conditions", dict(fragile=91, acquise=92, preuves_min=2))
        ouvrir(self.docs, "passage-distinct", dict(fragile=96, acquise=98, preuves_min=2))
        self.states["conditions"]["statut"] = "acquise"
        j = self.journal()
        self.assertEqual(j.errors, [])
        self.assertTrue(j.decisions["conditions"])
        self.s["evaluations"][-1]["seuils_appliques"]["preuves_min"] = 3
        ouvrir(self.docs, "passage-distinct", dict(fragile=96, acquise=98, preuves_min=3))
        self.assertFalse(self.journal().decisions["conditions"])

    def test_note_incoherente_ne_debloque_aucune_suite(self):
        self.rs["resultat-valeurs"]["score"] = 100
        j = self.journal()
        self.assertFalse(any(j.decisions[k] for k in self.states))
        self.assertEqual(self.export()[0], 1)

    def test_trois_preuves_independantes_acceptees(self):
        self.conditions(96, 98, count=3)
        src = self.ex["livraison"]
        third = dict(
            deepcopy(src), id="terrain", contexte_id="terrain", consigne="Détermine si la piste est libre."
        )
        self.cat["exercices"].append(third)
        cls = self.probe.verification.suivi.__globals__["empreinte"]
        t = deepcopy(self.t["tent-b"])
        t.update(
            id="copie-terrain", exercice_id="terrain", score=100, ordre=47, date="2026-10-10T16:00:00+02:00"
        )
        t["debut"] = {"ordre": 46, "date": "2026-10-10T15:52:00+02:00"}
        t["attestation"]["empreinte_contenu"] = cls(third)
        self.s["tentatives"].append(t)
        ev = self.assessments["validation-conditions"]
        ev["exercices"].append("terrain")
        ev["bareme"].append({"exercice_id": "terrain", "points": 5})
        r = self.rs["resultat-conditions"]
        r.update(date=t["date"], ordre=48, score=98)
        r["tentatives"].append(t["id"])
        self.states["conditions"]["preuves"].append(t["id"])
        ouvrir(self.docs, "resultat-conditions")
        j = self.journal()
        self.assertEqual(j.errors, [])
        self.assertTrue(j.decisions["conditions"])

    def test_aucun_objectif_si_aide_et_score_insuffisant(self):
        self.conditions(99, 85)
        self.t["tent-a"].update(autonome=False, correction_vue=True)
        self.unclaimed("conditions")
        self.assertEqual(self.export()[0], 1)
        self.rs["resultat-conditions"]["competences_demontrees"] = []
        self.assertEqual(self.export(), (0, ""))

    def test_contexte_duplique_et_trois_preuves_demandees(self):
        self.conditions(97, 99, count=3)
        self.ex["livraison"]["contexte_id"] = self.ex["acces-atelier"]["contexte_id"]
        ouvrir(self.docs, "resultat-conditions")
        self.assertFalse(self.journal().decisions["conditions"])
        self.assertTrue(self.catalogue())

    def practice(self):
        t = deepcopy(self.t["tent-a"])
        for k in ("passage_id", "evaluation_id", "attestation"):
            t.pop(k)
        t.update(id="pratique-integree", exercice_id="liste-lecture", date="2026-10-19T23:40:00Z", ordre=82)
        t["debut"] = {"date": "2026-10-19T23:31:00Z", "ordre": 81}
        self.ex["liste-lecture"]["competences"].append("conditions")
        index(self.cat["competences"])["conditions"]["exercices"].append("liste-lecture")
        self.s["tentatives"].append(t)
        return t

    def revision(self, t, day):
        return dict(
            competence_id="conditions",
            date=day,
            resultat="autonome",
            origine="indirecte",
            tentative_id=t["id"],
        )

    def test_reactivation_indirecte_le_jour_local(self):
        t = self.practice()
        self.s["rappels"][0].update(date_base="2026-10-20", palier=1)
        self.s["revisions"].append(self.revision(t, "2026-10-20"))
        self.assertEqual(self.journal().errors, [])
        self.assertEqual(self.export(), (0, ""))

    def test_revision_ancienne_ne_justifie_pas_un_autre_jour(self):
        t = self.practice()
        self.s["revisions"] += [self.revision(t, d) for d in ("2026-10-20", "2026-10-21")]
        self.assertTrue(self.journal().errors)

    def test_revision_meme_jour_deux_origines_meme_essai(self):
        t = self.practice()
        r = self.revision(t, "2026-10-20")
        self.s["revisions"].extend([r, dict(r, origine="ciblee")])
        self.assertTrue(self.journal().errors)

    def test_revision_indirecte_exige_une_pratique_observee(self):
        t = self.practice()
        self.s["revisions"].append(self.revision(t, "2026-10-20"))
        t.pop("criteres_pratiques_respectes")
        self.assertTrue(self.journal().errors)

    def test_meme_synthese_deux_competences_etayees(self):
        t = self.practice()
        self.s["rappels"][0].update(date_base="2026-10-20", palier=1)
        self.s["revisions"].extend(
            [
                self.revision(t, "2026-10-20"),
                dict(self.revision(t, "2026-10-20"), competence_id="collections"),
            ]
        )
        self.assertEqual(self.journal().errors, [])

    def test_revision_sans_tentative_ciblee(self):
        self.s["revisions"].append(
            dict(competence_id="conditions", date="2026-10-15", resultat="autonome", origine="ciblee")
        )
        self.assertEqual(self.export()[0], 1)

    def test_revision_avant_validation_et_succes_aide(self):
        self.s["revisions"].append(self.revision(self.t["tent-a"], "2026-10-09"))
        self.assertTrue(self.journal().errors)
        self.s["revisions"].pop()
        t = self.practice()
        t.update(autonome=False, correction_vue=True)
        self.s["revisions"].append(self.revision(t, "2026-10-20"))
        self.assertTrue(self.journal().errors)

    def test_temps_actif_sans_temps_ecoule(self):
        t = self.t["tent-a"]
        t.pop("temps_ecoule_s")
        t["temps_actif_s"] = 7200
        self.assertEqual(self.export()[0], 1)
        t["temps_actif_s"] = 480
        self.assertEqual(self.export(), (0, ""))

    def test_duree_declaree_et_active_impossibles(self):
        self.t["tent-a"].update(temps_ecoule_s=7200, temps_actif_s=7100)
        self.assertEqual(self.export()[0], 1)

    def test_seance_temps_actif_excessif(self):
        session = self.s["seances"][0]
        session.update(fin="2026-10-12T14:01:00+02:00", temps_actif_s=61)
        self.assertEqual(self.export()[0], 1)
        session["temps_actif_s"] = 60
        self.assertEqual(self.export(), (0, ""))

    def test_meme_instant_autre_date_locale(self):
        self.rs["resultat-conditions"]["date"] = "2026-10-11T03:00:00+14:00"
        self.assertEqual(self.export(), (0, ""))
        self.s["fuseau_horaire"] = "Europe/Paris"
        self.assertEqual(self.journal().errors, [])

    def test_ordre_dans_la_meme_seconde(self):
        self.t["tent-a"]["debut"] = {"date": "2026-10-08T13:00:00Z", "ordre": 25}
        ouvrir(self.docs, "resultat-conditions")
        self.assertEqual(self.export(), (0, ""))
        self.t["tent-a"]["debut"]["ordre"] = 22
        j = self.journal()
        self.assertFalse(j.decisions["conditions"])
        self.assertEqual(self.export()[0], 1)

    def test_fraction_de_seconde_et_ecriture_utc_equivalente(self):
        t = self.t["tent-b"]
        r = self.rs["resultat-conditions"]
        t["date"] = "2026-10-10T13:00:00.123456789Z"
        r["date"] = "2026-10-10t15:00:00.1234567890+02:00"
        if "soumission_finale" in r:
            r["soumission_finale"]["date"] = t["date"]
        self.assertEqual(self.export(), (0, ""))
        r["date"] = "2026-10-10t13:00:00.123456788z"
        self.assertEqual(self.export()[0], 1)

    def dst(self, start, end, today, expected):
        self.s["fuseau_horaire"] = "Europe/Paris"
        self.s["arrete_le"] = today
        t = self.practice()
        t["debut"]["date"], t["date"] = expected[0] + "T12:00:00Z", expected[0] + "T12:09:00Z"
        self.s["revisions"].append(self.revision(t, expected[0]))
        self.s["seances"] = [dict(self.s["seances"][0], debut=start, fin=end, temps_actif_s=1200)]
        # One successful practice advances to the three-day interval in this clock-boundary fixture.
        self.s["intervalles_jours"] = [1, 3, 7, 15, 30]
        self.s["rappels"][0].update(mode="automatique", palier=1, date_base=expected[0])
        self.s["rappels"][0].pop("suspendu_jusqu_au")
        self.s["recommandations"][0].update(statut="proposee", echeance=expected[1])
        self.assertEqual(self.journal().errors, [])
        self.s["seances"][0]["temps_actif_s"] = 1201
        self.assertTrue(self.journal().errors)

    def test_heure_ete_intervalle_20_minutes_et_jours_civils(self):
        self.dst(
            "2027-03-28T01:50:00+01:00",
            "2027-03-28T03:10:00+02:00",
            "2027-03-29T22:30:00Z",
            ("2027-03-27", "2027-03-30"),
        )

    def test_heure_hiver_heure_repetee_et_jours_civils(self):
        self.dst(
            "2026-10-25T02:50:00+02:00",
            "2026-10-25T02:10:00+01:00",
            "2026-10-26T23:30:00Z",
            ("2026-10-24", "2026-10-27"),
        )

    def test_calendrier_iana_au_changement_dheure(self):
        t = self.practice()
        self.s["fuseau_horaire"] = "Europe/Paris"
        self.s["arrete_le"] = "2027-03-31T12:00:00Z"
        for stamp, day in (
            ("2026-10-24T22:30:00Z", "2026-10-25"),
            ("2026-10-25T22:30:00Z", "2026-10-25"),
            ("2027-03-27T22:30:00Z", "2027-03-27"),
            ("2027-03-28T22:30:00Z", "2027-03-29"),
        ):
            with self.subTest(stamp=stamp):
                t["date"] = stamp
                t["debut"]["date"] = (datetime.fromisoformat(stamp) - timedelta(minutes=9)).isoformat()
                self.s["revisions"] = [self.revision(t, day)]
                self.s["rappels"][0].update(date_base=day, palier=1)
                self.assertEqual(self.journal().errors, [])
                wrong = (datetime.fromisoformat(day) + timedelta(days=1)).date().isoformat()
                self.s["revisions"][0]["date"] = wrong
                self.assertTrue(self.journal().errors)

    def test_fuseau_inconnu_signale(self):
        self.s["fuseau_horaire"] = "Exemple/Inconnu"
        self.assertTrue(self.journal().errors)

    def test_palier_et_base_sans_nouvelle_pratique(self):
        recall = self.s["rappels"][0]
        recall.update(palier=1, date_base="2026-10-20")
        self.assertTrue(self.journal().errors)
        t = self.practice()
        self.s["revisions"].append(self.revision(t, "2026-10-20"))
        self.assertEqual(self.journal().errors, [])
        recall["palier"] = 2
        self.assertTrue(self.journal().errors)

    def numeric(self, literal):
        def replace(kind, body):
            return (
                body.replace('"points": 5', '"points": ' + literal)
                if kind in {"examen", "catalogue"}
                else body
            )

        return self.export(transform=replace)

    def test_poids_entiers_decimaux_et_exposants(self):
        for literal in ("5", "5.0", "5e0", "0.5e1", "50e-1", "5.00000000000000000000"):
            with self.subTest(literal=literal):
                self.assertEqual(self.numeric(literal), (0, ""))

    def test_poids_invalides_diagnostiques_par_le_schema(self):
        for literal in ('"5"', "true", "0", "-5", "5.25", "5.00000000000000000001"):
            with self.subTest(literal=literal):
                code, err = self.numeric(literal)
                self.assertEqual(code, 1)
                self.assertIn("contrainte de forme", err)

    def test_palier_entier_decimal_et_intervalle_exposant(self):
        self.s["rappels"][0].update(mode="automatique", palier=0.0)
        self.s["rappels"][0].pop("suspendu_jusqu_au")
        self.s["recommandations"][0].update(statut="proposee", echeance="2026-10-13")
        self.assertEqual(
            self.export(
                transform=lambda k, b: b.replace('"intervalles_jours": [3,', '"intervalles_jours": [3e0,')
            ),
            (0, ""),
        )

    def test_poids_inegaux_et_arrondi_demi_superieur(self):
        self.conditions(90, 90)
        self.t["tent-b"]["score"] = 90.02
        self.assessments["validation-conditions"]["bareme"][0]["points"] = 3
        self.assessments["validation-conditions"]["bareme"][1]["points"] = 1
        self.docs["examen"]["evaluation"] = deepcopy(self.assessments["validation-conditions"])
        self.rs["resultat-conditions"]["score"] = 90.01  # weighted 90.005
        ouvrir(self.docs, "resultat-conditions")
        self.assertEqual(self.export(), (0, ""))

    def test_cours_validation_hors_objectifs(self):
        self.cat["cours"][1]["validations"][0] = "total-a"
        self.assertTrue(self.catalogue())
        self.assertEqual(self.export(("catalogue",))[0], 1)

    def test_cours_validation_integree_couvre_plusieurs_objectifs(self):
        c = self.cat["cours"][1]
        c["competences"].append("valeurs")
        self.assertTrue(self.catalogue())
        c["validations"].append("total-a")
        self.assertEqual(self.catalogue(), [])

    def test_cycle_cache_par_prerequis_des_epreuves(self):
        for key in ("total-a", "total-b"):
            self.ex[key]["prerequis"] = ["conditions"]
        self.assertTrue(self.catalogue())
        self.assertEqual(self.export(("catalogue",))[0], 1)

    def test_autre_passage_realisable(self):
        # One blocked complete sitting does not invalidate a second accessible route.
        alt = deepcopy(self.assessments["validation-valeurs"])
        alt["id"] = "autre-parcours"
        if "regle_validation" in alt:
            alt["regle_validation"]["id"] = "regle-autre-parcours"
        self.cat["evaluations"].append(alt)
        old = self.assessments["validation-valeurs"]
        old["exercices"].append("acces-atelier")
        old["bareme"].append({"exercice_id": "acces-atelier", "points": 1})
        if "ouvertures" in self.docs:
            preparer_regle(self.docs, old)
        self.assertEqual(self.catalogue(), [])
        self.cat["evaluations"].remove(alt)
        self.assertTrue(self.catalogue())

    def test_soutenance_seule_ne_valide_pas_la_racine(self):
        self.assessments["validation-valeurs"]["mode"] = "soutenance"
        self.assertTrue(self.catalogue())

    def test_tache_commune_aux_objectifs_concurrents(self):
        # A core copied into both parallel branches can be new only once.
        original, clone = self.ex["acces-atelier"], self.ex["invites"]
        for field in ("consigne", "code_initial", "contraintes"):
            clone[field] = deepcopy(original[field])
        self.assertTrue(self.catalogue())
        # A fresh third context in one branch gives both a viable route.
        other = deepcopy(self.ex["itineraire"])
        other.update(
            id="itineraire-autre", contexte_id="autre-voyage", consigne="Planifier un itinéraire de retour."
        )
        self.cat["exercices"].append(other)
        index(self.cat["competences"])["collections"]["exercices"].append(other["id"])
        ev = self.assessments["validation-collections"]
        ev["exercices"].append(other["id"])
        ev["bareme"].append({"exercice_id": other["id"], "points": 1})
        self.assertEqual(self.catalogue(), [])

    def test_ordre_duplique_rejette_les_decisions(self):
        self.rs["resultat-valeurs"]["ordre"] = self.t["tent-d"]["ordre"]
        self.assertFalse(any(self.journal().decisions.values()))
        self.assertEqual(self.export()[0], 1)

    def test_lecture_des_observations_jsonl_unicode(self):
        sys.path.insert(0, str(TARGET / "evals"))
        try:
            import runpy

            read = runpy.run_path(str(TARGET / "evals/summarize_benchmark.py"))["read_rows"]
        finally:
            sys.path.pop(0)
        rows = [{"reponse": "Deux lignes\u2028dans la réponse."}, {"reponse": "Suite."}]
        with TemporaryDirectory() as work:
            path = Path(work) / "observations.jsonl"
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            self.assertEqual(read(path), rows)

    def test_bareme_prive_recopie_dans_critere_public(self):
        text = self.docs["prive"]["evaluations"][0]["criteres_prives"][0]
        ev = self.assessments["validation-conditions"]
        ev["criteres"].append("À connaître : " + text)
        self.docs["examen"]["evaluation"] = deepcopy(ev)
        self.assertEqual(self.export(("catalogue", "prive", "examen"))[0], 1)

    def test_critere_reserve_dans_un_autre_sujet(self):
        ev = self.assessments["validation-collections"]
        ev["outillage"] += " " + self.docs["prive"]["evaluations"][0]["criteres_prives"][0]
        self.assertEqual(self.export(("catalogue", "prive", "examen"))[0], 1)

    def test_criteres_publics_partages_autorises(self):
        criterion = "La clarté des noms est évaluée sur un point annoncé."
        for ev in self.cat["evaluations"]:
            ev["criteres"].append(criterion)
        self.docs["examen"]["evaluation"] = deepcopy(self.assessments["validation-conditions"])
        self.assertEqual(self.export(("catalogue", "prive", "examen")), (0, ""))

    def test_critere_court_reserve_et_retour_sans_valeur(self):
        text = "CAS OCRE"
        self.docs["prive"]["evaluations"][0]["criteres_prives"].append(text)
        self.assessments["validation-conditions"]["soumission"] = text
        self.docs["examen"]["evaluation"]["soumission"] = text
        code, err = self.export(("catalogue", "prive", "examen"))
        self.assertEqual(code, 1)
        self.assertNotIn(text, err)

    def test_critere_court_dans_une_phrase_autre_casse(self):
        self.docs["prive"]["evaluations"][0]["criteres_prives"].append("Cas Ocre")
        self.assessments["validation-conditions"]["soumission"] = "La réponse est CAS OCRE."
        self.docs["examen"]["evaluation"]["soumission"] = "La réponse est CAS OCRE."
        self.assertEqual(self.export(("catalogue", "prive", "examen"))[0], 1)


if __name__ == "__main__":
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument("--skill", type=Path, default=ROOT)
    options.add_argument("--fixtures", type=Path)
    args, rest = options.parse_known_args()
    TARGET = args.skill.resolve(strict=True)
    FIXTURES = args.fixtures.resolve(strict=True) if args.fixtures else None
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
