"""Révisions par capacité, en jours locaux. Le calendrier ne délivre aucun acquis."""
from collections import defaultdict
from datetime import date, timedelta

from parcours import NIVEAUX


def avancer(palier, resultat, nombre, aide=None):
    """Un indice de syntaxe conserve le niveau. Redonner la stratégie le réduit."""
    if (type(palier) is not int or type(nombre) is not int or not 0 <= palier < nombre or
            resultat not in {"autonome", "echec", "aidee", "partielle", "immediat_ou_inconnu"} or
            aide not in {None, "syntaxe", "methode"} or resultat == "autonome" and aide):
        raise ValueError("Événement de révision incohérent")
    if resultat == "echec":
        return 0
    if aide == "methode":
        return max(0, palier - 1)
    if resultat == "autonome" and aide is None:
        return min(nombre - 1, palier + 1)
    return palier


def _echeance(base, jours):
    if jours > (date.max - base).days:
        raise ValueError("Échéance hors des dates prises en charge")
    return base + timedelta(days=jours)


def _etat(j, cle, evenements, choix):
    validation = max(j.decisions[cle])
    base = j.day(validation[0])
    intervalles = [int(n) for n in j.data["intervalles_jours"]]
    palier, historique = 0, []
    # Une date seule ne suffit pas pour observer une récupération personnelle.
    for t, r, jour, resultat in j.revisions_datees(cle, evenements):
        aide = r.get("aide")
        avant = palier
        palier = avancer(avant, resultat, len(intervalles), aide)
        if resultat != "immediat_ou_inconnu":
            base = jour
        historique.append(dict(tentative=t["id"], jour=jour.isoformat(), origine=r["origine"],
                               resultat=resultat, aide=aide, avant=avant, apres=palier))
    derniere = j.states[cle].get("derniere_utilisation")
    touchee = any(cle in j.v.objectifs_admis(j.ex[j.ts[tid]["exercice_id"]]) for tid in j.ecartees)
    if derniere and not touchee:
        base = max(base, date.fromisoformat(derniere))
    aujourd_hui = j.day(j.cutoff)
    mode = choix.get("mode", "automatique")
    suspendu = choix.get("suspendu_jusqu_au") if mode == "suspendu" else None
    masque = mode == "desactive" or (suspendu is not None and aujourd_hui <= date.fromisoformat(suspendu))
    delai = intervalles[palier]
    normale = _echeance(base, delai)
    if mode == "renforce":
        delai = intervalles[palier - 1] if palier else 1
    cible = _echeance(base, delai)
    ecart = (aujourd_hui - cible).days
    dernier = next((h for h in reversed(historique) if h["resultat"] != "immediat_ou_inconnu"), {})
    cibler = dernier.get("resultat") == "echec" and dernier["jour"] == base.isoformat()
    obsolete = bool(choix and (choix["palier"] != palier or choix["date_base"] != base.isoformat()))
    return dict(unite=cle, mode=mode, palier=palier, reprise_ciblee=bool(cibler and not masque),
                rappel_a_actualiser=obsolete, base=base.isoformat(), historique=historique,
                echeance_normale=normale.isoformat(), echeance=cible.isoformat(), retard_jours=max(0, ecart),
                suspendu_jusqu_au=suspendu, masquee=masque, due=not masque and ecart >= 0)


def calendrier(pieces):
    """Rejouer les originaux après rectification. Aucun transfert depuis une archive."""
    j = pieces.journal
    if j is None:
        return dict(date_locale=None, rappels=[], dues=[], sans_trace=[])
    par_unite = defaultdict(list)
    sans_trace = set()
    for r in j.data["revisions"]:
        cle = r["competence_id"]
        t = j.ts.get(r.get("tentative_id"))
        if t and t["id"] not in j.ecartees:
            par_unite[cle].append((t, r))
        elif not t and cle in pieces.plan["unites"]:
            sans_trace.add(cle)
    choix = {r["competence_id"]: r for r in j.data["rappels"]}
    rappels = [_etat(j, k, par_unite[k], choix.get(k, {}))
               for k in sorted(pieces.plan["unites"]) if j.decisions.get(k)]
    vue = pieces.vue
    parents = {p for k in pieces.plan["unites"] if vue["unites"][k]["etat"] != "maitrise"
               for p in j.comps[k]["prerequis"]}
    obstacles = {d["unite"] for d in j.difficultes if d["etat"] in {"recurrent", "rechute"}}

    def priorite(r):
        k = r["unite"]
        return (not r["reprise_ciblee"], vue["unites"][k]["etat"] != "fragile", k not in parents,
                k not in obstacles, r["mode"] != "renforce", r["echeance"],
                -NIVEAUX.index(j.comps[k]["difficulte"]), k)

    dues = [r["unite"] for r in sorted(rappels, key=priorite) if r["due"] or r["reprise_ciblee"]]
    return dict(date_locale=j.day(j.cutoff).isoformat(), rappels=rappels, dues=dues,
                sans_trace=sorted(sans_trace))
