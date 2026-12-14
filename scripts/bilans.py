"""Reprise d'une séance et écarts observés, sans recopier les réponses ni le code."""

from copy import deepcopy

from contrats import prerequis_exercice
from moteur import ETAPES
from parcours import agreger, comparer_cibles
from migration import migrer_projet
from personnalisation import tendances
from revisions import calendrier
from suivi import instant, passage_seance, position, protection_passage


def reprise(pieces):
    j = pieces.journal
    if not j:
        return dict(action="historique_indisponible")
    garde = protection_passage(j)
    if garde:
        return garde
    visites = sorted(j.data["seances"], key=lambda s: instant(s["debut"]))
    if not visites:
        return dict(action="point_inconnu")
    s = visites[-1]
    if any(instant(v["debut"]) == instant(s["debut"]) or "fin" not in v
           or instant(v["fin"]) > instant(s["debut"]) for v in visites[:-1]):
        return dict(action="point_ambigu")
    resultat = dict(seance=s["id"], statut=s["statut"])
    # Le dernier travail prime sur les consignes en texte libre de l'archive.
    essais = [j.ts[tid] for tid in s["tentatives"]]
    t = max(essais, key=position) if essais else None
    if t and t["id"] in j.ecartees:
        return dict(**resultat, action="revoir_rectification")
    if s.get("statut_evaluation") == "soumise" and s["statut"] != "terminee":
        pid = passage_seance(j, s)
        return dict(**resultat, passage=pid, action="restituer_apres_remise",
                    version=j.regles[pid]["version"])
    if s["statut"] == "terminee":
        return dict(**resultat, action="suite_du_parcours",
                    unite=pieces.vue["diagnostic"]["prochaine_unite"])
    # Un point explicite peut déjà viser l’exercice suivant. Ne pas lui
    # attribuer la correction, l’aide ni le temps d’un exercice terminé.
    courant = s.get("exercice_id")
    if t and courant and t["exercice_id"] != courant:
        if t["remise"] != "abandonnee" and not t["correction_vue"]:
            return dict(**resultat, action="point_ambigu")
        t = max((x for x in essais if x["exercice_id"] == courant), key=position, default=None)
        if t and t["id"] in j.ecartees:
            return dict(**resultat, action="revoir_rectification")
    cibles = set(pieces.plan["unites"])
    concernees = {s["competence_id"]} if s.get("competence_id") else set()
    if not courant and t:
        courant = t["exercice_id"]
    requis = set()
    if courant:
        concernees.update(j.v.objectifs_admis(j.ex[courant]))
        requis.update(prerequis_exercice(j.ex[courant], j.comps))
    if "cours_id" in s:
        cours = j.v.index["cours"][s["cours_id"]]
        concernees.update(cours["competences"])
        requis.update(cours["prerequis"])
    if concernees - cibles:
        return dict(**resultat, action="objectif_modifie")
    if any(not j.decisions.get(p) for p in requis):
        return dict(**resultat, action="revoir_prerequis")
    if concernees.intersection(pieces.vue["diagnostic"]["prerequis_manquants"]):
        return dict(**resultat, action="revoir_prerequis")
    if t:
        # Une aide en révision peut être consignée sans indice numéroté.
        # L'autonomie du journal ne certifie pas les conditions hors du fil.
        aides = {r["competence_id"]: r.get("aide") for r in j.data["revisions"]
                 if r.get("tentative_id") == t["id"] and ("aide" in r or r["resultat"] == "aidee")}
        resultat.update(tentative=t["id"], exercice=t["exercice_id"], version=t["exercice_version"],
                        indices=list(t["indices_vus"]), correction_vue=t["correction_vue"],
                        rappel_immediat=t.get("rappel_immediat"), aide_signalee=t["id"] in j.aides,
                        aides_revision=aides, autonomie_consignee=t["autonome"], aide_exterieure=None)
        if t["remise"] == "abandonnee":
            return dict(**resultat, action="nouvelle_variante")
        if t["remise"] == "finale" and not t["correction_vue"]:
            return dict(**resultat, action="verifier_retour_sur_remise")
    else:
        for champ in ("exercice_id", "exercice_version", "cours_id", "competence_id"):
            if champ in s:
                resultat[champ] = s[champ]
    # Seuls des repères connus peuvent passer de l'archive à la prochaine consigne.
    reperes = {*ETAPES, "utilité", "mécanisme", "exemple résolu", "lecture", "prédiction", "prediction", "hypothèse", "explication",
               "problème", "exemple", "compréhension",
               "réponse", "correction", "diagnostic", "bilan"}
    etape = s.get("etape")
    return dict(**resultat, action="reprendre_etape", etape=etape if etape in reperes else None,
                cibles=sorted(concernees))


