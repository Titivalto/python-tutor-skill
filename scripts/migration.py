"""Migration locale d'un parcours. Analyse statique, sans import des sources étudiées."""
from collections import defaultdict
from copy import copy
from hashlib import sha256
import ast

from parcours import agreger, cartographier, dependants_pedagogiques
from regles import empreinte_document
from sources import FONCTION, _liaisons, _locaux, inventaire, reference


def _signature(noeud):
    return sha256(ast.dump(noeud, include_attributes=False).encode()).hexdigest()


def _calcul_local(f):
    """Expression sur les seuls paramètres, sans autre appel ni lecture de l'état."""
    if (not isinstance(f, ast.FunctionDef) or f.decorator_list or len(f.body) != 1
            or not isinstance(f.body[0], ast.Return) or f.args.defaults or f.args.kwonlyargs):
        return False
    parametres = {a.arg for a in f.args.posonlyargs + f.args.args}
    return all(isinstance(n, (ast.Return, ast.Constant, ast.Load, ast.UnaryOp, ast.unaryop, ast.BinOp,
                              ast.operator, ast.Compare, ast.cmpop, ast.BoolOp, ast.boolop, ast.IfExp))
               or isinstance(n, ast.Name) and n.id in parametres for n in ast.walk(f.body[0]))


def _mutations(graphes):
    """Repérer les effets possibles sur de l'état partagé, même sans appel direct."""
    touches, importes = set(), defaultdict(set)
    arguments = defaultdict(set)
    appels_risques = {"setattr", "delattr", "exec", "eval", "globals", "vars", "__import__"}
    for module, arbre in graphes.items():
        noms = _liaisons(arbre, module)
        indirects = set()
        for f in arbre.body:
            if isinstance(f, FONCTION):
                locaux = _locaux(f)
                indirects.update(n for n in ast.walk(f) if isinstance(n, ast.Name) and n.id in locaux)
        simples = {f.name: f for f in arbre.body if _calcul_local(f)
                   and noms.get(f.name) == f"{module}.{f.name}"}
        for n in ast.walk(arbre):
            if isinstance(n, ast.Import):
                importes[module].update(x.name.split(".")[0] for x in n.names)
            if isinstance(n, ast.ImportFrom) and n.module:
                importes[module].add(n.module.split(".")[0])
            if isinstance(n, FONCTION):
                # L'initialisation a lieu dès la définition. Une bibliothèque
                # identifiée peut tout de même modifier un argument partagé.
                valeurs = [*n.args.defaults, *n.args.kw_defaults, n.returns]
                valeurs.extend(a.annotation for a in ast.walk(n.args) if isinstance(a, ast.arg))
                for appel in (x for v in valeurs if v for x in ast.walk(v) if isinstance(x, ast.Call)):
                    calcul = simples.get(appel.func.id) if isinstance(appel.func, ast.Name) else None
                    if (calcul and calcul.lineno < n.lineno and not appel.keywords
                            and len(appel.args) == len(calcul.args.posonlyargs) + len(calcul.args.args)
                            and all(isinstance(a, ast.Constant) for a in appel.args)):
                        continue
                    touches.add(module)
            if (isinstance(n, (ast.Global, ast.NamedExpr, ast.AugAssign)) or
                    isinstance(n, FONCTION) and n.decorator_list):
                touches.add(module)
            if isinstance(n, (ast.Subscript, ast.Attribute)) and isinstance(n.ctx, (ast.Store, ast.Del)):
                # Même un paramètre local peut référencer un objet partagé.
                touches.add(module)
            if isinstance(n, ast.Call):
                if n.args or n.keywords:
                    cible = n.func.value if isinstance(n.func, ast.Attribute) else n.func
                    if isinstance(cible, ast.Name) and noms.get(cible.id):
                        arguments[noms[cible.id].split(".")[0]].add(module)
                    # Un appel indirect peut recevoir puis modifier une référence
                    # partagée. Une simple liaison jamais appelée ne suffit pas.
                    if (not isinstance(cible, ast.Name) or cible in indirects or
                            cible.id in noms and not noms[cible.id]):
                        if any(not isinstance(a, ast.Constant) for a in [*n.args, *(m.value for m in n.keywords)]):
                            touches.add(module)
                if isinstance(n.func, ast.Name) and n.func.id in appels_risques:
                    touches.add(module)
                if isinstance(n.func, ast.Attribute):
                    objet = n.func.value
                    # Un appel de module simple est suivi dans le graphe. Un
                    # alias de valeur importée peut être un objet mutable.
                    if not (isinstance(objet, ast.Name) and noms.get(objet.id)
                            and noms[objet.id].isidentifier()):
                        touches.add(module)
    # Un effet peut atteindre un objet transmis par un ou plusieurs imports.
    pile = list(touches)
    while pile:
        origine = pile.pop()
        # Un module peut écrire sur un objet importé ou sur un argument fourni
        # par son appelant. Un import inutilisé ne transmet aucun argument.
        voisins = (importes[origine] & graphes.keys()) | arguments[origine]
        for voisin in voisins - touches:
            touches.add(voisin)
            pile.append(voisin)
    return touches


