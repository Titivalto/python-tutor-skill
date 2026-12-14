"""T06, T09 et T14. Entre la règle remise et la décision sur une capacité."""
from copy import deepcopy
import json
from itertools import combinations, product
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "assets/templates/capacites"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from contrats import forme
    from verifier_liens import Verification, parcours_commun, preuves_possibles
    from regles import (TACHES, empreinte_document, empreinte_ouverture,
                        sujet_public, type_admis)
    from parcours import progression, proposer
finally:
    sys.path.pop(0)


def exemple(kind, folder=DEMO):
    return json.loads((folder / f"{kind}.exemple.json").read_text(encoding="utf-8"))


class Cibles(unittest.TestCase):
    def setUp(self):
        self.cat = exemple("catalogue")
        self.reg = exemple("ouvertures")
        self.s = exemple("suivi")
        self.c = self.cat["competences"][0]
        self.ev = self.cat["evaluations"][0]
        self.rule = self.ev["regle_validation"]
        self.t = self.s["tentatives"][0]

    def verifier(self):
        v = Verification(self.cat)
        v.catalogue_public()
        v.registre(self.reg)
        return v.suivi(self.s)

    def test_comprendre_et_predire_sans_programmer(self):
        for kind in ("catalogue", "examen", "ouvertures", "suivi"):
            self.assertFalse(forme(kind, exemple(kind)))
        j = self.verifier()
        self.assertEqual(j.errors, [])
        self.assertEqual({k for k in j.decisions if j.decisions[k]}, {"lire", "predire"})
        self.assertEqual(j.states["predire"]["statut"], "fragile")
        self.assertNotIn("produire", j.states)

    def test_aucun_qcm_ne_suffit(self):
        for cap in TACHES:
            self.assertFalse(type_admis({"type": "qcm"}, {"cible": {"capacite": cap}}, set()))
        self.assertFalse(type_admis({"type": "prediction"}, {"cible": {"capacite": "ecriture"}}, set()))

    def test_tache_incompatible_avec_ecriture(self):
        for e in self.cat["exercices"][-2:]:
            e["type"] = "lecture"
        self.assertTrue(any("sans tâche pratique" in e for e in self.verifier().errors))

    def test_ancien_schema_ne_recoit_pas_de_cible(self):
        old = exemple("catalogue", DEMO.parent)
        old["competences"][0]["cible"] = self.c["cible"]
        self.assertTrue(forme("catalogue", old))
        old = exemple("examen", DEMO.parent)
        old["evaluation"]["regle_validation"]["cibles"] = self.rule["cibles"]
        self.assertTrue(forme("examen", old))
        old = exemple("suivi", DEMO.parent)
        old["seances"][0]["abordees"] = ["conditions"]
        self.assertTrue(forme("suivi", old))

    def test_natif_impose_les_cibles(self):
        del self.rule["cibles"]
        self.assertTrue(forme("catalogue", self.cat))
        ev = exemple("examen")
        del ev["evaluation"]["regle_validation"]["cibles"]
        self.assertTrue(forme("examen", ev))

    def test_renommage_de_capacite_ne_transfere_pas_la_preuve(self):
        self.c["cible"]["capacite"] = "ecriture"
        j = self.verifier()
        self.assertFalse(j.decisions["lire"])
        self.assertTrue(any("cibles de la règle" in e for e in j.errors))

    def test_double_modification_sans_recu_emetteur_echoue(self):
        for d in (self.c["cible"], self.rule["cibles"]["lire"]):
            d["portee"] = "projet.autre"
        j = self.verifier()
        self.assertFalse(j.decisions["lire"])
        self.assertTrue(any("contradiction avec l'ouverture" in e for e in j.errors))

    def test_cle_semantique_dupliquee(self):
        self.cat["competences"][2]["cible"] = self.c["cible"]
        self.assertTrue(any("Unité répétée" in e for e in self.verifier().errors))

    def test_meme_tentative_deux_decisions(self):
        state = self.s["competences"][0]
        state["validations_anterieures"] = [
            dict(preuves=state["preuves"], statut=state["statut"], score=state["score"],
                 seuils_appliques=self.s["seuils"])]
        self.assertTrue(any("réutilisée" in e for e in self.verifier().errors))

    def test_inedited_annoncee_et_observee(self):
        for champ in ("inedit", "autonomie_annoncee", "contexte_verifie", "criteres_observes"):
            avant = deepcopy(self.t["attestation"])
            self.t["attestation"][champ] = ["Un autre critère"] if champ == "criteres_observes" else False
            self.assertFalse(self.verifier().decisions["lire"], champ)
            self.t["attestation"] = avant

    def test_hausse_du_nombre_public_requise_des_le_catalogue(self):
        self.rule["seuils"]["preuves_min"] = 3
        self.assertTrue(any("irréalisable" in e for e in self.verifier().errors))

    def test_abaissement_des_minima_interdit(self):
        for champ, score in (("fragile", 79), ("acquise", 89)):
            self.rule["seuils"][champ] = score
            self.assertTrue(any("minima" in e for e in self.verifier().errors))
            self.rule["seuils"][champ] = score + 1

    def test_appariement_contextes_concurrents(self):
        paires = {("a", "m", 3), ("a", "n", 3), ("a", "o", 3), ("b", "m", 3), ("c", "m", 3)}
        self.assertFalse(preuves_possibles(paires))
        self.assertTrue(preuves_possibles(paires | {("c", "n", 3)}))
        self.assertFalse(preuves_possibles(paires | {("c", "n", 4)}))

    def test_abordee_inconnue_rejetee(self):
        self.s["seances"][0]["abordees"].append("autre")
        self.assertTrue(any("lien inconnu" in e for e in self.verifier().errors))

    def test_preuve_comptabilisee_seulement_apres_validation_complete(self):
        self.t.update(autonome=False, indices_vus=[1])
        j = self.verifier()
        self.assertFalse(j.decisions["lire"])
        self.assertFalse(j.decisions["predire"])
        self.assertIn("passage-lire", j.documented)


    def test_synthese_deux_capacites_avec_observations_distinctes(self):
        co = self.cat["competences"][2]
        ev = self.cat["evaluations"][1]
        rule = ev["regle_validation"]
        ev["mode"] = "synthese"
        ev["competences"].append("expliquer")
        rule["cibles"]["expliquer"] = co["cible"]
        rule["criteres_pratiques"]["expliquer"] = co["criteres_pratiques"]
        exs = {x["id"]: x for x in self.cat["exercices"]}
        for cle in ev["exercices"]:
            exs[cle]["type"] = "synthese"
            exs[cle]["competences"].append("expliquer")
            co["exercices"].append(cle)
        op = self.reg["passages"][1]
        op["empreinte_sujet"] = empreinte_document(sujet_public(self.cat, ev, exs))
        r = self.s["evaluations"][1]
        r["empreinte_ouverture"] = empreinte_ouverture(self.reg, op)
        r["competences_demontrees"].append("expliquer")
        self.s["competences"].append(dict(self.s["competences"][1], competence_id="expliquer"))
        # Les critères de prédiction seuls ne peuvent pas justifier l’explication.
        for typ, doc in (("catalogue", self.cat), ("suivi", self.s), ("ouvertures", self.reg)):
            self.assertFalse(forme(typ, doc))
        self.assertFalse(self.verifier().decisions["expliquer"])
        for t in self.s["tentatives"][2:]:
            t["attestation"]["criteres_observes"].extend(co["criteres_pratiques"])
        plan = proposer(self.cat, "demo", ["soutenance"])
        vue = progression(plan, self.cat, self.s, self.reg, empreinte_confirmee=empreinte_document(plan))
        self.assertEqual(vue["unites"]["expliquer"]["etat"], "fragile")
        self.assertEqual(vue["global_parcours"]["autonomie"]["denominateur"], 4)
        self.assertEqual(vue["global_parcours"]["validation"]["numerateur"], 3)
        co["criteres_pratiques"][0] = rule["criteres_pratiques"]["predire"][0].upper() + "  "
        self.assertTrue(any("indistincts" in e for e in self.verifier().errors))

    def test_trois_preuves_imposees_par_competence(self):
        limites = dict(self.rule["seuils"], preuves_min=3)
        self.rule["seuils_par_competence"] = {"lire": limites}
        self.assertTrue(any("irréalisable" in e for e in self.verifier().errors))
        ex = deepcopy(self.cat["exercices"][0])
        ex.update(id="copie", contexte_id="autre")
        self.cat["exercices"].append(ex)
        self.c["exercices"].append("copie")
        self.ev["exercices"].append("copie")
        self.ev["bareme"].append(dict(exercice_id="copie", points=10))
        self.assertTrue(any("irréalisable" in e for e in self.verifier().errors))
        ex["consigne"] = "Interprète les opérations du devis de trois magazines."
        ex["code_initial"] = "total = 3 * 7 - 2"
        ex["contexte_id"] = "tarif"
        self.assertTrue(any("irréalisable" in e for e in self.verifier().errors))
        ex["contexte_id"] = "devis"
        v = Verification(self.cat)
        v.catalogue_public()
        self.assertFalse(v.erreurs)

    def test_appariement_compare_a_une_enumeration_exhaustive(self):
        cases = list(product("abc", "xyz"))
        for masque in range(1 << len(cases)):
            liens = [case for i, case in enumerate(cases) if masque & (1 << i)]
            for seuil in (2, 3):
                possible = any(len({x for x, y in choix}) == len({y for x, y in choix}) == seuil
                               for choix in combinations(liens, seuil))
                self.assertEqual(preuves_possibles({(a, b, seuil) for a, b in liens}), possible)

    def test_trop_de_combinaisons_ne_valide_rien(self):
        options = {(c, frozenset({("lire", 2)})) for c in ("a", "b")}
        passages = [(set(), {"exemple": options, "autre": options})]
        self.assertIsNone(parcours_commun(passages, {"lire"}, limite=1))
        self.assertTrue(parcours_commun(passages, {"lire"}, limite=100))

    def test_deux_rappels_immediats_ne_valident_pas(self):
        for t in self.s["tentatives"][:2]:
            t["rappel_immediat"] = True
        self.assertFalse(self.verifier().decisions["lire"])

    def test_type_de_tache_pour_chaque_capacite(self):
        exemples = dict(comprehension="lecture", explication="justification", prediction="prediction",
                        modification="modification", ecriture="fonction", debogage="debogage",
                        architecture="logigramme", optimisation="optimisation")
        self.assertEqual(exemples.keys(), TACHES.keys())
        for capacite, exercice in exemples.items():
            self.assertTrue(type_admis({"type": exercice}, {"cible": {"capacite": capacite}}, set()))


    def test_projection_3_controle_aussi_les_pieces_reservees(self):
        # Déclarer avant toute tentative une épreuve fictive d’écriture à partir du matériel public.
        cat, prive = (exemple(k, DEMO.parent) for k in ("catalogue", "prive"))
        cat["schema_version"] = prive["schema_version"] = "3.0.0"
        cibles = {}
        for c in cat["competences"]:
            c["cible"] = dict(notion_id=c["id"], capacite="ecriture", portee="python")
            cibles[c["id"]] = c["cible"]
        for ev in cat["evaluations"]:
            ev["regle_validation"]["cibles"] = {k: cibles[k] for k in ev["competences"]}
        exs = {e["id"]: e for e in cat["exercices"]}
        sujet = sujet_public(cat, cat["evaluations"][0], exs)
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            fichiers = [d / (k + ".json") for k in ("catalogue", "prive", "examen")]
            for doc, chemin in zip((cat, prive, sujet), fichiers, strict=True):
                chemin.write_text(json.dumps(doc), encoding="utf-8")
            cmd = [sys.executable, "-B", str(ROOT / "scripts/verifier_liens.py"), str(fichiers[0]),
                   "--prive", str(fichiers[1]), "--examen", str(fichiers[2]), "--diffusion"]
            r = subprocess.run(cmd, capture_output=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            # Une fuite reste interdite même si la projection correspond au catalogue.
            sujet["exercices"][0]["consigne"] = prive["exercices"][0]["correction"]["solution_reference"]
            fichiers[0].write_text(json.dumps(cat), encoding="utf-8")
            fichiers[2].write_text(json.dumps(sujet), encoding="utf-8")
            r = subprocess.run(cmd, capture_output=True, timeout=30)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn(b"projection", r.stderr)
