"""Valide la forme et les invariants observables des exports Python Tutor (contrat 2)."""

import argparse
from collections import defaultdict
from decimal import Decimal
from graphlib import CycleError, TopologicalSorter
from itertools import product
import json
from pathlib import Path
import sys

from contrats import MODES_PREUVE, confidentialite, empreinte, forme, fuites_examen, prerequis_exercice
from regles import VERSION, empreinte_document, empreinte_ouverture, erreurs_regle, sujet_public
from suivi import Suivi


TYPES_PRATIQUES = {
    "a_trous", "modification", "fonction", "probleme", "debogage",
    "optimisation", "synthese",
}


def deux_preuves(paires):
    return len({c for c, _ in paires}) >= 2 and len({x for _, x in paires}) >= 2


def parcours_commun(passages, competences):
    """Explore competing first exposures only when reused content has different roles."""
    roles = defaultdict(set)
    for _, exercices in passages:
        for contenu, options in exercices.items():
            roles[contenu].update(options)
    ambigus = {c for c, options in roles.items() if len(options) > 1}
    if not ambigus:
        return True

    pile = [(frozenset(), frozenset())]
    visites = set()
    while pile:
        vus, preuves = pile.pop()
        if (vus, preuves) in visites:
            continue
        visites.add((vus, preuves))
        paires = defaultdict(set)
        for objectif, contenu, contexte in preuves:
            paires[objectif].add((contenu, contexte))
        acquis = {k for k, p in paires.items() if deux_preuves(p)}
        if competences <= acquis:
            return True
        choix = []
        for requis, exercices in passages:
            frais = sorted(exercices.keys() - vus)
            if not frais or not requis <= acquis:
                continue
            # A previously attempted core can still earn marks but no fresh proof.
            if not any(objectifs for c in frais for _, objectifs in exercices[c]):
                continue
            if ambigus.isdisjoint(frais):
                choix = [(exercices, frais)]
                break
            choix.append((exercices, frais))
        for exercices, frais in choix:
            for selection in product(*(exercices[c] for c in frais)):
                ajouts = {(k, c, contexte) for c, (contexte, objectifs) in zip(frais, selection)
                          for k in objectifs}
                if ajouts:
                    pile.append((vus.union(frais), preuves.union(ajouts)))
    return False