def _etat(version):
    if version is not None and not isinstance(version, dict):
        raise ValueError("Description de version attendue")
    if not version or not version.get("version") or not version.get("modules"):
        return None
    if not reference(version.get("projet")) or not reference(version["version"]):
        raise ValueError("Identifiants de projet et de version nécessaires")
    g = inventaire(version["modules"])
    verrous = version.get("dependances", {})
    if not isinstance(verrous, dict) or not all(isinstance(k, str) and k.isidentifier() and reference(v)
                                                for k, v in verrous.items()):
        raise ValueError("Versions de dépendances attendues par module")
    cles = {k: version[k] for k in ("projet", "version")}
    g["empreinte"] = empreinte_document(dict(**cles, fichiers=g["versions"], dependances=verrous))
    g["complet"] = version.get("complet") is True
    g["signatures"], g["cadres"], g["doutes"] = {}, {}, set()
    modifies = _mutations(g["arbres"])
    for module, arbre in g["arbres"].items():
        noms = _liaisons(arbre, module)
        autres = [n for n in arbre.body if not isinstance(n, FONCTION)]
        cadre = [_signature(n) for n in autres]
        imports = set()
        # Une écriture globale ou un décorateur peut affecter d'autres fonctions
        # sans arête d'appel explicite. Refuser une équivalence silencieuse.
        doute = module in modifies
        for n in autres:
            if isinstance(n, ast.Import):
                imports.update(i.name.split(".")[0] for i in n.names)
            elif isinstance(n, ast.ImportFrom):
                if n.level or not n.module or any(x.name == "*" for x in n.names):
                    doute = True
                else:
                    imports.add(n.module.split(".")[0])
            elif not isinstance(n, (ast.Assign, ast.AnnAssign, ast.Pass)) and not (
                    isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)):
                doute = True
            if any(isinstance(x, ast.Call) or (isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load)
                                              and noms.get(x.id)) for x in ast.walk(n)):
                doute = True
        exterieurs = imports - g["arbres"].keys()
        if exterieurs - verrous.keys():
            doute = True
        cadre.extend((nom, verrous.get(nom)) for nom in sorted(exterieurs))
        precedents = 0
        for f in arbre.body:
            if not isinstance(f, FONCTION):
                precedents += 1
                continue
            cle = f"{module}.{f.name}"
            normalisee = copy(f)
            normalisee.name = "_"
            g["signatures"][cle] = _signature(normalisee)
            # Le contexte d'évaluation des défauts dépend de la position de def.
            defauts = [*f.args.defaults, *(v for v in f.args.kw_defaults if v is not None)]
            g["cadres"][cle] = (cadre, precedents if defauts else None)
            if (doute or noms.get(f.name) != cle or f.decorator_list or
                    any(isinstance(n, ast.Call) for v in defauts for n in ast.walk(v)) or
                    any(isinstance(n, ast.Name) and n.id in
                        {"__doc__", "__name__", "__package__", "__file__", "__spec__", "__loader__"}
                        for n in ast.walk(f)) or
                    any(isinstance(n, (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal,
                                       ast.ClassDef, ast.Lambda)) or isinstance(n, FONCTION) and n is not f
                        for n in ast.walk(f))):
                g["doutes"].add(cle)
            # Une valeur importée ou un pointeur de fonction ne constitue pas un appel résolu.
            directs = {id(n.func) for n in ast.walk(f) if isinstance(n, ast.Call)}
            directs.update(id(n.value) for n in ast.walk(f) if isinstance(n, ast.Attribute) and id(n) in directs)
            if any(isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and noms.get(n.id)
                   and id(n) not in directs for n in ast.walk(f)):
                g["doutes"].add(cle)
    for cle, cible, _ in g["inconnus"]:
        if not cible or cible.split(".")[0] not in verrous or cible.split(".")[0] in g["arbres"]:
            g["doutes"].add(cle)
    return g