def evolution(avant, apres):
    """Comparer un historique continu sur les seules unités de poids inchangé."""
    if not avant or not avant.journal or not apres.journal:
        return dict(motif="historique_insuffisant")
    a, b = avant.plan, apres.plan
    if a["apprenant_id"] != b["apprenant_id"]:
        raise ValueError("Comparaison entre apprenants interdite")
    j, k = avant.journal, apres.journal
    if a["id"] != b["id"] or a["empreinte_catalogue"] != b["empreinte_catalogue"]:
        return dict(motif="referentiel_different")
    if j.cutoff >= k.cutoff:
        return dict(motif="chronologie_insuffisante")
    if a == b:
        variations = dict(stables=sorted(a["unites"]), ajoutees=[], retirees=[], reponderees=[])
    else:
        variations = comparer_cibles(a, b, apres.cat)
    commun = variations["stables"]
    if not commun:
        return dict(motif="aucune_cible_stable", perimetre=variations)
    terminees = {s["id"]: s for s in j.data["seances"] if s["statut"] == "terminee" or
                 s["statut"] == "interrompue" and "fin" in s}
    suivantes = {s["id"]: s for s in k.data["seances"]}
    connues = {s["id"] for s in j.data["seances"]}
    if (not connues.issubset(suivantes) or
            any(suivantes.get(i) != s for i, s in terminees.items()) or
            any(suivantes[s["id"]]["debut"] != s["debut"] or
                suivantes[s["id"]] != s and "fin" in suivantes[s["id"]] and
                instant(suivantes[s["id"]]["fin"]) <= j.cutoff or
                set(s.get("abordees", ())) - set(suivantes[s["id"]].get("abordees", ())) or
                set(s["tentatives"]) - set(suivantes[s["id"]]["tentatives"])
                for s in j.data["seances"]) or
            any(i not in connues and instant(s["debut"]) <= j.cutoff for i, s in suivantes.items()) or
            any(k.ts.get(i) != t for i, t in j.ts.items()) or
            any(k.results.get(i) != r for i, r in j.results.items()) or
            any(position(k.ts[i])[0] <= j.cutoff for i in k.ts.keys() - j.ts.keys())):
        return dict(motif="historique_non_comparable", perimetre=variations)
    if j.rectification != k.rectification:
        return dict(motif="rectification", perimetre=variations)
    ancien, actuel = (d.vue["unites"] for d in (avant, apres))
    ajouts = sorted({t for u in commun for t in actuel[u]["observations"] if t not in j.ts})
    nouveaux = sorted({t for u in commun for t in actuel[u]["preuves"] if t not in ancien[u]["preuves"]})
    if any(ancien[u]["preuves"] == actuel[u]["preuves"] and
           (ancien[u]["etat"] != actuel[u]["etat"] or
            ancien[u]["decisions_sur_pieces"] != actuel[u]["decisions_sur_pieces"])
           for u in commun if ancien[u]["preuves"]):
        return dict(motif="regle_modifiee", perimetre=variations)
    if (any(t not in ajouts for t in nouveaux) or
            any(set(ancien[u]["preuves"]) - set(actuel[u]["preuves"]) for u in commun)):
        return dict(motif="preuves_reclassees", perimetre=variations)
    return dict(motif="comparable", perimetre=variations, nouvelles_tentatives=ajouts,
                nouvelles_preuves=nouveaux, avant=agreger([ancien[u] for u in commun]),
                apres=agreger([actuel[u] for u in commun]))


def bilan(pieces, choix=None, *, avant=None, reglages=None, migration=None, protection=None):
    if protection and protection.statut in {"ouverte", "suspendue"}:
        return dict(mode="protege", reprise=dict(action="attendre_sans_retour"))
    choix = choix or {}
    mode = choix.get("bilan", "court")
    point = reprise(pieces)
    if "sans_retour" in point["action"]:
        return dict(mode="protege", reprise=point)
    if migration is not None:
        etat = migrer_projet(pieces, **migration)
        point = dict(action="verifier_version_avant_reprise")
        if mode == "aucun" or not pieces.journal:
            return dict(mode="aucun", reprise=point)
        return deepcopy(dict(mode=mode, reprise=point, projection="provisoire",
                    maitrise=etat["indicateurs"]["maitrise"], couverture=etat["indicateurs"]["couverture"],
                    a_revoir=etat["priorites"][:1], **({"migration": etat} if mode == "detaille" else {})))
    if mode == "aucun" or not pieces.journal:
        return dict(mode="aucun", reprise=point)
    vue = pieces.vue
    agenda = calendrier(pieces)
    resume = dict(mode=mode, reprise=point, a_revoir=agenda["dues"][:1],
                  maitrise=vue["global_parcours"]["maitrise"], couverture=vue["global_parcours"]["couverture"])
    if mode == "court":
        return deepcopy(resume)
    if mode != "detaille":
        raise ValueError("Bilan inconnu")
    options = dict(reglages=reglages) if reglages else {}
    detail = dict(**resume, indicateurs=vue["global_parcours"], domaines=vue["domaines"],
                etudiees={k: u["etat"] for k, u in vue["unites"].items()
                          if u["etat"] not in {"non_evalue", "hors_objectif"}},
                priorite=vue["diagnostic"]["prochaine_unite"], obstacles=vue.get("difficultes", []),
                rectification=vue.get("rectification"), revisions=agenda,
                progression=evolution(avant, pieces), observations=tendances(pieces, choix, **options))
    return deepcopy(detail)
