"""Contrôles locaux de forme et de divulgation pour les exports Python Tutor."""

import ast
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from jsonschema import Draft202012Validator, FormatChecker, validators


SCHEMAS = Path(__file__).resolve().parents[1] / "assets" / "schemas"
MODES_PREUVE = {"diagnostic", "validation", "examen", "synthese"}


def entier_json(checker, value):
    if isinstance(value, Decimal):
        return value == value.to_integral_value()
    return Draft202012Validator.TYPE_CHECKER.is_type(value, "integer")


ValidateurJSON = validators.extend(
    Draft202012Validator,
    type_checker=Draft202012Validator.TYPE_CHECKER.redefine("integer", entier_json),
)


def prerequis_exercice(exercice, competences):
    required = set(exercice["prerequis"])
    for skill in exercice["competences"]:
        if skill in competences:
            required.update(competences[skill]["prerequis"])
    return required


def forme(kind, document):
    name = "catalogue" if kind == "examen" else kind
    schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))
    check = ValidateurJSON(schema, format_checker=FormatChecker())
    return list(check.iter_errors(document))


def texte_normalise(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def empreinte(exercice):
    """Canonical public assignment. IDs, titles, versions and context labels are excluded."""
    fields = {
        "consigne": texte_normalise(exercice["consigne"]),
        "code_initial": unicodedata.normalize("NFC", exercice["code_initial"].replace("\r\n", "\n").strip()),
        "contraintes": sorted(texte_normalise(x) for x in exercice["contraintes"]),
    }
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def textes(value, path=()):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from textes(item, (*path, key))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from textes(item, (*path, str(i)))
    elif isinstance(value, str):
        yield path, value


def signature_python(text):
    try:
        return ast.dump(ast.parse(text.strip()), include_attributes=False)
    except (SyntaxError, ValueError, RecursionError):
        return None


def fuites_examen(examen, prive):
    """Compare student strings with known reserved material. No embedded code is run."""
    signatures = set()
    fragments = set()
    for item in prive["exercices"]:
        correction = item["correction"]
        code = [correction["solution_reference"], *correction["alternatives_valides"],
                *(t["assertion_python"] for t in item["tests_prives"])]
        for sample in code:
            sig = signature_python(sample)
            if sig:
                signatures.add(sig)
        protected = [*code, correction["explication"], *(h["texte"] for h in item["indices"] if h["niveau"] >= 2)]
        fragments.update(texte_normalise(t) for t in protected if len(texte_normalise(t)) >= 12)
    criteres_longs = set()
    criteres_courts = set()
    for rubric in prive["evaluations"]:
        fragments.update(texte_normalise(t) for t in rubric["reponses_attendues"] if len(texte_normalise(t)) >= 12)
        for criterion in rubric["criteres_prives"]:
            value = texte_normalise(criterion).casefold()
            if len(value) >= 12:
                criteres_longs.add(value)
            elif value:
                criteres_courts.add(value)
    # A mode name in an ID or title conveys no private marking information.
    modes = {"validation", "diagnostic", "examen", "synthese", "synthèse", "soutenance", "entraînement", "entrainement"}
    courts = [(v, re.compile(r"(?<!\w)" + re.escape(v) + r"(?!\w)")) for v in sorted(criteres_courts)]
    errors = []
    for path, text in textes(examen):
        value = texte_normalise(text)
        prose = value.casefold()
        etiquette = path[-1] in {"id", "titre", "usage", "mode", "evaluation_id", "exercice_id", "contexte_id"}
        if (any(secret in prose for secret in criteres_longs)
                or any(p.search(prose) for v, p in courts if not (etiquette and v in modes))
                or any(secret in value for secret in fragments) or signature_python(text) in signatures):
            errors.append("Contenu réservé dans la projection : " + "/".join(path))
    return errors


SECRET = re.compile(
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
    r"\b(?:ghp_|github_pat_|sk-proj-|xox[bp]-)[A-Za-z0-9_-]{12,}|"
    r"\b(?:api[_ -]?key|mot[_ -]?de[_ -]?passe|password|access[_ -]?token)\s*[:=]\s*['\"]?[\w+./=-]{6,}",
    re.IGNORECASE,
)
SOURCE = re.compile(
    r"\x60{3}|\b(?:async\s+)?def\s+\w+\s*\(|\bclass\s+\w+\s*[:(]|"
    r"\breturn\s+(?:[\w'\"(\[]+)|(?:^|\n)\s*(?:from\s+\w+\s+import|import\s+\w+|[\w.]+\s*=(?!=))",
    re.MULTILINE,
)


PERSONAL = re.compile(r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|(?:[A-Z]:[\\/]Users[\\/]|/(?:home|Users)/)[^\s/\\]+")


def confidentialite(document):
    errors = []
    for path, text in textes(document):
        if SECRET.search(text) or (document.get("type") == "suivi" and PERSONAL.search(text)):
            errors.append("Identifiant confidentiel reconnaissable : " + "/".join(path))
        if document.get("conservation_code") is False and SOURCE.search(text):
            errors.append("Code reconnaissable sans autorisation : " + "/".join(path))
    return errors