def _ancrages(carte, pieces, avant, g):
    """Résoudre les nœuds de fonction uniquement sur la révision précise citée."""
    if carte["projet_id"] != avant["projet"]:
        raise ValueError("Carte d'un autre projet")
    noeuds = {n["id"]: n for n in carte["noeuds"]}
    if not noeuds:
        raise ValueError("Carte vide")
    cartographier(carte, pieces.cat, next(iter(noeuds)))
    resultat, appuis = defaultdict(list), defaultdict(list)

    def associer(source):
        nom = source["document"].removesuffix(".py")
        if (source["methode"] == "hypothese" or source["revision"] != g["versions"].get(nom) or
                source["document"] != nom + ".py"):
            return None
        return next((k for k, f in g["fonctions"].items() if f["fichier"] == source["document"]
                     and f["debut"] <= source["ligne"] <= f["fin"]), None)

    dependances = defaultdict(list)
    for r in carte["relations"]:
        dependances[r["de"]].append(r)
    for lien in carte["ancrages"]:
        u = lien["competence_id"]
        noeud = noeuds[lien["noeud_id"]]
        cle = associer(noeud["source"])
        valable = noeud["type"] == "fonction" and cle and associer(lien["source"]) == cle
        resultat[u].append(cle if valable else None)
        # Suivre aussi les dépendances attestées sur la carte qui peuvent ne
        # correspondre à aucun appel direct (configuration, initialisation).
        vus, pile = {lien["noeud_id"]}, [lien["noeud_id"]]
        while pile:
            origine = pile.pop()
            for r in dependances[origine]:
                cible = r["vers"]
                noeud_cible = noeuds[cible]
                fonction = associer(noeud_cible["source"]) if noeud_cible["type"] == "fonction" else None
                if not fonction or not associer(r["source"]):
                    appuis[u].append(None)
                elif cible not in vus:
                    appuis[u].append(fonction)
                if cible not in vus:
                    vus.add(cible)
                    pile.append(cible)
    return resultat, appuis


def _diff(ancien, nouveau):
    a, b = ancien["signatures"], nouveau["signatures"]
    ajouts = sorted(b.keys() - a.keys())
    absents = sorted(a.keys() - b.keys())
    doutes = ancien["doutes"] | nouveau["doutes"]
    directs = {k for k in a.keys() & b.keys() if a[k] != b[k] or ancien["cadres"][k] != nouveau["cadres"][k]}
    candidats = {k: [n for n in ajouts if a[k] == b[n]] for k in absents}
    appelants = defaultdict(set)
    dependances = []
    for g in (ancien, nouveau):
        liens = defaultdict(set)
        for origine, cible, _ in g["liens"]:
            appelants[cible].add(origine)
            liens[origine].add(cible)
        dependances.append(liens)
    x, y = dependances
    directs.update(k for k in a.keys() & b.keys() if x[k] != y[k])

    def propager(ensemble):
        pile = list(ensemble)
        impact = set(ensemble)
        while pile:
            cle = pile.pop()
            for parent in appelants[cle] - impact:
                impact.add(parent)
                pile.append(parent)
        return impact

    impact = propager(directs | set(ajouts) | set(absents))
    incertains = propager(doutes)
    return dict(ajouts=ajouts, absences=absents, candidats=candidats, modifications=sorted(directs),
                dependants=sorted(impact - directs - set(ajouts) - set(absents)),
                incertains=sorted(incertains))


