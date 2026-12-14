"""Arbitrer une seule étape. L'hôte garde les autorisations, l'horloge et la parole de l'élève."""
from bilans import reprise
from moteur import Budget, DEFAUTS, FORMATS, PRODUCTION, choisir, enseignement, prochaine_action, secondes, support
from migration import migrer_projet
from parcours import dependants_pedagogiques
from personnalisation import adapter, tendances
from revisions import calendrier
from transfert import transferer


def conseiller(pieces, couts_s, *, budget=Budget(), reglages=DEFAUTS, choix=None,
               arret=False, pause=False, incident=False, ponctuel=False, source_manquante=False,
               sans_code=False, evaluation=False, diagnostic=False, etapes=None, delai_verifie=False,
               deja_travaille=(), reports=(), integration_s=None, temps_demande=False,
               solliciter_confiance=False, confiance_proposee=False, moyens=None, visuel=None,
               protection=None, migration=None, partage=None, nouveautes=(), etapes_nouvelles=None, **cadence):
    """Les coûts d'intégration sont les surcoûts observables proposés par l'hôte."""
    choix = choix or {}
    point = reprise(pieces)
    if protection is not None and protection.statut in {"ouverte", "suspendue"}:
        return dict(action=prochaine_action([], budget, 0, epreuve=protection, arret=arret, pause=pause,
                                            incident=incident, reglages=reglages))
    if "sans_retour" in point["action"]:
        if incident:
            return dict(action="isoler_travaux_touches_et_rectifier", suspendre=bool(arret or pause))
        if arret or pause or budget.disponible == 0:
            return dict(action="suspendre_sans_retour")
        return point
    if arret or pause or incident or ponctuel or source_manquante:
        return dict(action=prochaine_action([], budget, 0, arret=arret, pause=pause, incident=incident,
                                            source_manquante=source_manquante, ponctuel=ponctuel,
                                            reglages=reglages))
    reports, nouveautes = set(reports), set(nouveautes)
    indisponibles = set(deja_travaille) | reports | dependants_pedagogiques(pieces, nouveautes).keys()
    exclues = set()
    if migration is not None:
        etat = migrer_projet(pieces, **migration)
        exclues = set(etat["archives"] + etat["en_attente"] + etat["revalidation"])
        if exclues and point["action"] not in {"suite_du_parcours", "point_inconnu", "historique_indisponible"}:
            return dict(action="verifier_version_avant_reprise")
    if point["action"] in {"restituer_apres_remise", "verifier_retour_sur_remise", "revoir_rectification"}:
        return point
    if budget.disponible is not None and budget.disponible <= reglages.reserve_s:
        return dict(action="bilan_avant_prolongation")
    if budget.reste_s is None and not temps_demande:
        return dict(action="demander_temps_une_fois", question="temps_disponible")
    if point["action"] in {"point_ambigu", "revoir_prerequis"}:
        return point
    plan, vue = pieces.plan, pieces.vue
    agenda = calendrier(pieces)
    if not (diagnostic or evaluation):
        # Une consolidation spontanée ne doit pas contourner un rappel suspendu.
        indisponibles.update(r["unite"] for r in agenda["rappels"] if r["masquee"] and r["unite"] not in nouveautes)
    if point["action"] == "reprendre_etape":
        tid = point.get("tentative")
        cibles = set(point["cibles"])
        if sans_code and any(vue["unites"][u]["capacite"] in PRODUCTION for u in cibles):
            return dict(action="revoir_cible")
        if cibles and not cibles.intersection(indisponibles | nouveautes | exclues):
            if not cibles.issubset(couts_s):
                return dict(action="estimer")
            cout = sum(secondes(couts_s[u]) for u in cibles)
            if not budget.tient(cout, reglages):
                return dict(action="bilan_avant_prolongation")
            if tid and pieces.journal.ts[tid]["remise"] == "finale" and point.get("correction_vue"):
                return dict(action="variante_apres_correction", cibles=point["cibles"], cout_estime_s=cout)
            return dict(**point, cout_estime_s=cout)
        if cibles.intersection(reports):
            indisponibles.update(cibles)
    spec = choisir(plan, vue, budget, couts_s, sans_code=sans_code, deja_travaille=indisponibles | exclues,
                   reglages=reglages, nouveautes=nouveautes, **cadence)
    bloquees = nouveautes | set(spec["bloques"]) | set(spec["hors_modalite"]) | indisponibles | exclues
    dues = [u for u in agenda["dues"] if u not in bloquees]
    k = spec["unite"]
    # Ne pas imposer un détour aux dépens d'un objectif imminent ou d'une épreuve.
    libre = not evaluation and not diagnostic and spec["rythme"] != "echeance_imminente"
    urgence_revision = {r["unite"] for r in agenda["rappels"] if r["reprise_ciblee"]}
    if libre:
        # Un échec documenté reste prioritaire sur une consolidation ordinaire.
        candidates = dues if not k or spec["activite"] == "consolidation" else [
            u for u in dues if u in urgence_revision]
        k = next((u for u in candidates if u in couts_s and budget.tient(couts_s[u], reglages)), k)
    if not k and migration is not None and exclues:
        admissibles = [u for u in etat["priorites"] if u not in spec["hors_modalite"] and u not in indisponibles]
        if admissibles:
            return dict(action="preparer_reverification", unite=admissibles[0])
        if etat["en_attente"]:
            return dict(action="borner_aux_sources_verifiees")
        if etat["archives"]:
            return dict(action="reviser_perimetre")
        if set(etat["priorites"]).intersection(indisponibles):
            return dict(action="bilan")
        return dict(action="revoir_cible")
    if not k:
        return dict(action=spec["action"], reportes=spec["reportes"], hors_modalite=spec["hors_modalite"])
    co = next(c for c in pieces.cat["competences"] if c["id"] == k)
    unite = vue["unites"][k]
    capacite = unite["capacite"]
    format_ = FORMATS[capacite]
    duree = secondes(couts_s[k])
    # Les étapes d'une notion déjà acquise ne valent pas pour un nouveau symbole.
    sequence = etapes_nouvelles if k in nouveautes else etapes
    faits = (sequence or {}).get(k, ())
    etape = enseignement(capacite, faits, maitrise=unite["etat"] == "maitrise" and k not in nouveautes,
                         sans_code=sans_code, diagnostic_choisi=diagnostic, recul_verifie=delai_verifie)
    action = prochaine_action([etape], budget, duree, evaluation=evaluation, reglages=reglages)
    if action == "differer":
        # Une activité différée ne déclenche aucun rappel et ne consomme rien maintenant.
        return dict(action=action, unite=k, revision=None, cout_estime_s=None)
    revision = None
    if k in dues and libre:
        revision = dict(unite=k, origine="ciblee")
        action = "rappel_cible"
    elif (libre and k not in nouveautes and spec["longueur"] != "courte"
          and integration_s and budget.disponible is not None):
        for u in dues:
            if u in co["prerequis"] and u in integration_s:
                total = duree + secondes(integration_s[u])
                if budget.tient(total, reglages):
                    revision = dict(unite=u, origine="indirecte")
                    duree = total
                    break
    resultat = dict(action=action, unite=k, format=format_, cout_estime_s=duree, revision=revision,
                    longueur=spec["longueur"], pause_possible=spec["pause_possible"],
                    relances_max=spec["relances_max"])
    if diagnostic or evaluation:
        return resultat
    if partage is not None and k not in nouveautes and not revision and k not in exclues:
        resultat["transfert"] = transferer(destination=pieces, **partage)["conseils"][k]
    if spec["unite"] == k and spec["obstacle"]:
        resultat["variante"] = spec["obstacle"]
    ajustement = adapter(tendances(pieces, choix, reglages=reglages), k, co["difficulte"], format_)
    if visuel or ajustement["methode"] in {"schema", "trace"}:
        demande = visuel or ("valeur" if ajustement["methode"] == "trace" else "branche")
        rendu = support(demande, moyens or {}, souhaite=ajustement["methode"] != "texte")
        ajustement["support"] = rendu
        if rendu == "texte" and ajustement["methode"] in {"schema", "trace"}:
            ajustement["methode"] = "texte"
            ajustement["motif"] = "repli_texte"
    if (not libre or spec["longueur"] == "courte" or revision or
            action not in {"variante_sans_production", "autonomie_sur_inedit", format_}):
        ajustement["exercice"] = None
    if (solliciter_confiance and not confiance_proposee and choix.get("confiance") is True and
            choix.get("questions_facultatives", True) is True and libre and spec["longueur"] != "courte" and
            action in {"variante_sans_production", "rappel_cible", "autonomie_sur_inedit", format_}):
        resultat["question"] = "confiance_facultative_avec_reponse"
    return dict(**resultat, **ajustement)
