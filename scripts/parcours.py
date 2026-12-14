"""Cibles, diagnostic et progression. Aucun accès réseau, stockage, ou verdict tiré d’un profil."""
from collections import defaultdict
from copy import deepcopy

from contrats import confidentialite, forme
from regles import VERSION_CIBLES, empreinte_document
from suivi import position
from verifier_liens import Verification


OBJECTIFS = {
    "python": ("comprehension", "explication", "prediction", "modification", "ecriture", "debogage"),
    "comprendre_application": ("comprehension", "prediction", "explication", "architecture"),
    "creer_application": ("architecture", "modification", "ecriture", "debogage"),
    "deboguer": ("prediction", "debogage", "modification"),
    "examen": ("comprehension", "explication", "prediction"),
    "soutenance": ("comprehension", "explication", "prediction", "architecture"),
    "notion": ("comprehension", "prediction"),
    "optimiser": ("comprehension", "optimisation"),
}
NIVEAUX = ("debutant", "intermediaire", "avance")
ETATS = ("hors_objectif", "non_evalue", "decouvert", "en_cours", "fragile", "maitrise")
REPLIS = {
    "lecture": "demander un extrait autorisé",
    "python": "tracer à la main sans annoncer une exécution",
    "analyse": "borner le raisonnement aux sources accessibles",
    "ordinateur": "décrire une manipulation à effectuer soi-même",
    "visuels": "fournir une trace ou un tableau textuel",
    "stockage": "remettre une fiche copiable sans promettre de sauvegarde",
}


def moyens(disponibles=None, autorises=(), verifies=(), isolation=False, *, absents=()):
    """Synthèse des constats de l’hôte pour une opération, jamais des droits importés."""
    def noms(valeurs):
        if valeurs is None:
            return set()
        if isinstance(valeurs, dict):
            return {k for k, v in valeurs.items() if v is True}
        if isinstance(valeurs, (set, frozenset, list, tuple)):
            return set(valeurs)
        raise ValueError("Énumérer explicitement les moyens constatés")

    disponibles, autorises, verifies, absents = map(noms, (disponibles, autorises, verifies, absents))
    resultat = {}
    for nom, repli in REPLIS.items():
        if nom in absents:
            statut = "indisponible"
        elif nom not in disponibles:
            statut = "inconnu"
        elif nom not in autorises:
            statut = "non_autorise"
        elif nom == "python" and isolation is not True:
            statut = "isolation_non_etablie"
        elif nom not in verifies:
            statut = "a_verifier"
        else:
            statut = "verifie"
        resultat[nom] = {"etat": statut, "repli": repli if statut != "verifie" else None}
    return resultat


def exiger(type_doc, doc):
    nom = "profil" if type_doc == "parcours" else type_doc
    if not isinstance(doc, dict) or doc.get("type") != type_doc or forme(nom, doc):
        raise ValueError(f"{type_doc} incompatible avec le schéma")
    if confidentialite(doc):
        raise ValueError("Données confidentielles reconnaissables")
    if type_doc == "suivi" and not doc["conservation_code"] and any(
            {"code", "modifications"} & t.keys() for t in doc["tentatives"]):
        raise ValueError("Code non autorisé dans le journal")


def catalogue_verifie(cat):
    exiger("catalogue", cat)
    if cat["schema_version"] != VERSION_CIBLES:
        raise ValueError("Calcul par capacité réservé au contrat 3.0.0")
    v = Verification(cat)
    v.catalogue_public()
    if v.erreurs:
        raise ValueError("Catalogue incohérent ou parcours irréalisable")
    return v


