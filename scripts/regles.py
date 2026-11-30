"""Liaison entre le sujet public, le registre d'ouverture et le relevé du correcteur."""

from decimal import Decimal
import hashlib
import json

from contrats import prerequis_exercice


VERSION = "2.2.0"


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
