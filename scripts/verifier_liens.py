"""Valide la forme et les invariants observables des exports Python Tutor (contrats 2 et 3)."""

import argparse
from collections import defaultdict
from decimal import Decimal
from graphlib import CycleError, TopologicalSorter
from itertools import product
import json
from pathlib import Path
import sys

from contrats import (MODES_PREUVE, confidentialite, contenu_pedagogique, empreinte,
                     forme, fuites_examen, prerequis_exercice)
from regles import (AVEC_REGISTRE, VERSION_CIBLES, cle_cible, empreinte_document,
                    empreinte_ouverture, erreurs_regle, sujet_public, type_admis)
from suivi import Suivi


TYPES_PRATIQUES = {
    "a_trous", "modification", "fonction", "probleme", "debogage",
    "optimisation", "synthese",
}


def preuves_possibles(paires):
    """Associer des contenus à des contextes différents, au minimum public le plus strict retenu."""
    for seuil in sorted({minimum for _, _, minimum in paires}):
        liens = defaultdict(set)
        for contenu, contexte, minimum in paires:
            if minimum <= seuil:
                liens[contenu].add(contexte)
        if len(liens) < seuil:
            continue
        if seuil == 2:
            if len(set().union(*liens.values())) >= 2:
                return True
            continue
        # Un appariement glouton peut écarter à tort une combinaison valide.
        attribution = {}

        def attribuer(contenu, visites):
            for contexte in sorted(liens[contenu]):
                if contexte in visites:
                    continue
                visites.add(contexte)
                precedent = attribution.get(contexte)
                if precedent is None or attribuer(precedent, visites):
                    attribution[contexte] = contenu
                    return True
            return False

        for contenu in sorted(liens):
            if attribuer(contenu, set()) and len(attribution) >= seuil:
                return True
    return False