def proposer(cat, apprenant_id, objectifs, *, capacites=None, notion_id=None, niveau=None,
             diagnostic="progressif", identifiant="parcours", revision=1, poids=None):
    """Préparer une proposition modifiable. Aucun acquis et aucune permission ne sont créés."""
    v = catalogue_verifie(cat)
    buts = sorted(set(objectifs))
    if not buts or set(buts) - OBJECTIFS.keys():
        raise ValueError("Préciser un objectif connu")
    if capacites is None:
        capacites = {cap for but in buts for cap in OBJECTIFS[but]}
    caps = sorted(set(capacites))
    eligibles = {k for k, c in v.index["competences"].items()
                 if c["cible"]["capacite"] in caps
                 and (notion_id is None or c["cible"]["notion_id"] == notion_id)}
    unites = dict.fromkeys(sorted(eligibles), 1) if poids is None else dict(sorted(poids.items()))
    if set(unites) - eligibles:
        raise ValueError("Capacité hors cible ou inconnue")
    plan = dict(type="parcours", schema_version="1.0.0", id=identifiant, revision=revision,
                apprenant_id=apprenant_id, catalogue_id=cat["catalogue_id"],
                catalogue_version=cat["catalogue_version"], empreinte_catalogue=empreinte_document(cat),
                objectifs=buts, capacites=caps, diagnostic=diagnostic, unites=unites)
    if niveau is not None:
        plan["niveau_declare"] = niveau
    if notion_id is not None:
        plan["notion_id"] = notion_id
    exiger("parcours", plan)
    return plan


def verifier_plan(plan, cat):
    exiger("parcours", plan)
    v = catalogue_verifie(cat)
    if (plan["empreinte_catalogue"] != empreinte_document(cat) or
            any(plan[k] != cat[k] for k in ("catalogue_id", "catalogue_version"))):
        raise ValueError("Révision de catalogue différente de la cible")
    for k in plan["unites"]:
        cible = v.index["competences"].get(k, {}).get("cible")
        if (not cible or cible["capacite"] not in plan["capacites"] or
                ("notion_id" in plan and cible["notion_id"] != plan["notion_id"])):
            raise ValueError("Unité hors objectif")
    return v


def comparer_cibles(ancienne, nouvelle, catalogue):
    """Délimiter la partie comparable. Cette opération ne transfère aucun acquis."""
    for plan in (ancienne, nouvelle):
        verifier_plan(plan, catalogue)
    if (any(ancienne[k] != nouvelle[k] for k in ("apprenant_id", "id")) or
            ancienne["revision"] >= nouvelle["revision"]):
        raise ValueError("Deux révisions successives du même parcours sont nécessaires")
    avant, apres = ancienne["unites"], nouvelle["unites"]
    commun = avant.keys() & apres.keys()
    return dict(avant=avant.copy(), apres=apres.copy(),
                stables=sorted(k for k in commun if avant[k] == apres[k]),
                reponderees=sorted(k for k in commun if avant[k] != apres[k]),
                retirees=sorted(avant.keys() - apres.keys()), ajoutees=sorted(apres.keys() - avant.keys()))


def ratio(num, den):
    """Entiers exacts et pourcentage arrondi une fois, au centième supérieur en cas d’égalité."""
    if not 0 <= num <= den:
        raise ValueError("Rapport hors bornes")
    centiemes = (20000*num + den) // (2*den) if den else None
    return {"numerateur": num, "denominateur": den,
            "pourcentage": centiemes/100 if den else None}


def agreger(unites):
    actives = [u for u in unites if u["etat"] != "hors_objectif"]
    total = sum(u["poids"] for u in actives)

    def mesure(test):
        return ratio(sum(u["poids"] for u in actives if test(u)), total)
    return {
        "couverture": mesure(lambda u: u["etat"] != "non_evalue"),
        "evaluation": mesure(lambda u: u["evaluee"]),
        "validation": mesure(lambda u: u["etat"] in {"fragile", "maitrise"}),
        "maitrise": mesure(lambda u: u["etat"] == "maitrise"),
        "sans_mesure": sorted(u["id"] for u in actives if not u["evaluee"]),
    }


def etat_notion(etats):
    cibles = set(etats) - {"hors_objectif"}
    if not cibles:
        return "hors_objectif"
    if cibles == {"maitrise"}:
        return "maitrise"
    if cibles <= {"fragile", "maitrise"}:
        return "fragile"
    if cibles.intersection({"en_cours", "fragile", "maitrise"}):
        return "en_cours"
    return "decouvert" if "decouvert" in cibles else "non_evalue"