def _concordance(cle, nom, constats, rapports):
    """Le responsable fournit les témoins indépendamment des deux sources."""
    attendu = constats.get("tests_concordants", {}).get(cle)
    preuve = rapports.get(cle)
    if not attendu or not isinstance(preuve, dict) or empreinte_document(preuve) != attendu:
        return False
    if (preuve.get("comparaison") != constats["comparaison"] or preuve.get("avant") != cle or
            preuve.get("apres") != nom):
        return False
    cas = preuve.get("cas")
    return (isinstance(cas, list) and bool(cas) and
            all(isinstance(c, dict) and "entree" in c and "avant" in c and "apres" in c and
                empreinte_document(c["avant"]) == empreinte_document(c["apres"]) for c in cas))


def _decision(cle, a, b, delta, constats, rapports):
    if not a or not b or not cle or cle not in a["fonctions"] or not (a["complet"] and b["complet"]):
        return "attendre_sources", None
    if cle in delta["absences"]:
        if cle in constats.get("retraits", []):
            return "archiver", None
        nom = constats.get("renommages", {}).get(cle)
        candidats = delta["candidats"][cle]
        if (not nom or candidats != [nom] or sum(nom in v for v in delta["candidats"].values()) != 1 or
                a["cadres"][cle] != b["cadres"][nom] or cle in delta["incertains"] or
                nom in delta["incertains"] or not _concordance(cle, nom, constats, rapports)):
            return "reverifier", None
        # Une dépendance modifiée invalide même un corps strictement identique.
        anciens = {v for u, v, _ in a["liens"] if u == cle}
        nouveaux = {v for u, v, _ in b["liens"] if u == nom}
        if anciens != nouveaux or anciens.intersection(delta["modifications"] + delta["dependants"]):
            return "reverifier", nom
        return "conserver", nom
    if cle in delta["modifications"] or cle in delta["dependants"]:
        return "reverifier", cle
    if cle in delta["incertains"]:
        return "attendre_sources", cle
    return "conserver", cle