class Verification:
    def __init__(self, catalogue):
        self.catalogue = catalogue
        self.erreurs = []
        self.prive = None
        self.registre_ouvertures = None
        self.ouvertures = {}
        self.sujets_invalides = set()
        self.index = {
            section: self.indexer(catalogue[section], "id", section)
            for section in ("competences", "cours", "exercices", "evaluations", "projets")
        }

    def indexer(self, lignes, cle, contexte):
        index = {}
        for ligne in lignes:
            identifiant = ligne[cle]
            if identifiant in index:
                self.erreurs.append(f"{contexte} : identifiant répété {identifiant}")
            index[identifiant] = ligne
        return index

    def lien(self, identifiant, index, contexte):
        if identifiant not in index:
            self.erreurs.append(f"{contexte} : lien inconnu {identifiant}")
        return index.get(identifiant)

    def liens(self, identifiants, section, contexte):
        return [self.lien(i, self.index[section], contexte) for i in identifiants]

    def catalogue_public(self):
        if self.catalogue["type"] != "catalogue":
            self.erreurs.append("Le fichier principal doit être de type catalogue.")
        competences = self.index["competences"]
        dependances = {i: c["prerequis"] for i, c in competences.items()}
        try:
            tuple(TopologicalSorter(dependances).static_order())
        except CycleError as exc:
            self.erreurs.append("Cycle de prérequis : " + " → ".join(exc.args[1]))
        suites = {i: set() for i in competences}
        for identifiant, competence in competences.items():
            for parent in competence["prerequis"]:
                if self.lien(parent, competences, identifiant) is not None:
                    suites[parent].add(identifiant)
            self.liens(competence["exercices"], "exercices", identifiant)
        exercices_par_competence = {i: set() for i in competences}
        for exercice in self.index["exercices"].values():
            identifiant = exercice["id"]
            self.liens(exercice["competences"], "competences", identifiant)
            self.liens(exercice["prerequis"], "competences", identifiant)
            for competence in exercice["competences"]:
                if competence in exercices_par_competence:
                    exercices_par_competence[competence].add(identifiant)
            if set(exercice["prerequis"]) & set(exercice["competences"]):
                self.erreurs.append(f"{identifiant} : objectif déclaré comme son propre prérequis")
            self.indexer(exercice.get("tests_publics", []), "id", identifiant)
        for identifiant, competence in competences.items():
            if set(competence["suites"]) != suites[identifiant]:
                self.erreurs.append(f"{identifiant} : suites incohérentes avec les prérequis")
            if set(competence["exercices"]) != exercices_par_competence[identifiant]:
                self.erreurs.append(f"{identifiant} : liste d'exercices incohérente")

        objectifs_formels = defaultdict(set)
        for ev in self.index["evaluations"].values():
            if ev["mode"] in MODES_PREUVE:
                for key in ev["exercices"]:
                    objectifs_formels[key].update(ev["competences"])
        for cours in self.index["cours"].values():
            self.liens(cours["competences"], "competences", cours["id"])
            self.liens(cours["prerequis"], "competences", cours["id"])
            for champ in ("exercices_generaux", "application_projet", "approfondissement", "validations"):
                exercices = self.liens(cours[champ], "exercices", cours["id"])
                entrainement = champ != "validations"
                objectifs_mesures = set()
                for exercice in filter(None, exercices):
                    if (exercice["usage"] == "entrainement") != entrainement:
                        self.erreurs.append(f"{cours['id']} : usage invalide dans {champ}")
                    if not entrainement:
                        communs = set(cours["competences"]).intersection(
                            exercice["competences"], objectifs_formels[exercice["id"]])
                        if exercice["type"] not in TYPES_PRATIQUES:
                            communs.clear()
                        objectifs_mesures.update(communs)
                        if not communs:
                            self.erreurs.append(f"{cours['id']} : validation hors objectifs ({exercice['id']})")
                if not entrainement and set(cours["competences"]) - objectifs_mesures:
                    self.erreurs.append(f"{cours['id']} : objectifs du cours sans validation correspondante")

        versions_regles = {}
        for evaluation in self.index["evaluations"].values():
            if self.catalogue["schema_version"] == VERSION and evaluation["mode"] in MODES_PREUVE:
                issues = erreurs_regle(evaluation, self.index["exercices"], competences)
                rule = evaluation.get("regle_validation")
                if rule:
                    version = (rule["id"], rule["version"])
                    if version in versions_regles:
                        ident, original = versions_regles[version]
                        if rule != original:
                            issues.append("une même version de règle a deux définitions")
                            self.sujets_invalides.add(ident)
                    else:
                        versions_regles[version] = (evaluation["id"], rule)
                if issues:
                    self.sujets_invalides.add(evaluation["id"])
                    self.erreurs.extend(f"{evaluation['id']} : {issue}" for issue in issues)
            self.liens(evaluation["competences"], "competences", evaluation["id"])
            exercices = self.liens(evaluation["exercices"], "exercices", evaluation["id"])
            bareme = [p["exercice_id"] for p in evaluation["bareme"]]
            if len(bareme) != len(set(bareme)) or set(bareme) != set(evaluation["exercices"]):
                self.erreurs.append(f"{evaluation['id']} : barème incomplet ou dupliqué")
            evaluation_formelle = evaluation["mode"] in {"diagnostic", "validation", "examen"}
            preuves = set()
            for exercice in filter(None, exercices):
                if evaluation_formelle and exercice["usage"] == "entrainement":
                    self.erreurs.append(f"{evaluation['id']} : exercice d'entraînement dans une épreuve")
                if exercice["type"] in TYPES_PRATIQUES:
                    preuves.update(exercice["competences"])
            if evaluation_formelle and not set(evaluation["competences"]) <= preuves:
                self.erreurs.append(f"{evaluation['id']} : compétence sans tâche pratique")
        for projet in self.index["projets"].values():
            self.liens(projet["competences"], "competences", projet["id"])
            self.liens(projet["exercices"], "exercices", projet["id"])
            self.indexer(projet["tests_publics"], "id", projet["id"])
        self.parcours_realisable()

    def parcours_realisable(self):
        competences = self.index["competences"]
        exercices = self.index["exercices"]
        passages = []
        digests = {key: empreinte(ex) for key, ex in exercices.items()}
        for ev in self.index["evaluations"].values():
            if ev["mode"] not in MODES_PREUVE or any(k not in exercices for k in ev["exercices"]):
                continue
            required = set(ev.get("regle_validation", {}).get("prerequis", []))
            options = defaultdict(set)
            for key in ev["exercices"]:
                ex = exercices[key]
                required.update(prerequis_exercice(ex, competences))
                objectifs = frozenset()
                if ex["usage"] != "entrainement" and ex["type"] in TYPES_PRATIQUES:
                    objectifs = frozenset(ex["competences"]).intersection(ev["competences"])
                options[digests[key]].add((ex.get("contexte_id"), objectifs))
            passages.append((required, options))
        accessibles = set()
        while True:
            candidats = {k: set() for k in competences}
            for required, options in passages:
                if required <= accessibles:
                    for contenu, roles in options.items():
                        for contexte, objectifs in roles:
                            for skill in objectifs & competences.keys():
                                candidats[skill].add((contenu, contexte))
            # The catalogue has a two-proof floor. Higher announced counts are
            # checked against the actual journal and its historical thresholds.
            suivantes = {k for k, pairs in candidats.items() if deux_preuves(pairs)}
            if suivantes <= accessibles:
                break
            accessibles.update(suivantes)
        for skill in sorted(competences.keys() - accessibles):
            self.erreurs.append(f"{skill} : parcours irréalisable avec les épreuves et prérequis déclarés")
        if competences.keys() <= accessibles and not parcours_commun(passages, set(competences)):
            self.erreurs.append("Parcours irréalisable : les épreuves concurrentes réutilisent les mêmes contenus")

    def enveloppe(self, donnees, type_attendu):
        for champ in ("schema_version", "catalogue_id", "catalogue_version"):
            if donnees[champ] != self.catalogue[champ]:
                self.erreurs.append(f"{type_attendu} : {champ} incompatible")
        if donnees["type"] != type_attendu:
            self.erreurs.append(f"{type_attendu} : type incohérent")

    def registre(self, donnees):
        before = len(self.erreurs)
        self.enveloppe(donnees, "ouvertures")
        openings = self.indexer(donnees["passages"], "passage_id", "ouvertures")
        if len(self.erreurs) == before:
            self.registre_ouvertures = donnees
            self.ouvertures = openings

    def reserve(self, donnees):
        self.enveloppe(donnees, "prive")
        self.prive = donnees
        publics = {ex["id"]: ex for ex in self.catalogue["exercices"] if ex["usage"] != "entrainement"}
        for issue in fuites_examen({"exercices": publics, "evaluations": self.catalogue["evaluations"]}, donnees):
            self.erreurs.append("Catalogue des épreuves : " + issue)
        index = self.indexer(donnees["exercices"], "exercice_id", "matériel réservé")
        for exercice_id, item in index.items():
            self.exercice_version(exercice_id, item["exercice_version"], "matériel réservé")
            self.indexer(item["tests_prives"], "id", exercice_id)
        for exercice_id in self.index["exercices"].keys() - index.keys():
            self.erreurs.append(f"{exercice_id} : matériel réservé manquant")
        evaluations = self.indexer(donnees["evaluations"], "evaluation_id", "barèmes")
        self.liens(evaluations, "evaluations", "barèmes")
        if set(evaluations) != set(self.index["evaluations"]):
            self.erreurs.append("Barème privé manquant ou hors catalogue")

    def examen(self, donnees):
        before = len(self.erreurs)
        self.enveloppe(donnees, "examen")
        if self.prive is not None:
            self.erreurs.extend(fuites_examen(donnees, self.prive))
        evaluation = donnees["evaluation"]
        original = self.lien(evaluation["id"], self.index["evaluations"], "dossier d'épreuve")
        if original != evaluation:
            self.erreurs.append("Dossier d'épreuve : évaluation différente du catalogue")
        exercices = self.indexer(donnees["exercices"], "id", "dossier d'épreuve")
        if list(exercices) != evaluation["exercices"]:
            self.erreurs.append("Dossier d'épreuve : liste ou ordre des exercices différent de l'évaluation")
        for identifiant, exercice in exercices.items():
            if self.index["exercices"].get(identifiant) != exercice:
                self.erreurs.append(f"{identifiant} : exercice public différent du catalogue")

        if len(self.erreurs) != before:
            self.sujets_invalides.add(evaluation["id"])

    def exercice_version(self, identifiant, version, contexte):
        exercice = self.lien(identifiant, self.index["exercices"], contexte)
        if exercice and exercice["version"] != version:
            self.erreurs.append(f"{contexte} : version d'exercice incompatible pour {identifiant}")
        return exercice

    def duree(self, ligne, contexte, debut, fin):
        if "temps_actif_s" in ligne and "temps_ecoule_s" in ligne:
            if ligne["temps_actif_s"] > ligne["temps_ecoule_s"]:
                self.erreurs.append(f"{contexte} : temps actif supérieur au temps écoulé")
        secondes = fin.secondes_entieres_depuis(debut)
        for champ in ("temps_actif_s", "temps_ecoule_s"):
            if champ in ligne and ligne[champ] > secondes:
                self.erreurs.append(f"{contexte} : {champ} dépasse la durée réelle du créneau")

    def suivi(self, donnees):
        Suivi(self, donnees, TYPES_PRATIQUES).run()