def _unites(plan, v, journal):
    abordees, essais, mesures = defaultdict(set), defaultdict(set), set()
    if journal:
        for seance in journal.data["seances"]:
            for cle in seance.get("abordees", []):
                abordees[cle].add(seance["id"])
        for t in journal.ts.values():
            if (t["id"] in journal.ecartees or
                    "passage_id" in t and t["passage_id"] not in journal.documented):
                continue
            ex = journal.ex[t["exercice_id"]]
            for cle in v.objectifs_admis(ex):
                if "evaluation_id" in t and cle not in journal.evals[t["evaluation_id"]]["competences"]:
                    continue
                essais[cle].add(t["id"])
                if (t["remise"] == "finale" and "score" in t and
                        ("passage_id" not in t or t["passage_id"] in journal.documented)):
                    mesures.add(cle)
    resultat = {}
    for k, co in sorted(v.index["competences"].items()):
        poids = int(plan["unites"].get(k, 0))
        preuves, justification = [], []
        if not poids:
            etat = "hors_objectif"
        elif journal and journal.decisions.get(k):
            state = journal.states[k]
            etat = "maitrise" if state["statut"] == "acquise" else "fragile"
            preuves = sorted(state["preuves"])
            for tid in preuves:
                t = journal.ts[tid]
                seuils = journal.competence_limits(t, k)
                justification.append(dict(
                    tentative=tid, passage=t["passage_id"], date=t["date"], score=str(t["score"]),
                    contexte=journal.ex[t["exercice_id"]]["contexte_id"],
                    seuils={nom: str(journal.seuil_effectif(t, k, seuils, nom)) for nom in
                            ("fragile", "acquise", "preuves_min")}))
        elif essais[k]:
            etat = "en_cours"
        elif abordees[k]:
            etat = "decouvert"
        else:
            etat = "non_evalue"
        resultat[k] = dict(id=k, **co["cible"], domaine=co["branche"], etat=etat, poids=poids,
                           evaluee=bool(poids and k in mesures), preuves=preuves,
                           decisions_sur_pieces=justification,
                           observations=sorted(essais[k]) if poids else [],
                           seances=sorted(abordees[k]) if poids else [])
    return resultat


def _indicateurs(unites, journal):
    # Une synthèse ne compte qu’une fois au niveau global pour l’autonomie.
    finales = {k for u in unites for k in u["observations"]
               if journal and journal.ts[k]["remise"] == "finale"}
    autonomes = {k for k in finales if journal.autonome(journal.ts[k])}
    cibles = {u["id"]: u["observations"] for u in unites if u["poids"]}
    controles = {}
    sans_mesure = set()
    if journal:
        for rev in journal.data["revisions"]:
            cle = rev["competence_id"]
            t = journal.ts.get(rev.get("tentative_id"))
            if cle not in cibles:
                continue
            if (not t or t["id"] not in finales or t["id"] not in cibles[cle] or
                    not journal.revision_distincte(t, cle) or
                    not any(journal.day(instant) < journal.day(position(t["debut"])[0])
                            for instant, _ in journal.decisions.get(cle, []))):
                sans_mesure.add((cle, rev["date"], rev.get("tentative_id", "")))
                continue
            controles[cle, t["id"]] = rev["resultat"] == "autonome"
    return {"autonomie": ratio(len(autonomes), len(finales)),
            "retention": ratio(sum(controles.values()), len(controles)),
            "controles_differes": [dict(unite=k, tentative=tid, date=journal.ts[tid]["date"],
                                       reussite_autonome=oui)
                                    for (k, tid), oui in sorted(controles.items())],
            "revisions_non_mesurables": len(sans_mesure)}


def dependants_pedagogiques(pieces, a_revoir):
    """Prérequis directs affectés, y compris au-delà d'une unité hors cible."""
    if not a_revoir:
        return {}
    enfants = defaultdict(list)
    for c in pieces.cat["competences"]:
        for p in c["prerequis"]:
            enfants[p].append(c["id"])
    vus = set(a_revoir)
    pile = list(vus)
    bloques = defaultdict(set)
    while pile:
        parent = pile.pop()
        for enfant in enfants[parent]:
            if enfant in pieces.plan["unites"]:
                bloques[enfant].add(parent)
            if enfant not in vus:
                vus.add(enfant)
                pile.append(enfant)
    return {k: sorted(v) for k, v in bloques.items()}


