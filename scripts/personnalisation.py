"""Conseils réversibles sur les seuls originaux vérifiés. Aucune écriture ni notation."""
from collections import defaultdict
from fractions import Fraction

from moteur import DEFAUTS
from parcours import ratio
from profil import verifier_profil
from suivi import instant, position


def choix_locaux(pieces, profil=None, *, autorise=False):
    """Les préférences ne sont lues que sur demande de l'hôte."""
    if profil is None or autorise is not True:
        return {}
    if verifier_profil(profil)["apprenant_id"] != pieces.plan["apprenant_id"]:
        raise ValueError("Préférences d'un autre apprenant")
    return profil.get("preferences", {}).copy()


def _observations(pieces, confiance):
    """Une première exposition, une capacité attribuable et une séance identifiée."""
    j = pieces.journal
    if not j:
        return
    seances = defaultdict(list)
    # Des identifiants distincts sur des créneaux superposés ne constituent
    # pas plusieurs occasions indépendantes.
    fin, groupe = None, 0
    for s in sorted(j.data["seances"], key=lambda s: instant(s["debut"])):
        debut = instant(s["debut"])
        if fin is None or debut >= fin:
            groupe += 1
        borne = instant(s["fin"]) if "fin" in s else j.cutoff
        fin = max(fin, borne) if fin else borne
        for tid in s["tentatives"]:
            seances[tid].append(groupe)
    differes = {(c["unite"], c["tentative"]): c["reussite_autonome"]
                for c in pieces.vue["global_parcours"]["controles_differes"]}
    vus = set()
    for t in sorted(j.ts.values(), key=lambda t: position(t["debut"])):
        tid, ex = t["id"], j.ex[t["exercice_id"]]
        contenu = j.digests[ex["id"]]
        if contenu in vus or not j.inedit(t):
            continue
        vus.add(contenu)
        debut = t["debut"]
        estime = debut.get("confiance_avant_pct") if confiance else None
        methode = debut.get("methode")
        if not methode and estime is None:
            continue
        cibles = j.v.objectifs_admis(ex)
        if (len(cibles) != 1 or len(seances[tid]) != 1 or tid in j.ecartees or
                tid in j.invalid_attempts or t["remise"] != "finale" or
                t["resultat"] not in {"reussite", "echec"} or t.get("rappel_immediat") is not False or
                ("passage_id" in t and t["passage_id"] not in j.documented)):
            continue
        k = next(iter(cibles))
        if k not in pieces.plan["unites"] or tid not in pieces.vue["unites"][k]["observations"]:
            continue
        att = t.get("attestation", {})
        if (att.get("empreinte_contenu") != contenu or att.get("inedit") is not True or
                att.get("contexte_verifie") is not True):
            continue
        reussi = t["resultat"] == "reussite"
        if reussi and t.get("criteres_pratiques_respectes") is not True:
            continue
        autonome = j.autonome(t) and att.get("autonomie_annoncee") is True
        ecart = None
        # Une séance distincte ne garantit pas de recul. Exiger une référence
        # antérieure sur cette capacité et au moins un changement de jour local.
        jour = j.day(position(debut)[0])
        precedentes = [stamp for stamp, _ in j.decisions.get(k, ()) if stamp <= position(debut)[0]]
        if not precedentes:
            precedentes = [position(j.ts[i])[0] for i in pieces.vue["unites"][k]["observations"]
                           if j.ts[i]["remise"] == "finale" and position(j.ts[i]) < position(debut)]
        recul = precedentes and j.day(max(precedentes)) < jour
        if autonome and estime is not None and "score" in t and recul:
            ecart = Fraction(estime) - Fraction(str(t["score"]))
        mode = j.evals[t["evaluation_id"]]["mode"] if "evaluation_id" in t else "hors_epreuve"
        comparaison = k, ex["difficulte"], ex["type"], mode
        yield comparaison, dict(tentative=tid, seance=seances[tid][0], methode=methode,
                           reussi=reussi, autonome=autonome, indices=len(t["indices_vus"]),
                           differe=differes.get((k, tid)), ecart=ecart)


def _assez(lignes, r):
    return len(lignes) >= r.observations_min and len({l["seance"] for l in lignes}) >= r.seances_min