def migrer_projet(pieces, avant, apres, *, autorise=False, liens=None, carte=None, constats=None, rapports=None):
    """Projection consultative. Les constats séparés viennent de l'hôte, jamais du projet."""
    if autorise is not True:
        raise PermissionError("Lecture des deux versions à autoriser")
    if liens is not None and carte is not None:
        raise ValueError("Employer une seule carte d'ancrage")
    a, b = _etat(avant), _etat(apres)
    versions = [v.get("version") if v else None for v in (avant, apres)]
    delta, comparaison = None, None
    if a and b:
        if avant["projet"] != apres["projet"] or versions[0] == versions[1] and a["empreinte"] != b["empreinte"]:
            raise ValueError("Projet différent ou révision ambiguë")
        comparaison = empreinte_document([a["empreinte"], b["empreinte"]])
        delta = _diff(a, b)
    constats = constats or {}
    if constats:
        if not comparaison or constats.get("comparaison") != comparaison:
            raise ValueError("Constats étrangers à cette comparaison")
        noms, retraits = constats.get("renommages", {}), set(constats.get("retraits", []))
        if (retraits.intersection(noms) or (noms.keys() | retraits) - set(delta["absences"]) or
                len(set(noms.values())) != len(noms)):
            raise ValueError("Décisions de migration contradictoires")
        for cle, preuve in constats.get("tests_concordants", {}).items():
            if (cle not in noms or not isinstance(preuve, str) or len(preuve) != 64 or
                    any(c not in "0123456789abcdef" for c in preuve)):
                raise ValueError("Empreinte du rapport de compatibilité indépendant attendue")
    appuis = {}
    if carte is not None:
        if a:
            liens, appuis = _ancrages(carte, pieces, avant, a)
        else:
            liens = {u: [None] for u in pieces.plan["unites"]}
    liens = liens or {}
    # Vérifier aussi les parents hors objectif. Ils influent sur l'accès,
    # jamais sur les poids ni le dénominateur de la cible.
    objectifs = set(pieces.plan["unites"])
    parents = {c["id"]: c["prerequis"] for c in pieces.cat["competences"]}
    requis = set(objectifs)
    pile = list(requis)
    while pile:
        for parent in parents[pile.pop()]:
            if parent not in requis:
                requis.add(parent)
                pile.append(parent)
    if not isinstance(liens, dict) or carte is None and liens.keys() - requis:
        raise ValueError("Lien hors parcours")
    lignes, unites = {}, pieces.vue["unites"]
    for k in sorted(requis):
        portee = unites[k]["portee"]
        if portee.startswith("projet.") and any(
                v and v.get("projet") != portee[7:] for v in (avant, apres)):
            raise ValueError("Le projet ne correspond pas à la portée de l'unité")
        ancres = liens.get(k, [])
        if not isinstance(ancres, (list, tuple)) or k in liens and not ancres:
            raise ValueError("Liste non vide de fonctions attendue")
        if not ancres and unites[k]["portee"] == "python":
            lignes[k] = dict(decision="conserver", liens=[])
            continue
        if any(cle is not None and not reference(cle) for cle in ancres):
            raise ValueError("Référence de fonction invalide")
        decisions = []
        for ancien in (ancres or [None]):
            action, nouveau = _decision(ancien, a, b, delta, constats, rapports or {})
            decisions.append(dict(avant=ancien, apres=nouveau, decision=action))
        # Une dépendance restante ne peut pas ressusciter une fonction retirée.
        if not all(d["decision"] == "archiver" for d in decisions):
            for ancien in dict.fromkeys(appuis.get(k, [])):
                if ancien not in ancres:
                    action, nouveau = _decision(ancien, a, b, delta, constats, rapports or {})
                    decisions.append(dict(avant=ancien, apres=nouveau, decision=action, dependance=True))
        choix = {d["decision"] for d in decisions}
        action = next(iter(choix)) if len(choix) == 1 else (
            "attendre_sources" if "attendre_sources" in choix else "reverifier")
        if portee.startswith("bibliotheque.") and action == "conserver":
            paquet = portee.split(".", 1)[1]
            verrous = [v.get("dependances", {}).get(paquet) for v in (avant, apres)]
            if not all(verrous):
                action = "attendre_sources"
            elif verrous[0] != verrous[1]:
                action = "reverifier"
        lignes[k] = dict(decision=action, liens=decisions)

    # La dépendance pédagogique n'est pas le graphe d'appels. Un prérequis à
    # réexaminer ne confère pas d'accès à ses suites dans la nouvelle version.
    touches = {k for k, ligne in lignes.items() if ligne["decision"] != "conserver"}
    bloques = dependants_pedagogiques(pieces, touches)
    lignes = {k: v for k, v in lignes.items() if k in objectifs}
    for k, parents in bloques.items():
        lignes[k]["prerequis_a_revoir"] = parents
        if lignes[k]["decision"] == "conserver":
            lignes[k]["decision"] = "attendre_sources" if set(parents) - objectifs else "reverifier"
    actives, archives, projection = {}, [], []
    for k, ligne in lignes.items():
        u = unites[k]
        decision = ligne["decision"]
        conserve = decision == "conserver"
        ligne.update(etat_initial=u["etat"], preuves_historiques=u["preuves"].copy(),
                     preuves_conservees=u["preuves"].copy() if conserve else [])
        if decision == "archiver":
            archives.append(k)
            ligne["etat_actuel"] = "archive"
        else:
            actives[k] = u["poids"]
            ligne["etat_actuel"] = u["etat"] if conserve else "a_reexaminer"
            projection.append(u if conserve else dict(u, etat="non_evalue", evaluee=False))
    revision = sorted(k for k in actives if lignes[k]["decision"] == "reverifier")
    accessibles = set(revision) - bloques.keys() - pieces.vue["diagnostic"]["prerequis_manquants"].keys()
    return dict(perimetre=pieces.vue["empreinte_parcours"], versions=versions,
                empreintes=[v["empreinte"] if v else None for v in (a, b)], comparaison=comparaison,
                analyse="indisponible" if not delta else "statique" if a["complet"] and b["complet"] else "partielle",
                differences=delta, unites=lignes, actives=actives, archives=archives, indicateurs=agreger(projection),
                revalidation=revision, priorites=sorted(accessibles, key=lambda k: (-actives[k], k)),
                en_attente=sorted(k for k in actives if lignes[k]["decision"] == "attendre_sources"))