def _diagnostic(plan, v, journal, unites):
    comps = v.index["competences"]
    connus = {k for k in comps if journal and journal.decisions.get(k)}
    a_voir = sorted(set(plan["unites"]) - connus)
    bloques = {k: sorted(set(comps[k]["prerequis"]) - connus) for k in a_voir}
    bloques = {k: manque for k, manque in bloques.items() if manque}
    niveaux = [NIVEAUX.index(comps[k]["difficulte"]) for k in connus if k in plan["unites"]]
    estime = NIVEAUX[max(niveaux)] if niveaux else None
    niveau = estime or plan.get("niveau_declare", "debutant")
    # Tendance indicative uniquement. Le niveau d’entrée ne vaut jamais décision.
    vues = {tid for u in unites.values() for tid in u["observations"]}
    essais = sorted((journal.ts[k] for k in vues if journal.ts[k]["remise"] == "finale"), key=position)
    origine = "validations" if estime else "declaration" if "niveau_declare" in plan else "point_de_depart"
    if len(essais) >= 2 and all(t["resultat"] == "echec" or not journal.autonome(t) for t in essais[-2:]):
        niveau = NIVEAUX[max(0, NIVEAUX.index(niveau) - 1)]
        origine = "deux_difficultes"
    elif len(essais) >= 2 and all(journal.autonome(t) and t["resultat"] == "reussite" and
                                  t.get("score", 0) >= 90 for t in essais[-2:]):
        if any(comps[k]["difficulte"] == niveau for k in connus if k in plan["unites"]):
            niveau = NIVEAUX[min(len(NIVEAUX)-1, NIVEAUX.index(niveau) + 1)]
            origine = "deux_reussites_et_validation"
    candidats = set(a_voir) - bloques.keys()

    def priorite(k):
        difficulte = NIVEAUX.index(comps[k]["difficulte"])
        return (abs(difficulte - NIVEAUX.index(niveau)), -unites[k]["poids"], k)

    prochaine = min(candidats, key=priorite) if candidats else None
    action = None
    if prochaine:
        action = "positionnement_court" if plan["diagnostic"] == "rapide" else "observation_en_activite"
    return dict(mode=plan["diagnostic"], niveau_declare=plan.get("niveau_declare"),
                difficulte_suggeree=niveau, fondement=origine, finales_observees=len(essais),
                prochaine_action=action,
                plus_haut_niveau_valide=estime, prochaine_unite=prochaine, prerequis_manquants=bloques,
                capacites_sans_unite=sorted(set(plan["capacites"]) -
                                           {unites[k]["capacite"] for k in plan["unites"]}))


def progression(plan, cat, suivi=None, ouvertures=None, *, empreinte_confirmee=None, empreinte_dossier=None):
    """Originaux contrôlés par l’hôte uniquement. Un profil importé ne fournit pas de décision."""
    return Pieces(plan, cat, suivi, ouvertures, empreinte_confirmee=empreinte_confirmee,
                  empreinte_dossier=empreinte_dossier).vue


class Pieces:
    """Dossier vérifié pour un calcul local. Ne jamais le désérialiser depuis un profil."""

    def __init__(self, plan, cat, suivi=None, ouvertures=None, *, empreinte_confirmee=None,
                 empreinte_dossier=None):
        # Le dossier vérifié ne doit pas suivre les mutations ultérieures des objets de l'appelant.
        plan, cat, suivi, ouvertures = deepcopy((plan, cat, suivi, ouvertures))
        if empreinte_dossier is not None and empreinte_document([cat, suivi, ouvertures]) != empreinte_dossier:
            raise ValueError("Écart avec les originaux confirmés hors du profil")
        v = verifier_plan(plan, cat)
        empreinte = empreinte_document(plan)
        if empreinte_confirmee is not None and empreinte != empreinte_confirmee:
            raise ValueError("Cible différente du périmètre confirmé")
        journal = None
        if ouvertures is not None and suivi is None:
            raise ValueError("Registre sans suivi")
        if suivi is not None:
            if empreinte_confirmee is None:
                raise ValueError("Fournir l’empreinte du parcours retenu indépendamment")
            exiger("suivi", suivi)
            if plan["apprenant_id"] != suivi["apprenant_id"]:
                raise ValueError("Apprenant différent")
            if ouvertures is not None:
                exiger("ouvertures", ouvertures)
                # En reprise suspendue, une version divergente conduit au verrou « vérifier ».
                suspendus = {s.get("passage_id") for s in suivi["seances"]
                             if s.get("statut_evaluation") in {"interrompue", "en_cours"}}
                v.registre(ouvertures, suspendus=suspendus)
            journal = v.suivi(suivi)
            if v.erreurs:
                raise ValueError("Dossier incohérent ou incomplet. Vérifier les pièces avant tout calcul.")
        self.plan, self.cat, self.journal = plan, cat, journal
        self.vue = _projection(plan, v, journal, empreinte)


