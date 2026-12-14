"""Réemploi pédagogique entre projets d'un même apprenant, sans droits de validation."""
from collections import defaultdict

from parcours import NIVEAUX, Pieces
from regles import cle_cible, empreinte_document, empreinte_ouverture
from sources import reference


def _recents(dossiers, autorise, apprenant=None):
    if autorise is not True:
        raise PermissionError("Partage pédagogique non autorisé")
    par_origine = defaultdict(list)
    for d in dossiers:
        if not isinstance(d, Pieces) or not d.journal:
            raise ValueError("Un original vérifié est requis pour chaque source")
        apprenant = apprenant or d.plan["apprenant_id"]
        if d.plan["apprenant_id"] != apprenant:
            raise ValueError("Rapprochement entre apprenants interdit")
        par_origine[d.plan["catalogue_id"]].append(d)
    for groupe in par_origine.values():
        arretes, plans = {}, {}
        for d in groupe:
            h = empreinte_document([d.plan["empreinte_catalogue"], d.journal.data, d.journal.v.registre_ouvertures])
            if arretes.setdefault(d.journal.cutoff, h) != h:
                raise ValueError("Originaux contradictoires au même arrêté")
            ident = d.plan["id"], d.plan["revision"]
            if plans.setdefault(ident, d.plan) != d.plan:
                raise ValueError("Deux périmètres pour la même révision du parcours")
        limite = max(arretes)
        actuels = [d for d in groupe if d.journal.cutoff == limite]
        # Une ancienne cible confirmée du même référentiel peut rester pertinente.
        # Employer exclusivement les décisions de l'arrêté le plus récent.
        dernier = actuels[0]
        registre = dernier.journal.v.registre_ouvertures or {}
        derniers_avis = {empreinte_document(a) for a in registre.get("rectificatifs", [])}
        passages = {empreinte_ouverture(registre, p) for p in registre.get("passages", [])}
        for d in groupe:
            meme_catalogue = d.plan["empreinte_catalogue"] == dernier.plan["empreinte_catalogue"]
            reg = d.journal.v.registre_ouvertures or {}
            for avis in reg.get("rectificatifs", []):
                if (meme_catalogue or avis["empreinte_ouverture"] in passages) and (
                        empreinte_document(avis) not in derniers_avis):
                    raise ValueError("Retrait manquant dans le registre le plus récent")
        perimetre = set().union(*(d.plan["unites"].keys() for d in groupe if
                                   d.plan["empreinte_catalogue"] == dernier.plan["empreinte_catalogue"]))
        yield dernier, perimetre


def _faits(dossiers, autorise, apprenant=None, destination=None):
    if autorise is not True:
        raise PermissionError("Partage pédagogique non autorisé")
    dossiers = list(dossiers)
    recents = list(_recents(dossiers, autorise, apprenant))
    # Les retraits déjà connus restent opposables même si un export plus récent
    # les omet. La destination peut retirer une référence, jamais en apporter.
    sources = dossiers + ([destination] if destination and destination.journal else [])
    exclus = {d.journal.contenus[d.journal.ts[t]["exercice_id"]] for d in sources for t in d.journal.ecartees}
    for d, perimetre in recents:
        j = d.journal
        for k in sorted(perimetre):
            u = j.states.get(k)
            if not (u and j.decisions.get(k) and u["statut"] == "acquise"):
                continue
            co = j.comps[k]
            exercices = [j.ex[j.ts[tid]["exercice_id"]] for tid in u["preuves"]]
            preuves = {j.contenus[ex["id"]] for ex in exercices}
            # Ni accumulation de séries partielles ni récupération d'une copie retirée.
            if not preuves or preuves.intersection(exclus) or len(preuves) != len(u["preuves"]):
                continue
            niveau = min(NIVEAUX.index(c["difficulte"]) for c in [co, *exercices])
            yield dict(cle=cle_cible(co["cible"]), niveau=niveau, preuves=preuves,
                       criteres=sorted(co["criteres_pratiques"]), origine=d.plan["catalogue_id"])


def profil_global(dossiers, *, autorise=False):
    """Vue locale recalculable. Les références de contenu restent dans l'espace source."""
    acquis, references = {}, set()
    for fait in _faits(dossiers, autorise):
        portee, notion, capacite = fait["cle"]
        if portee != "python":
            continue
        cle = notion, capacite
        fiche = acquis.setdefault(cle, dict(niveau=0, preuves=set()))
        fiche["niveau"] = max(fiche["niveau"], fait["niveau"])
        fiche["preuves"].update(fait["preuves"])
        references.update(fait["preuves"])
    return dict(nature="synthese_consultative", contenus_distincts=len(references),
                python=[dict(notion_id=n, capacite=c, niveau=NIVEAUX[i["niveau"]], references=sorted(i["preuves"]))
                        for (n, c), i in sorted(acquis.items())])


def transferer(dossiers, destination, *, autorise=False, contextes_confirmes=(),
               versions_sources=None, versions_cibles=None):
    """Seule cette vue minimale peut accompagner le parcours de destination."""
    if not isinstance(destination, Pieces):
        raise ValueError("Cible vérifiée nécessaire")
    faits = list(_faits(dossiers, autorise, destination.plan["apprenant_id"], destination))
    if not isinstance(contextes_confirmes, (list, tuple, set, frozenset)):
        raise ValueError("Énumérer les contextes confirmés")
    versions_sources, versions_cibles = versions_sources or {}, versions_cibles or {}
    if set(contextes_confirmes) - destination.plan["unites"].keys():
        raise ValueError("Contexte étranger au parcours")
    competences = {c["id"]: c for c in destination.cat["competences"]}
    conseils = {}
    for k in sorted(destination.plan["unites"]):
        co = competences[k]
        cible = cle_cible(co["cible"])
        portee = cible[0]
        if portee.startswith("projet."):
            conseils[k] = "verifier_localement"
            continue
        correspondances = [f for f in faits if f["cle"] == cible]
        if not correspondances:
            conseils[k] = "diagnostic_cible" if any(f["cle"][1:] == cible[1:] for f in faits) else "aucun_transfert"
            continue
        fiables = [f for f in correspondances if f["criteres"] == sorted(co["criteres_pratiques"])
                   and f["niveau"] >= NIVEAUX.index(co["difficulte"])]
        if not fiables or k not in contextes_confirmes:
            conseils[k] = "tester_transfert"
        elif portee == "python":
            conseils[k] = "rappel_bref_puis_application"
        else:
            version = versions_cibles.get(portee)
            compatible = reference(version) and any(
                versions_sources.get(f["origine"], {}).get(portee) == version for f in fiables)
            conseils[k] = "rappel_et_controle_local" if compatible else "verifier_version_et_usage"
    return dict(conseils=conseils, validations_importees=0, preuves_ajoutees=0)
