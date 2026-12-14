"""Contrôles locaux de forme et de divulgation pour les exports Python Tutor."""

import ast
import io
import tokenize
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


def motif_exact(validator, pattern, instance, schema):
    # Les identifiants sont ancrés. Avec re.search, « $ » accepte aussi un LF final.
    if pattern.startswith("^") and pattern.endswith("$"):
        pattern = pattern[:-1] + r"(?![\s\S])"
    yield from Draft202012Validator.VALIDATORS["pattern"](validator, pattern, instance, schema)


ValidateurJSON = validators.extend(
    Draft202012Validator, {"pattern": motif_exact},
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


def empreinte(exercice, *, historique=False):
    """Conserver les attestations 2.x sans affaiblir le dédoublonnage du contrat 3."""
    code = exercice["code_initial"].replace("\r\n", "\n")
    contraintes = [texte_normalise(x) for x in exercice["contraintes"]]
    if not historique:
        code = code.replace("\r", "\n")
        contraintes = set(contraintes) - {""}
    fields = {
        "consigne": texte_normalise(exercice["consigne"]),
        "code_initial": unicodedata.normalize("NFC", code.strip()),
        "contraintes": sorted(contraintes),
    }
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def textes(value, path=(), *, cles=False):
    if isinstance(value, dict):
        for key, item in value.items():
            if cles:
                yield (*path, "(clé)"), key
            yield from textes(item, (*path, key), cles=cles)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from textes(item, (*path, str(i)), cles=cles)
    elif isinstance(value, str):
        yield path, value


def signature_python(text):
    try:
        return ast.dump(ast.parse(text.strip()), include_attributes=False)
    except (SyntaxError, ValueError, RecursionError):
        return None


def _code_incomplet(code):
    """En débogage, ignorer la mise en page sans effacer le texte non analysé."""
    jetons = []
    fin = (1, 0)
    try:
        for t in tokenize.generate_tokens(io.StringIO(code).readline):
            fin = t.end
            if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.ENDMARKER):
                # Garder les niveaux d'indentation et les sauts logiques, pas leur largeur.
                jetons.append((tokenize.tok_name[t.type], "" if t.type in (
                    tokenize.INDENT, tokenize.NEWLINE) else t.string))
    except (tokenize.TokenError, SyntaxError):
        # La fin peut contenir une chaîne non terminée où « # » est une donnée.
        ligne, colonne = fin
        reste = code.split("\n")[ligne-1:]
        if reste:
            reste[0] = reste[0][colonne:]
        jetons.append(("reste", "\n".join(reste).strip()))
    return json.dumps(jetons, ensure_ascii=False)


def contenu_pedagogique(exercice):
    """Identité interne de dédoublonnage. L'empreinte publique reste vérifiée séparément."""
    def presentation(texte):
        return "".join(c for c in texte if unicodedata.category(c) != "Cf")

    code = presentation(exercice["code_initial"]).replace("\r\n", "\n").replace("\r", "\n")
    structure = signature_python(code)
    if structure is None:
        structure = _code_incomplet(code.strip())
    return empreinte(dict(exercice, code_initial=structure,
                          consigne=presentation(exercice["consigne"]),
                          contraintes=[presentation(c) for c in exercice["contraintes"]]))


def _libelles_partages(examen, reserves):
    """Le cas public peut être prolongé par un second essai privé portant le même nom."""
    fiches = examen.get("exercices", {})
    elements = fiches.items() if isinstance(fiches, dict) else enumerate(fiches)
    connus, extensions = set(), set()
    for cle, fiche in elements:
        for i, test in enumerate(fiche.get("tests_publics", [])):
            ident = fiche["id"], fiche["version"], test["id"]
            reserve = reserves.get(ident)
            debut = test["assertion_python"].splitlines()
            if not reserve or not debut:
                continue
            suite = reserve["assertion_python"].splitlines()
            if len(suite) > len(debut) and suite[:len(debut)] == debut:
                if test["description"] == reserve["description"]:
                    connus.add(("exercices", str(cle), "tests_publics", str(i), "description"))
                extensions.add("\n".join(suite[len(debut):]))
    return connus, extensions