def _projection(plan, v, journal, empreinte):
    unites = _unites(plan, v, journal)
    domaines, notions, capacites = defaultdict(list), defaultdict(list), defaultdict(list)
    for u in unites.values():
        domaines[u["domaine"]].append(u)
        capacites[u["capacite"]].append(u)
        notions[u["portee"], u["notion_id"]].append(u["etat"])

    def bilan(lignes):
        return {**agreger(lignes), **_indicateurs(lignes, journal)}
    details = {}
    if journal and journal.rectification:
        details["rectification"] = journal.rectification
    if journal and journal.difficultes:
        details["difficultes"] = [d for d in journal.difficultes if d["unite"] in plan["unites"]]
    return dict(**details, empreinte_parcours=empreinte, revision=int(plan["revision"]),
                nature="sur_pieces" if journal else "proposition_sans_mesure",
                global_parcours=bilan(list(unites.values())),
                domaines={k: bilan(d) for k, d in sorted(domaines.items())},
                capacites={k: bilan(d) for k, d in sorted(capacites.items())},
                notions=[dict(portee=p, notion_id=n, etat=etat_notion(etats)) for (p, n), etats in sorted(notions.items())],
                unites=unites, diagnostic=_diagnostic(plan, v, journal, unites))


def cartographier(carte, cat, depart):
    """Explorer les dépendants vérifiés sans avaliser les hypothèses ni exécuter des sources."""
    exiger("carte", carte)
    v = catalogue_verifie(cat)
    if any(carte[k] != cat[k] for k in ("catalogue_id", "catalogue_version")):
        raise ValueError("Carte d’un autre catalogue")
    noeuds = {n["id"]: n for n in carte["noeuds"]}
    if len(noeuds) != len(carte["noeuds"]) or depart not in noeuds:
        raise ValueError("Nœud inconnu ou répété")
    verifies = {k for k, n in noeuds.items() if n["source"]["methode"] != "hypothese"}
    inverse = defaultdict(set)
    relations = set()
    for r in carte["relations"]:
        de, vers = r["de"], r["vers"]
        lien = (de, vers, r["nature"])
        if de not in noeuds or vers not in noeuds or lien in relations:
            raise ValueError("Relation inconnue ou dupliquée")
        relations.add(lien)
        if r["source"]["methode"] != "hypothese" and {de, vers} <= verifies:
            inverse[vers].add(de)
    impact, a_visiter = set(), [depart] if depart in verifies else []
    while a_visiter:
        cle = a_visiter.pop()
        if cle not in impact:
            impact.add(cle)
            a_visiter.extend(inverse[cle] - impact)
    unites, ancrages = set(), set()
    for lien in carte["ancrages"]:
        paire = lien["noeud_id"], lien["competence_id"]
        if paire in ancrages:
            raise ValueError("Ancrage répété")
        ancrages.add(paire)
        if lien["noeud_id"] not in noeuds or lien["competence_id"] not in v.index["competences"]:
            raise ValueError("Ancrage hors carte ou hors catalogue")
        if lien["noeud_id"] in impact and lien["source"]["methode"] != "hypothese":
            unites.add(lien["competence_id"])
    return {"a_verifier": sorted(noeuds.keys() - verifies),
            "relations_incertaines": sum(r["source"]["methode"] == "hypothese" or
                                        not {r["de"], r["vers"]} <= verifies for r in carte["relations"]),
            "ancrages_incertains": sum(r["source"]["methode"] == "hypothese" or
                                      r["noeud_id"] not in verifies for r in carte["ancrages"]),
            "dependants_et_point_initial": sorted(impact),
            "unites_a_examiner": sorted(unites),
            "prerequis": {k: sorted(v.index["competences"][k]["prerequis"]) for k in sorted(unites)}}