def sans_doublon(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("Clé JSON répétée")
        data[key] = value
    return data


def lire_json(path):
    def constante_invalide(value):
        raise ValueError("Constante JSON non finie")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=sans_doublon,
                      parse_float=Decimal, parse_constant=constante_invalide)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue", type=Path)
    for option in ("prive", "examen", "suivi", "ouvertures"):
        parser.add_argument(f"--{option}", type=Path)
    parser.add_argument("--diffusion", action="store_true", help="Exige le dossier étudiant et le matériel réservé.")
    parser.add_argument("--empreintes", action="store_true", help="Affiche les empreintes canoniques des exercices.")
    args = parser.parse_args()
    if args.diffusion and (not args.prive or not args.examen):
        parser.error("--diffusion exige --prive et --examen")
    try:
        docs = {kind: lire_json(path) for kind, path in vars(args).items() if isinstance(path, Path)}
        errors = []
        for kind, doc in docs.items():
            if not isinstance(doc, dict) or doc.get("schema_version") not in ("2.0.0", "2.1.0", VERSION):
                print("Contrats pris en charge : 2.0.0, 2.1.0 et 2.2.0. Pour un ancien export, voir docs/schemas.md.", file=sys.stderr)
                return 2
            if doc.get("type") != kind:
                errors.append(f"{kind} : type incohérent")
            for err in forme(kind, doc):
                path = "/".join(map(str, err.absolute_path)) or "(racine)"
                errors.append(f"{kind}/{path} : contrainte de forme {err.validator}")
                if kind == "suivi" and path.endswith("/preuves") and err.validator == "minItems":
                    errors.append("preuves distinctes autonomes insuffisantes")
            if kind == "suivi" and doc.get("conservation_code") is False:
                attempts = doc.get("tentatives")
                if isinstance(attempts, list) and any(
                    isinstance(t, dict) and {"code", "modifications"} & t.keys() for t in attempts
                ):
                    errors.append("code ou modifications sans autorisation")
            if kind != "suivi":
                errors.extend(confidentialite(doc))
        if not errors:
            v = Verification(docs["catalogue"])
            v.catalogue_public()
            for kind, check in (("prive", v.reserve), ("examen", v.examen), ("ouvertures", v.registre), ("suivi", v.suivi)):
                if kind in docs:
                    check(docs[kind])
            errors = v.erreurs
            if args.empreintes and not errors:
                for ex in docs["catalogue"]["exercices"]:
                    print(ex["id"], empreinte(ex))
                for ev in v.index["evaluations"].values():
                    if "regle_validation" in ev:
                        packet = sujet_public(v.catalogue, ev, v.index["exercices"])
                        print("sujet", ev["id"], empreinte_document(packet))
                for key, opening in v.ouvertures.items():
                    print("ouverture", key, empreinte_ouverture(v.registre_ouvertures, opening))
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        print(f"Export illisible ou invalide ({type(exc).__name__}).", file=sys.stderr)
        return 2
    if errors:
        for error in dict.fromkeys(errors):
            print(error, file=sys.stderr)
        return 1
    if "examen" in docs and "prive" not in docs:
        print("Comparaison au matériel réservé indisponible.", file=sys.stderr)
    print("Forme et invariants contrôlés dans les documents fournis.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