def parcours_commun(passages, competences, limite=None):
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
    cout = 0
    while pile:
        vus, preuves = pile.pop()
        if (vus, preuves) in visites:
            continue
        visites.add((vus, preuves))
        paires = defaultdict(set)
        for (objectif, minimum), contenu, contexte in preuves:
            paires[objectif].add((contenu, contexte, minimum))
        acquis = {k for k, p in paires.items() if preuves_possibles(p)}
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
                cout += len(frais)
                if limite is not None and cout > limite:
                    return None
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

    def objectifs_admis(self, exercice):
        comps = self.index["competences"]
        return {k for k in exercice["competences"] if k in comps and
                type_admis(exercice, comps[k], TYPES_PRATIQUES)}

    def catalogue_public(self):
        if self.catalogue["type"] != "catalogue":
            self.erreurs.append("Le fichier principal doit être de type catalogue.")
        competences = self.index["competences"]
        if self.catalogue["schema_version"] == VERSION_CIBLES:
            cibles = {cle_cible(c["cible"]) for c in competences.values()}
            if len(cibles) != len(competences):
                self.erreurs.append("Unité répétée pour une même notion, capacité et portée")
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
                        communs.intersection_update(self.objectifs_admis(exercice))
                        objectifs_mesures.update(communs)
                        if not communs:
                            self.erreurs.append(f"{cours['id']} : validation hors objectifs ({exercice['id']})")
                if not entrainement and set(cours["competences"]) - objectifs_mesures:
                    self.erreurs.append(f"{cours['id']} : objectifs du cours sans validation correspondante")

        versions_regles = {}
        for evaluation in self.index["evaluations"].values():
            if self.catalogue["schema_version"] in AVEC_REGISTRE and evaluation["mode"] in MODES_PREUVE:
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
                preuves.update(self.objectifs_admis(exercice))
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
        moderne = self.catalogue["schema_version"] == VERSION_CIBLES
        digests = {k: contenu_pedagogique(ex) if moderne else empreinte(ex, historique=True)
                   for k, ex in exercices.items()}
        for ev in self.index["evaluations"].values():
            if ev["mode"] not in MODES_PREUVE or any(k not in exercices for k in ev["exercices"]):
                continue
            required = set(ev.get("regle_validation", {}).get("prerequis", []))
            options = defaultdict(set)
            for key in ev["exercices"]:
                ex = exercices[key]
                required.update(prerequis_exercice(ex, competences))
                objectifs = set()
                if ex["usage"] != "entrainement":
                    for skill in self.objectifs_admis(ex).intersection(ev["competences"]):
                        minimum = 2  # Le contrôle structurel 2.x conserve son plancher historique.
                        if self.catalogue["schema_version"] == VERSION_CIBLES:
                            rule = ev["regle_validation"]
                            special = rule.get("seuils_par_competence", {}).get(skill, {})
                            minimum = max(rule["seuils"]["preuves_min"], special.get("preuves_min", 2))
                        objectifs.add((skill, minimum))
                options[digests[key]].add((ex.get("contexte_id"), frozenset(objectifs)))
            passages.append((required, options))
        accessibles = set()
        while True:
            candidats = {k: set() for k in competences}
            for required, options in passages:
                if required <= accessibles:
                    for contenu, roles in options.items():
                        for contexte, objectifs in roles:
                            for skill, minimum in objectifs:
                                candidats[skill].add((contenu, contexte, minimum))
            suivantes = {k for k, pairs in candidats.items() if preuves_possibles(pairs)}
            if suivantes <= accessibles:
                break
            accessibles.update(suivantes)
        for skill in sorted(competences.keys() - accessibles):
            self.erreurs.append(f"{skill} : parcours irréalisable avec les épreuves et prérequis déclarés")
        if competences.keys() <= accessibles:
            limite = 100000 if self.catalogue["schema_version"] == VERSION_CIBLES else None
            possible = parcours_commun(passages, set(competences), limite)
            if possible is None:
                self.erreurs.append("Faisabilité indéterminée, trop de rôles concurrents à explorer")
            elif not possible:
                self.erreurs.append("Parcours irréalisable : les épreuves concurrentes réutilisent les mêmes contenus")

    def enveloppe(self, donnees, type_attendu):
        for champ in ("schema_version", "catalogue_id", "catalogue_version"):
            if donnees[champ] != self.catalogue[champ]:
                self.erreurs.append(f"{type_attendu} : {champ} incompatible")
        if donnees["type"] != type_attendu:
            self.erreurs.append(f"{type_attendu} : type incohérent")

    def registre(self, donnees, *, suspendus=()):
        before = len(self.erreurs)
        self.enveloppe(donnees, "ouvertures")
        openings = self.indexer(donnees["passages"], "passage_id", "ouvertures")
        # Le reçu engage dès la délivrance, même si aucune réponse n'a suivi.
        exercices = self.index["exercices"]
        for cle, o in openings.items():
            ev = self.index["evaluations"].get(o["evaluation_id"])
            regle = ev.get("regle_validation") if ev else None
            if (not regle or ev["id"] in self.sujets_invalides or
                    any(i not in exercices for i in ev["exercices"]) or
                    o["regle_id"] != regle["id"] or
                    (o["regle_version"] != regle["version"] and cle not in suspendus) or
                    o["empreinte_sujet"] != empreinte_document(sujet_public(self.catalogue, ev, exercices))):
                self.erreurs.append(f"{cle} : sujet ou règle en contradiction avec l'ouverture")
        avis = donnees.get("rectificatifs", ())
        self.indexer(avis, "id", "rectificatifs")
        retraits = set()
        for a in avis:
            cle = a["passage_id"], a["exercice_id"]
            ouverture = openings.get(cle[0])
            ev = self.index["evaluations"].get(ouverture["evaluation_id"]) if ouverture else None
            if (cle in retraits or not ev or cle[1] not in ev["exercices"] or
                    a["empreinte_ouverture"] != empreinte_ouverture(donnees, ouverture)):
                self.erreurs.append(f"{a['id']} : rectificatif du registre incohérent")
            retraits.add(cle)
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
        journal = Suivi(self, donnees, TYPES_PRATIQUES)
        journal.run()
        return journal


