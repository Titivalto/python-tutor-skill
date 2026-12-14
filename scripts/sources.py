"""Repérage statique limité aux textes fournis. Aucun import ni lancement du projet."""
import ast
from hashlib import sha256


FONCTION = (ast.FunctionDef, ast.AsyncFunctionDef)


def reference(valeur):
    """Identité explicite d'une source, d'une révision ou d'un verrou fourni par l'hôte."""
    return isinstance(valeur, str) and bool(valeur) and valeur.isprintable() and valeur == valeur.strip()


def _captures(x):
    if isinstance(x, (ast.MatchAs, ast.MatchStar, ast.ExceptHandler)) and x.name:
        yield x.name
    elif isinstance(x, ast.MatchMapping) and x.rest:
        yield x.rest


def _liaisons(arbre, module):
    """Fonctions de premier niveau et imports simples. Une redéfinition crée un doute."""
    noms = {}
    for item in arbre.body:
        if isinstance(item, FONCTION):
            paires = [(item.name, f"{module}.{item.name}")]
        elif isinstance(item, ast.Import):
            paires = [(x.asname or x.name, x.name) for x in item.names]
        elif isinstance(item, ast.ImportFrom) and item.module and not item.level:
            paires = [(x.asname or x.name, f"{item.module}.{x.name}") for x in item.names]
        else:
            paires = [(x.id, None) for x in ast.walk(item)
                      if isinstance(x, ast.Name) and isinstance(x.ctx, (ast.Store, ast.Del))]
            paires += [(nom, None) for x in ast.walk(item) for nom in _captures(x)]
            paires += [(x.name, None) for x in ast.walk(item) if isinstance(x, FONCTION + (ast.ClassDef,))]
            paires += [(a.asname or a.name, None) for x in ast.walk(item)
                       if isinstance(x, (ast.Import, ast.ImportFrom)) for a in x.names]
        for nom, cible in paires:
            noms[nom] = None if nom in noms else cible
    for x in ast.walk(arbre):
        if isinstance(x, ast.ImportFrom) and any(a.name == "*" for a in x.names):
            return dict.fromkeys(noms)  # Toute liaison peut avoir été masquée.
        if isinstance(x, ast.NamedExpr) and isinstance(x.target, ast.Name):
            noms[x.target.id] = None
        if isinstance(x, ast.Global):
            for nom in x.names:
                noms[nom] = None
    return noms


def _locaux(fonction):
    locaux = set()
    for x in ast.walk(fonction):
        locaux.update(_captures(x))
        if isinstance(x, ast.arg):
            locaux.add(x.arg)
        elif isinstance(x, ast.Name) and isinstance(x.ctx, (ast.Store, ast.Del)):
            locaux.add(x.id)
        elif isinstance(x, (ast.Import, ast.ImportFrom)):
            locaux.update(a.asname or a.name for a in x.names)
        elif isinstance(x, FONCTION + (ast.ClassDef,)) and x is not fonction:
            locaux.add(x.name)
    return locaux


def _appels(fonction, noms):
    locaux = _locaux(fonction)
    for x in ast.walk(fonction):
        if not isinstance(x, ast.Call):
            continue
        appel = x.func
        cible = None
        if isinstance(appel, ast.Name) and appel.id not in locaux:
            cible = noms.get(appel.id)
        elif isinstance(appel, ast.Attribute) and isinstance(appel.value, ast.Name):
            nom = appel.value.id
            if nom not in locaux and noms.get(nom):
                cible = f"{noms[nom]}.{appel.attr}"
        yield x.lineno, cible


def _voisins(depart, liens, sens):
    visites, pile = {depart}, [depart]
    while pile:
        courant = pile.pop()
        for appel in liens:
            if appel[sens] == courant:
                voisin = appel[1 - sens]
                if voisin not in visites:
                    visites.add(voisin)
                    pile.append(voisin)
    return sorted(visites - {depart})


def inventaire(textes):
    """Inventaire en mémoire. Les arbres ne sont jamais exportés avec le bilan."""
    if not isinstance(textes, dict) or not 1 <= len(textes) <= 32:
        raise ValueError("Fournir un extrait autorisé de 1 à 32 modules")
    fonctions, versions, a_resoudre, arbres, definitions = {}, {}, [], {}, {}
    for module, texte in textes.items():
        if (not isinstance(module, str) or not module.isidentifier() or not isinstance(texte, str)
                or len(texte.encode("utf-8")) > 256_000):
            raise ValueError("Nom de module simple et texte de 256 000 octets au plus")
        versions[module] = sha256(texte.encode("utf-8")).hexdigest()
        try:
            arbre = ast.parse(texte)
        except (ValueError, SyntaxError, RecursionError) as exc:
            raise ValueError("Source incomplète ou non analysable") from exc
        arbres[module] = arbre
        noms = _liaisons(arbre, module)
        for f in arbre.body:
            if isinstance(f, FONCTION):
                cle = f"{module}.{f.name}"
                if cle in fonctions:
                    raise ValueError("Plusieurs définitions possibles pour une même fonction")
                definitions[cle] = f
                fonctions[cle] = dict(fichier=f"{module}.py", debut=f.lineno, fin=f.end_lineno)
                a_resoudre.extend((cle, cible, ligne) for ligne, cible in _appels(f, noms))
    liens, inconnus = [], []
    for origine, cible, ligne in a_resoudre:
        if cible in fonctions:
            liens.append((origine, cible, ligne))
        else:
            inconnus.append((origine, cible, ligne))
    return dict(versions=versions, fonctions=fonctions, liens=liens, inconnus=inconnus,
                arbres=arbres, definitions=definitions)


def inspecter(textes, depart):
    """Clés = modules simples. Empreintes des textes exacts fournis, réencodés en UTF-8."""
    graphe = inventaire(textes)
    fonctions, versions, liens = (graphe[k] for k in ("fonctions", "versions", "liens"))
    if depart not in fonctions:
        raise ValueError("Fonction ou version absente des textes fournis")
    inconnus = [dict(origine=o, ligne=n) for o, _, n in graphe["inconnus"]]
    return dict(nature="analyse_statique", versions=versions, fonctions=fonctions,
                appels_possibles=[dict(origine=a, cible=b, ligne=n) for a, b, n in sorted(liens)],
                non_resolus=inconnus, appelants_possibles=_voisins(depart, liens, 1),
                dependances_possibles=_voisins(depart, liens, 0))