def _instructions(texte, *, assertions=False, public=False):
    """Signatures par instruction, sans exécuter le contenu du sujet."""
    reperes = set()
    extraits = set()

    def lire(source):
        try:
            arbre = ast.parse(source.strip())
            for n in ast.walk(arbre) if public else arbre.body:
                if isinstance(n, ast.Assert):
                    # Le message facultatif ne cache pas la condition testée.
                    reperes.add(ast.dump(ast.Assert(test=n.test, msg=None)))
                elif isinstance(n, ast.stmt) and not assertions:
                    reperes.add(ast.dump(n))
                elif public and isinstance(n, ast.Constant) and isinstance(n.value, str):
                    extraits.add(n.value)
        except (SyntaxError, ValueError, RecursionError):
            return False
        return True

    complet = lire(texte)
    if public:
        # Blocs de cours, code cité, annotations et lignes de code autonomes.
        extraits.update(bloc.partition("\n")[2] for bloc in texte.split("```")[1::2])
        extraits.update(re.findall(r"`([^`\n]+)`", texte))
        for ligne in texte.splitlines():
            if not complet and "=" in ligne:
                extraits.add(ligne)
            if "#" in ligne:
                extraits.add(ligne.partition("#")[2])
            mention = re.search(r"\bassert\b", ligne)
            if mention:
                extraits.add(ligne[mention.start():].rstrip(" .`"))
        # Une seule passe sur les citations, même si elles contiennent du texte.
        for t in list(extraits):
            if t.strip() and t != texte:
                lire(t)
    return reperes


def fuites_examen(examen, prive):
    """Compare student strings with known reserved material. No embedded code is run."""
    signatures = set()
    fragments = set()
    descriptions_courtes, descriptions = set(), set()
    reserves = {}
    blocs = []
    textes_courts = set()

    def proteger(textes):
        for t in textes:
            valeur = texte_normalise(t).casefold()
            if len(valeur) >= 12:
                fragments.add(valeur)
            elif valeur:
                textes_courts.add(valeur)

    for item in prive["exercices"]:
        correction = item["correction"]
        code = [correction["solution_reference"], *correction["alternatives_valides"],
                *(t["assertion_python"] for t in item["tests_prives"])]
        for sample in code:
            sig = signature_python(sample)
            if sig:
                signatures.add(sig)
                # Même une seule instruction peut contenir le résultat attendu.
                bloc = _instructions(sample)
                if bloc:
                    blocs.append(bloc)
        protected = [*code, correction["explication"], *(h["texte"] for h in item["indices"]),
                     *correction["erreurs_frequentes"], *correction["suggestions_optimisation"]]
        for test in item["tests_prives"]:
            reserves[item["exercice_id"], item["exercice_version"], test["id"]] = test
            description = texte_normalise(test["description"]).casefold()
            # Un bref intitulé générique peut faire partie d'un énoncé sans
            # révéler le test. En champ isolé, le signaler aussi.
            if len(description) >= 20 or len(description.split()) >= 4:
                descriptions.add(description)
            elif description:
                descriptions_courtes.add(description)
        proteger(protected)
    criteres_longs = set()
    criteres_courts = set()
    for rubric in prive["evaluations"]:
        proteger(rubric["reponses_attendues"])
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
    partages, extensions = _libelles_partages(examen, reserves)
    # Un test public peut partager le début du test privé. Ne jamais rendre
    # public son complément, même réparti entre plusieurs champs du sujet.
    proteger(extensions)
    assertions = {i for suite in extensions for i in _instructions(suite, assertions=True)}
    a_surveiller = assertions.union(*blocs)
    visibles = set()
    for path, text in textes(examen):
        value = texte_normalise(text)
        prose = value.casefold()
        etiquette = path[-1] in {"id", "titre", "usage", "mode", "evaluation_id", "exercice_id", "contexte_id"}
        instructions = _instructions(text, public=True) & a_surveiller if a_surveiller else set()
        visibles.update(instructions)
        libelle_prive = prose in descriptions_courtes or any(t in prose for t in descriptions)
        if (libelle_prive and path not in partages or prose in textes_courts and not etiquette
                or any(secret in prose for secret in criteres_longs)
                or any(p.search(prose) for v, p in courts if not (etiquette and v in modes))
                or any(secret in prose for secret in fragments) or signature_python(text) in signatures
                or instructions & assertions):
            errors.append("Contenu réservé dans la projection : " + "/".join(path))
    if any(bloc <= visibles for bloc in blocs):
        errors.append("Un test réservé complet se retrouve dans la projection.")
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
    for path, text in textes(document, cles=True):
        if SECRET.search(text) or PERSONAL.search(text):
            errors.append("Identifiant confidentiel reconnaissable dans le document")
        if document.get("conservation_code") is False and SOURCE.search(text):
            errors.append("Code reconnaissable sans autorisation dans le document")
    return errors