def _mesure(lignes, r):
    differes = [l["differe"] for l in lignes if l["differe"] is not None]
    return dict(n=len(lignes), seances=len({l["seance"] for l in lignes}), suffisant=_assez(lignes, r),
                reussites=sum(l["reussi"] for l in lignes),
                reussites_autonomes=sum(l["reussi"] and l["autonome"] for l in lignes),
                indices=sum(l["indices"] for l in lignes), aides=sum(not l["autonome"] for l in lignes),
                retention=ratio(sum(differes), len(differes)))


def _taux(m):
    return Fraction(m["reussites_autonomes"], m["n"])


def _proposer(mesures, r):
    ok = [m for m in mesures if mesures[m]["suffisant"]]
    if len(ok) < 2:
        return None, "donnees_insuffisantes"
    meilleur, autre = sorted(ok, key=lambda m: -_taux(mesures[m]))[:2]
    a = mesures[meilleur]
    if (_taux(a) - _taux(mesures[autre])) * 100 < r.ecart_methodes:
        return None, "ecart_faible"
    for m in ok:
        b = mesures[m]
        ra, rb = (d["retention"]["pourcentage"] for d in (a, b))
        if ((ra is not None and rb is not None and ra < rb) or
                a["indices"] * b["n"] > b["indices"] * a["n"] or
                a["aides"] * b["n"] > b["aides"] * a["n"]):
            return None, "signaux_contradictoires"
    return meilleur, "hypothese_a_essayer"


def _calibrer(lignes, r):
    if not lignes:
        return None
    moyenne = sum(l["ecart"] for l in lignes) / len(lignes)
    sens = 1 if moyenne > 0 else -1
    concordent = [l for l in lignes if sens * l["ecart"] >= r.ecart_confiance]
    oppose = any(sens * l["ecart"] <= -r.ecart_confiance for l in lignes)
    conseil = None
    if _assez(concordent, r) and abs(moyenne) >= r.ecart_confiance and not oppose:
        conseil = "predire_et_justifier_un_cas_limite" if sens > 0 else "expliciter_une_reussite_puis_varier"
    return dict(n=len(lignes), seances=len({l["seance"] for l in lignes}),
                ecart_moyen_points=float(round(moyenne, 2)), concordants=len(concordent),
                etat="essai" if conseil else "incertain" if _assez(lignes, r) else "donnees_insuffisantes",
                suggestion=conseil)


def tendances(pieces, choix=None, *, reglages=DEFAUTS):
    """Les fenêtres récentes sont indépendantes par méthode et par groupe comparable."""
    choix = choix or {}
    groupes = defaultdict(list)
    for cle, ligne in _observations(pieces, choix.get("confiance") is True):
        groupes[cle].append(ligne)
    resultats = []
    for (k, niveau, format_, mode), essais in sorted(groupes.items()):
        par_methode = defaultdict(list)
        for e in essais:
            if e["methode"]:
                par_methode[e["methode"]].append(e)
        mesures = {m: _mesure(v[-reglages.fenetre:], reglages) for m, v in par_methode.items()}
        methode, raison = _proposer(mesures, reglages)
        confiance = _calibrer([e for e in essais if e["ecart"] is not None][-reglages.fenetre:], reglages)
        if mesures or confiance:
            resultats.append(dict(unite=k, difficulte=niveau, format=format_, cadre=mode, methodes=mesures,
                                  raison=raison, essai=methode, calibration=confiance))
    return dict(preference=choix.get("methode"), groupes=resultats)


def adapter(tendance, unite, difficulte, format_, cadre="hors_epreuve"):
    """Une comparaison locale n'autorise aucune généralisation à une autre tâche."""
    choix = tendance["preference"]
    ligne = next((g for g in tendance["groupes"] if (g["unite"], g["difficulte"], g["format"], g["cadre"])
                  == (unite, difficulte, format_, cadre)), {})
    return dict(methode=choix or ligne.get("essai"),
                motif="choix_explicite" if choix else ligne.get("raison", "donnees_insuffisantes"),
                exercice=(ligne.get("calibration") or {}).get("suggestion"))
