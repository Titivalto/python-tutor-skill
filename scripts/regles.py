"""Liaison entre le sujet public, le registre d'ouverture et le relevé du correcteur."""

from decimal import Decimal
import hashlib
import json

from contrats import prerequis_exercice, texte_normalise


VERSION = "2.2.0"
VERSION_CIBLES = "3.0.0"
AVEC_REGISTRE = (VERSION, VERSION_CIBLES)

# La cible est déclarée avant la remise. Un type compatible reste une condition nécessaire,
# sans dispenser le correcteur de justifier les critères observés sur un cas inédit.
TACHES = {
    "comprehension": {"lecture", "prediction", "justification", "logigramme", "synthese"},
    "explication": {"justification", "logigramme", "synthese"},
    "prediction": {"prediction", "synthese"},
    "modification": {"modification", "a_trous", "debogage", "synthese"},
    "ecriture": {"fonction", "probleme", "synthese"},
    "debogage": {"debogage", "synthese"},
    "architecture": {"logigramme", "justification", "probleme", "synthese"},
    "optimisation": {"optimisation", "synthese"},
}


def type_admis(exercice, competence, pratiques):
    cible = competence.get("cible")
    types = TACHES[cible["capacite"]] if cible else pratiques
    return exercice["type"] in types


def cle_cible(cible):
    return cible["portee"], cible["notion_id"], cible["capacite"]


def canonique(value):
    """JSON déterministe. Les nombres JSON égaux ont la même représentation."""
    if isinstance(value, dict):
        return "{" + ",".join(canonique(k) + ":" + canonique(value[k]) for k in sorted(value)) + "}"
    if isinstance(value, list):
        return "[" + ",".join(canonique(v) for v in value) + "]"
    if isinstance(value, (Decimal, float, int)) and not isinstance(value, bool):
        number = Decimal(str(value))
        if not number.is_finite():
            raise ValueError("Nombre non fini")
        if not number:
            return "0"
        # Scientific notation also avoids expanding a large exponent into zeros.
        sign, digits, exponent = number.as_tuple()
        digits = list(digits)
        while len(digits) > 1 and digits[-1] == 0:
            digits.pop()
            exponent += 1
        return ("-" if sign else "") + "".join(map(str, digits)) + ("e" + str(exponent) if exponent else "")
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def empreinte_document(document):
    return hashlib.sha256(canonique(document).encode("utf-8")).hexdigest()


def sujet_public(catalogue, evaluation, exercices):
    return {**{k: catalogue[k] for k in ("schema_version", "catalogue_id", "catalogue_version")},
            "type": "examen", "evaluation": evaluation,
            "exercices": [exercices[k] for k in evaluation["exercices"]]}


def empreinte_ouverture(registre, ouverture):
    scope = {k: registre[k] for k in ("schema_version", "catalogue_id", "catalogue_version", "apprenant_id")}
    return empreinte_document({**scope, "ouverture": ouverture})


def erreurs_regle(evaluation, exercices, competences):
    rule = evaluation.get("regle_validation")
    if not rule:
        return ["règle structurée du sujet absente"]
    errors = []
    targets = set(evaluation["competences"])
    if "cibles" in rule:
        if (set(rule["cibles"]) != targets or
                any(competences.get(k, {}).get("cible") != cible for k, cible in rule["cibles"].items())):
            errors.append("cibles de la règle différentes du catalogue")
        if rule["seuils"]["fragile"] < 80 or rule["seuils"]["acquise"] < 90:
            errors.append("seuils inférieurs aux minima de preuve par capacité")
        for key in evaluation["exercices"]:
            ex = exercices.get(key)
            if not ex or ex["usage"] == "entrainement":
                continue
            # Une même observation générique ne justifie pas deux capacités.
            observed = set()
            for skill in sorted(targets.intersection(ex["competences"])):
                criteria = {texte_normalise(c).casefold() for c in rule["criteres_pratiques"].get(skill, [])}
                if "" in criteria or observed.intersection(criteria):
                    errors.append("critères manquants ou indistincts entre capacités")
                observed.update(criteria)
    if set(rule["criteres_pratiques"]) != targets or any(
        not set(competences[k]["criteres_pratiques"]) <= set(rule["criteres_pratiques"].get(k, []))
        for k in targets if k in competences
    ):
        errors.append("critères pratiques de la compétence absents de la règle")
    required = set()
    for key in evaluation["exercices"]:
        if key in exercices:
            required.update(prerequis_exercice(exercices[key], competences))
    if not required <= set(rule["prerequis"]) or set(rule["prerequis"]) - competences.keys():
        errors.append("prérequis du sujet absents ou inconnus dans la règle")
    for skill, thresholds in rule.get("seuils_par_competence", {}).items():
        if (skill not in targets or thresholds["acquise"] <= thresholds["fragile"] or
                any(value < rule["seuils"][k] for k, value in thresholds.items())):
            errors.append("seuils particuliers incompatibles avec les objectifs ou la règle commune")
    if rule["seuils"]["acquise"] <= rule["seuils"]["fragile"]:
        errors.append("seuils du sujet non croissants")
    return errors


def criteres_requis(exercice, regle, competence):
    return set(exercice["criteres_reussite"]) | set(regle["criteres_pratiques"][competence])