def sans_doublon(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("Clé JSON répétée")
        data[key] = value
    return data


def verifier_limites(doc):
    pile = [(doc, 1)]
    total = 0
    while pile:
        valeur, profondeur = pile.pop()
        total += 1
        if (profondeur > 48 or total > 100000 or
                isinstance(valeur, (dict, list)) and len(valeur) > 2048):
            raise ValueError("Structure hors limites")
        if (isinstance(valeur, int) and not isinstance(valeur, bool) and
                (valeur.bit_length() > 851 or len(str(valeur)) > 256)) or (
                isinstance(valeur, Decimal) and (not valeur.is_finite() or
                abs(valeur.as_tuple().exponent) > 256 or valeur.adjusted() + int(valeur.is_signed()) >= 256)):
            raise ValueError("Nombre non réexportable")
        if isinstance(valeur, str):
            valeur.encode("utf-8")  # Refuser les demi-codets UTF-16 isolés.
        if isinstance(valeur, dict):
            for cle in valeur:
                cle.encode("utf-8")
        if isinstance(valeur, (dict, list)):
            enfants = valeur.values() if isinstance(valeur, dict) else valeur
            pile.extend((element, profondeur + 1) for element in enfants)


def lire_json(path, *, import_portable=False):
    """Le profil accepte seulement des fichiers JSON locaux et de taille bornée."""
    def constante_invalide(value):
        raise ValueError("Constante JSON non finie")

    def decimal_exact(value):
        nombre = Decimal(value)
        if import_portable and (len(value) > 256 or abs(nombre.as_tuple().exponent) > 256):
            raise ValueError("Nombre hors limites")
        return nombre

    if import_portable:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Un fichier régulier est requis")
        with path.open("rb") as fichier:
            contenu = fichier.read(8 * 1024 * 1024 + 1)
        if len(contenu) > 8 * 1024 * 1024:
            raise ValueError("Import supérieur à 8 Mio")
        texte = contenu.decode("utf-8-sig")
    else:
        texte = path.read_text(encoding="utf-8-sig")
    def entier_exact(value):
        if import_portable and len(value) > 256:
            raise ValueError("Entier hors limites")
        return int(value)

    doc = json.loads(texte, object_pairs_hook=sans_doublon, parse_int=entier_exact,
                     parse_float=decimal_exact, parse_constant=constante_invalide)
    if import_portable:
        verifier_limites(doc)
    return doc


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
        docs = {kind: lire_json(path, import_portable=True) for kind, path in vars(args).items() if isinstance(path, Path)}
        errors = []
        for kind, doc in docs.items():
            if not isinstance(doc, dict) or doc.get("schema_version") not in ("2.0.0", "2.1.0", *AVEC_REGISTRE):
                print("Contrats pris en charge : 2.0.0, 2.1.0, 2.2.0 et 3.0.0. Pour un ancien export, voir docs/schemas.md.", file=sys.stderr)
                return 2
            alertes = confidentialite(doc)
            if alertes:
                errors.extend(alertes)
                continue  # Aucun identifiant provenant de ce document dans les autres diagnostics.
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
        if not errors:
            v = Verification(docs["catalogue"])
            v.catalogue_public()
            for kind, check in (("prive", v.reserve), ("examen", v.examen), ("ouvertures", v.registre), ("suivi", v.suivi)):
                if kind in docs:
                    resultat = check(docs[kind])
            errors = v.erreurs
            if not errors and docs.get("ouvertures", {}).get("rectificatifs"):
                if "suivi" in docs:
                    print("Rectification applicable", json.dumps(resultat.rectification, ensure_ascii=False))
                else:
                    print("Rectificatifs à rapprocher du suivi avant toute décision.", file=sys.stderr)
            if args.empreintes and not errors:
                if "suivi" in docs and "ouvertures" in docs:
                    print("dossier", empreinte_document([docs[k] for k in ("catalogue", "suivi", "ouvertures")]))
                for ex in docs["catalogue"]["exercices"]:
                    print(ex["id"], empreinte(ex, historique=v.catalogue["schema_version"] != VERSION_CIBLES))
                for ev in v.index["evaluations"].values():
                    if "regle_validation" in ev:
                        packet = sujet_public(v.catalogue, ev, v.index["exercices"])
                        print("sujet", ev["id"], empreinte_document(packet))
                for key, opening in v.ouvertures.items():
                    print("ouverture", key, empreinte_ouverture(v.registre_ouvertures, opening))
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError, RecursionError) as exc:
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
