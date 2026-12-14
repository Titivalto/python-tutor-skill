"""Migration et fusion de profils hors ligne. Les archives ne portent aucun droit de validation."""
from copy import deepcopy
from datetime import date
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from contrats import confidentialite, forme
from parcours import exiger
from regles import AVEC_REGISTRE, empreinte_document
from suivi import instant, position
from verifier_liens import Verification, lire_json, verifier_limites


def nouveau(apprenant):
    return dict(type="profil", schema_version="1.0.0", apprenant_id=apprenant, parcours=[], archives=[])


def _index(rows, cle):
    resultat = {}
    for item in rows:
        ident = item[cle]
        if ident in resultat:
            raise ValueError("Identifiant répété")
        resultat[ident] = item
    return resultat


def _cle(champ, element):
    if champ == "parcours":
        return element["catalogue_id"], element["id"], element["revision"]
    return (element["catalogue_id"], element["catalogue_version"], element["contrat_source"],
            instant(element["arrete_le"]) if "arrete_le" in element else None)


def _coherence(source):
    traces = _index(source["traces"], "id")
    limite = instant(source["arrete_le"]) if "arrete_le" in source else None
    historique = source["contrat_source"] == "1.0.0"
    if historique != (limite is None):
        raise ValueError("Arrêté incompatible avec le contrat source")
    evenements = []
    for t in traces.values():
        if source["contrat_source"] != "3.0.0" and {"methode", "confiance_avant_pct"} & t.keys():
            raise ValueError("Annotation hors contrat source")
        if t["autonome"] and (t["indices_vus"] or t["correction_vue"]):
            raise ValueError("Aide historique contradictoire")
        if ("passage_id" in t) != ("evaluation_id" in t):
            raise ValueError("Passage historique incomplet")
        if historique == ("remise" in t):
            raise ValueError("Remise incompatible avec le contrat source")
        if not historique and t["resultat"] not in {
                "brouillon": {"en_cours"}, "abandonnee": {"abandon"},
                "finale": {"reussite", "echec"}}[t["remise"]]:
            raise ValueError("Résultat incompatible avec la remise historique")
    for item in [*source["traces"], *source["notes"]]:
        if historique == ("ordre" in item):
            raise ValueError("Chronologie incompatible avec le contrat source")
        if not historique:
            evenements.append(position(item))
    if evenements:
        ordres = [n for _, n in sorted(evenements)]
        if ordres != sorted(set(ordres)) or max(evenements)[0] > limite:
            raise ValueError("Chronologie historique incohérente")
    for section in ("competences", "notes", "seances"):
        for item in source[section]:
            if set(item["tentatives"]) - traces.keys():
                raise ValueError("Tentative historique inconnue")
    finales = {}
    for tid, t in traces.items():
        if t.get("remise") == "finale" and "passage_id" in t:
            finales.setdefault(t["passage_id"], set()).add(tid)
    if source["contrat_source"] in AVEC_REGISTRE:
        soumis = {n["id"] for n in source["notes"] if n.get("statut_preuve") == "documentee"}
        if (finales.keys() - soumis or
                any("passage_id" in t and t["passage_id"] not in soumis and "score_declare" in t
                    for t in traces.values()) or
                any("score_declare" in n and n["id"] not in soumis for n in source["notes"])):
            raise ValueError("Résultat sans soumission documentée. Vérifier les originaux avant partage.")
    for note in source["notes"]:
        if historique:
            continue
        if note.get("statut_preuve") == "documentee" and (
                not note["tentatives"] or "score_declare" not in note or
                set(note["tentatives"]) != finales.get(note["id"], set()) or
                any("score_declare" not in traces[i] for i in note["tentatives"])):
            raise ValueError("Note historique incomplète")
        for tid in note["tentatives"]:
            t = traces[tid]
            if (t.get("passage_id") != note["id"] or t.get("evaluation_id") != note["evaluation_id"] or
                    position(t) >= position(note) or
                    (note.get("statut_preuve") == "documentee" and t["remise"] != "finale")):
                raise ValueError("Copie étrangère au résultat historique")
    for rappel in source["rappels"]:
        if limite and (date.fromisoformat(rappel["date_base"]) - limite.seconde_utc.date()).days > 1:
            raise ValueError("Base de rappel postérieure à l'arrêté")
    reprises = set()
    for r in source["revisions"]:
        # Le fuseau de l'historique portable n'est pas garanti. Un jour de
        # décalage avec l'UTC reste possible de part et d'autre de minuit.
        jour = date.fromisoformat(r["date"])
        if limite and (jour - limite.seconde_utc.date()).days > 1:
            raise ValueError("Révision postérieure à l'arrêté")
        if source["contrat_source"] != "3.0.0" and ("aide" in r or
                (not historique and r["origine"] == "indirecte" and r["resultat"] != "autonome")):
            raise ValueError("Révision hors contrat source")
        if "tentative_id" in r and r["tentative_id"] not in traces:
            raise ValueError("Révision historique inconnue")
        if "tentative_id" in r:
            t = traces[r["tentative_id"]]
            cle = r["competence_id"], t["id"]
            if source["contrat_source"] == "3.0.0" and (
                    cle in reprises or t["remise"] != "finale" or
                    r["resultat"] == "echec" and t["resultat"] != "echec" or
                    (r["resultat"] == "aidee" or "aide" in r) and t["autonome"]):
                raise ValueError("Crédit historique répété ou contradictoire")
            reprises.add(cle)
            if (abs((instant(t["date"]).seconde_utc.date() - jour).days) > 1 or
                    (r["resultat"] == "autonome" and
                     (not t["autonome"] or t["resultat"] != "reussite" or r.get("aide")))):
                raise ValueError("Révision contradictoire avec la trace")
    notes = _index(source["notes"], "id")
    for s in source["seances"]:
        if (("statut_evaluation" in s) != ("evaluation_id" in s) or
                "passage_id" in s and "evaluation_id" not in s or
                ("exercice_id" in s) != ("exercice_version" in s)):
            raise ValueError("Séance historique incomplète")
        if "statut_evaluation" in s:
            passages = {traces[i]["passage_id"] for i in s["tentatives"]
                        if traces[i].get("evaluation_id") == s["evaluation_id"]}
            pid = s.get("passage_id") or (next(iter(passages)) if len(passages) == 1 else None)
            note = notes.get(pid)
            statut = s["statut_evaluation"]
            if (passages - {pid} or note and note["evaluation_id"] != s["evaluation_id"] or
                    statut == "abandonnee" and note and note.get("statut_preuve") == "documentee" or
                    statut == "soumise" and not note and source["contrat_source"] == "3.0.0"):
                raise ValueError("Passage historique contradictoire")
        debut = instant(s["debut"])
        fin = instant(s["fin"]) if "fin" in s else limite
        if fin and (fin < debut or (limite and fin > limite)):
            raise ValueError("Séance historique contradictoire")
        for tid in s["tentatives"]:
            fin_essai = instant(traces[tid]["date"])
            if fin_essai < debut or fin and fin_essai > fin:
                raise ValueError("Tentative historique hors séance")
    if "empreinte_ouvertures" in source and "empreinte_catalogue" not in source:
        raise ValueError("Référence de registre isolée")


def verifier_profil(profil):
    exiger("profil", profil)
    for champ in ("parcours", "archives"):
        cles = [_cle(champ, item) for item in profil[champ]]
        if len(cles) != len(set(cles)):
            raise ValueError("Version de parcours ou instantané répété")
    for plan in profil["parcours"]:
        if plan["apprenant_id"] != profil["apprenant_id"]:
            raise ValueError("Un parcours appartient à un autre apprenant")
    for source in profil["archives"]:
        _coherence(source)
        for cle, items in (("id", "notes"), ("competence_id", "competences"),
                           ("competence_id", "rappels"), ("id", "seances")):
            _index(source[items], cle)
        if source["intervalles_jours"] != sorted(set(source["intervalles_jours"])):
            raise ValueError("Intervalles historiques incohérents")
        for r in source["rappels"]:
            if (r["palier"] >= len(source["intervalles_jours"]) or
                    (r["mode"] == "suspendu" and "suspendu_jusqu_au" not in r)):
                raise ValueError("Rappel historique incohérent")
    return profil


def preferences(profil, **choix):
    """Copie avec les changements expressément demandés. None retire la clé."""
    resultat = deepcopy(verifier_profil(profil))
    prefs = resultat.setdefault("preferences", {})
    for cle, valeur in choix.items():
        if cle not in {"methode", "bilan", "confiance", "questions_facultatives"}:
            raise ValueError("Préférence inconnue")
        if valeur is None:
            prefs.pop(cle, None)
        else:
            prefs[cle] = valeur
    resultat["schema_version"] = "1.1.0"
    return verifier_profil(resultat)


def _score(item):
    valeur = item.get("score", item.get("score_declare"))
    if valeur is None:
        return {}
    nombre = Decimal(str(valeur))
    if abs(nombre.as_tuple().exponent) > 256:
        raise ValueError("Précision non prise en charge")
    texte = format(nombre, "f") if nombre else "0"
    return {"score_declare": texte.rstrip("0").rstrip(".") if "." in texte else texte}


def migrer(suivi, catalogue=None, ouvertures=None):
    """Extraire des mentions seulement. L’original reste indispensable pour refaire un verdict."""
    if not isinstance(suivi, dict) or suivi.get("type") != "suivi":
        raise ValueError("Journal attendu")
    version = suivi.get("schema_version")
    schema = "suivi-1.0.0" if version == "1.0.0" else "suivi"
    if forme(schema, suivi) or confidentialite(suivi):
        raise ValueError("Journal incompatible ou données à retirer avant migration")
    tentatives = _index(suivi["tentatives"], "id")
    if version != "1.0.0":
        for t in tentatives.values():
            if position(t["debut"]) >= position(t):
                raise ValueError("Tentative historique inversée")
    if not suivi["conservation_code"] and any({"code", "modifications"} & t.keys() for t in tentatives.values()):
        raise ValueError("Code non autorisé")
    origine = {k: suivi[k] for k in ("catalogue_id", "catalogue_version", "intervalles_jours")}
    if "arrete_le" in suivi:
        origine["arrete_le"] = suivi["arrete_le"]
    if catalogue is not None:
        if version not in AVEC_REGISTRE:
            raise ValueError("Pour ce format, conserver le catalogue d’origine et migrer le suivi seul")
        exiger("catalogue", catalogue)
        verif = Verification(catalogue)
        verif.catalogue_public()
        if ouvertures is not None:
            exiger("ouvertures", ouvertures)
            verif.registre(ouvertures)
        verif.suivi(suivi)
        if verif.erreurs:
            raise ValueError("Pièces contradictoires. Aucune fusion effectuée.")
        origine["empreinte_catalogue"] = empreinte_document(catalogue)
        if ouvertures is not None:
            origine["empreinte_ouvertures"] = empreinte_document(ouvertures)
    elif ouvertures is not None:
        raise ValueError("Registre sans catalogue")
    if version in AVEC_REGISTRE:
        remises = {r["id"] for r in suivi["evaluations"] if r.get("remise_finale") and
                   r.get("soumission_finale") and r["statut_preuve"] == "documentee"}
        if (any("passage_id" in t and t["passage_id"] not in remises and
                ("score" in t or t["resultat"] in {"reussite", "echec"}) for t in tentatives.values())
                or any(r["id"] not in remises and {"score", "score_declare"} & r.keys()
                       for r in suivi["evaluations"])):
            raise ValueError("Export différé jusqu’à la remise globale. Garder les originaux protégés.")
    mentions = []
    for c in suivi["competences"]:
        mentions.append(dict(competence_id=c["competence_id"], statut_declare=c["statut"],
                             tentatives=sorted(c["preuves"]), **_score(c)))
    champs = ("id", "evaluation_id", "date", "tentatives", "statut_preuve", "ordre")
    notes = [{**{k: r[k] for k in champs if k in r}, **_score(r)} for r in suivi["evaluations"]]
    champs = ("id", "exercice_id", "exercice_version", "date", "resultat", "indices_vus", "correction_vue",
              "autonome", "ordre", "remise", "evaluation_id", "passage_id", "rappel_immediat")
    pratiques = ("methode", "confiance_avant_pct")
    traces = [{**{k: t[k] for k in champs if k in t}, **_score(t),
               **{k: t["debut"][k] for k in pratiques if k in t.get("debut", {})}}
              for t in tentatives.values()]
    # Aucun commentaire, chemin, fichier élève, consigne libre ou correction n’est recopié.
    garder = ("id", "statut", "competence_id", "cours_id", "exercice_id", "exercice_version",
              "evaluation_id", "passage_id", "statut_evaluation", "tentatives", "debut", "fin", "abordees")
    seances = [{k: s[k] for k in garder if k in s} for s in suivi["seances"]]
    profil = nouveau(suivi["apprenant_id"])
    if any(set(pratiques) & t.keys() for t in traces) or any(
            "aide" in r or (r["origine"] == "indirecte" and r["resultat"] != "autonome")
            for r in suivi["revisions"]):
        profil["schema_version"] = "1.1.0"
    profil["archives"].append(dict(
        type="historique_non_probant", contrat_source=version, empreinte_source=empreinte_document(suivi),
        consentement_code_historique=suivi["conservation_code"], notes=notes, competences=mentions,
        rappels=suivi["rappels"], seances=seances, traces=traces, revisions=suivi["revisions"], **origine))
    return verifier_profil(deepcopy(profil))


def fusionner(profil, ajout):
    """Construire une nouvelle vue. Refuser toute collision de contenu à clé stable."""
    verifier_profil(profil)
    if isinstance(ajout, dict) and ajout.get("type") == "parcours":
        exiger("parcours", ajout)
        ajout = dict(nouveau(ajout["apprenant_id"]), parcours=[ajout])
    verifier_profil(ajout)
    if profil["apprenant_id"] != ajout["apprenant_id"]:
        raise ValueError("Fusion entre apprenants interdite")
    resultat = nouveau(profil["apprenant_id"])
    if "1.1.0" in (profil["schema_version"], ajout["schema_version"]):
        resultat["schema_version"] = "1.1.0"
    # Les préférences du profil de destination sont les seules retenues.
    if "preferences" in profil:
        resultat["preferences"] = deepcopy(profil["preferences"])
    for champ in ("parcours", "archives"):
        index = {}
        for element in profil[champ] + ajout[champ]:
            cle = _cle(champ, element)
            if cle in index:
                precedent = index[cle]
                # Tolérer une autre notation de l'instant uniquement à contenu
                # et empreinte source identiques. Garder l'original de destination.
                if champ == "archives" and "arrete_le" in element:
                    precedent = dict(precedent, arrete_le=element["arrete_le"])
                if precedent != element:
                    raise ValueError("Conflit de révision. Conserver les deux originaux séparément.")
            else:
                index[cle] = element
        resultat[champ] = [deepcopy(index[k]) for k in sorted(index)]
    return verifier_profil(resultat)


def rapprocher(profil, suivi, catalogue=None, ouvertures=None):
    """Comparer une archive au journal du responsable sans promouvoir les mentions en preuves."""
    verifier_profil(profil)
    relecture = migrer(suivi, catalogue, ouvertures)
    if relecture["apprenant_id"] != profil["apprenant_id"]:
        raise ValueError("Pseudonyme incompatible")
    original = relecture["archives"][0]
    for archive in profil["archives"]:
        if _cle("archives", archive) != _cle("archives", original):
            continue
        # Une archive importée sans pièces peut être relue avec des pièces supplémentaires.
        # L'instant UTC est déjà vérifié dans la clé, fraction comprise.
        if all(original.get(k) == v for k, v in archive.items() if k != "arrete_le"):
            return dict(archive_concordante=True, empreinte_source=original["empreinte_source"],
                        catalogue_controle=catalogue is not None, registre_controle=ouvertures is not None)
    raise ValueError("L’archive ne correspond pas au journal fourni")


def charger(path):
    return lire_json(path, import_portable=True)


def entier(valeur):
    if isinstance(valeur, Decimal) and valeur == valeur.to_integral_value():
        return int(valeur)
    raise TypeError("Nombre non sérialisable dans le profil")


def serialiser(doc):
    return (json.dumps(doc, ensure_ascii=False, default=entier, allow_nan=False,
                       sort_keys=True, indent=2) + "\n").encode("utf-8")


def exporter(doc, dest):
    """Écriture exclusive sur demande explicite, sans écrasement. Vérifier les octets et le sens."""
    if doc.get("type") == "parcours":
        exiger("parcours", doc)
    else:
        verifier_profil(doc)
    verifier_limites(doc)
    contenu = serialiser(doc)
    if len(contenu) > 8 * 1024 * 1024:
        raise ValueError("Profil trop volumineux")
    # Vérifier la réimportation avant de rendre un nouveau nom visible.
    # Ces deux opérations refusent un nom déjà pris, même en cas de concurrence.
    temporaire = NamedTemporaryFile(dir=dest.parent, prefix=".profil-", suffix=".tmp", delete=False)
    copie = Path(temporaire.name)
    try:
        with temporaire as fichier:
            fichier.write(contenu)
            fichier.flush()
            os.fsync(fichier.fileno())
        if charger(copie) != doc or copie.read_bytes() != contenu:
            raise OSError("Réimportation non confirmée")
        if os.name == "nt":
            os.rename(copie, dest)  # Sous Windows, le renommage ne remplace jamais la cible.
            copie = None
        else:
            os.link(copie, dest)
    finally:
        if copie is not None:
            copie.unlink(missing_ok=True)
    if charger(dest) != doc or dest.read_bytes() != contenu:
        raise OSError("Écriture non confirmée")
    return {"sauvegarde_verifiee": True, "sha256": hashlib.sha256(contenu).hexdigest()}


def supprimer_profil(path, empreinte_fichier):
    """Suppression ciblée du seul profil confirmé. Jamais de chemin provenant d’un import."""
    verifier_profil(charger(path))
    if hashlib.sha256(path.read_bytes()).hexdigest() != empreinte_fichier:
        raise ValueError("Le fichier a changé")
    path.unlink()
    return {"profil_local_supprime": not path.exists(), "autres_copies": "non_verifiees"}


def _interruptions(archive):
    """Signaux minimaux. Ne jamais utiliser un historique comme preuve de clôture."""
    traces = _index(archive["traces"], "id")
    for s in archive["seances"]:
        if s.get("statut_evaluation") in {"en_cours", "interrompue"}:
            ev = s["evaluation_id"]
            pid = s.get("passage_id") or next((traces[t]["passage_id"] for t in s["tentatives"]
                                               if traces[t].get("evaluation_id") == ev), None)
            fin = s.get("fin", archive.get("arrete_le"))
            yield pid, ev, instant(fin) if fin else None, None
    for t in traces.values():
        if "passage_id" in t and (t.get("remise") == "brouillon" or t["resultat"] == "en_cours"):
            yield t["passage_id"], t["evaluation_id"], instant(t["date"]), t.get("ordre")
    for n in archive["notes"]:
        if n.get("statut_preuve") == "insuffisante":
            yield n["id"], n["evaluation_id"], instant(n["date"]), n.get("ordre")


def _reprise_incertaine(pieces, profils):
    """Profils déjà vérifiés pour cet apprenant, y compris les préférences explicites."""
    from suivi import passage_seance, protection_passage
    j = pieces.journal
    if not profils or protection_passage(j):
        return False  # Les commandes appliquent déjà la protection du journal.
    abandons = {}
    if j:
        # Sans garde active, l'abandon a déjà été contrôlé contre le registre.
        for s in j.data["seances"]:
            if s.get("statut_evaluation") == "abandonnee" and "fin" in s:
                cle = passage_seance(j, s), s["evaluation_id"]
                fin = instant(s["fin"])
                abandons[cle] = max(fin, abandons.get(cle, fin))
    for profil in profils:
        for a in profil["archives"]:
            if any(a[k] != pieces.cat[k] for k in ("catalogue_id", "catalogue_version")):
                continue
            for pid, ev, date, ordre in _interruptions(a):
                o = j.v.ouvertures.get(pid) if j else None
                if not o or o["evaluation_id"] != ev or date is None or instant(o["date"]) > date:
                    return True
                if (pid, ev) in abandons and date <= abandons[pid, ev]:
                    continue
                if pid not in j.documented:
                    return True
                # Le passage se ferme à la remise, pas à la notation ultérieure.
                depot, rang = position(j.results[pid]["soumission_finale"])
                if date > depot or date == depot and (ordre is None or ordre >= rang):
                    return True
    return False


def commande(argv=None):
    """Les chemins et l’autorisation d’écrire viennent exclusivement de l’appelant."""
    import argparse
    from pathlib import Path
    from parcours import cartographier, comparer_cibles, moyens, progression, proposer

    p = argparse.ArgumentParser(description=__doc__)
    choix = p.add_subparsers(dest="action", required=True)
    plan = choix.add_parser("proposer", help="Préparer une cible sans attribuer de maîtrise")
    plan.add_argument("catalogue", type=Path)
    plan.add_argument("--apprenant", required=True)
    plan.add_argument("--objectif", action="append", required=True)
    plan.add_argument("--capacite", action="append")
    plan.add_argument("--notion")
    plan.add_argument("--niveau")
    plan.add_argument("--diagnostic", default="progressif")
    plan.add_argument("--id", default="parcours")
    plan.add_argument("--revision", type=int, default=1)
    plan.add_argument("--unite", action="append", help="Limiter la cible aux ID ou ID=poids fournis")
    progression_cli = choix.add_parser("progression", help="Recalculer sur les pièces du responsable")
    resume = choix.add_parser("bilan", help="Montrer la reprise et les indicateurs demandés")
    conseil = choix.add_parser("conseil", help="Proposer une étape, sans enregistrer de preuve")
    for mode in (progression_cli, resume, conseil):
        mode.add_argument("catalogue", type=Path)
        mode.add_argument("parcours", type=Path, help="Parcours seul ou profil contenant la cible confirmée")
        mode.add_argument("--suivi", type=Path)
        mode.add_argument("--ouvertures", type=Path)
        mode.add_argument("--empreinte-dossier", help="Référence indépendante du catalogue, suivi et registre")
        mode.add_argument("--empreinte-confirmee", help="Empreinte de la cible acceptée avant les épreuves")
    for mode in (resume, conseil):
        mode.add_argument("--reglages", type=Path)
        mode.add_argument("--utiliser-preferences", type=Path, metavar="PROFIL")
    resume.add_argument("--format", choices=("aucun", "court", "detaille"))
    conseil.add_argument("--reste-s", type=int)
    conseil.add_argument("--echeance-s", type=int)
    conseil.add_argument("--cout", action="append", default=[], metavar="UNITE=SECONDES")
    conseil.add_argument("--integration", action="append", default=[], metavar="UNITE=SECONDES")
    conseil.add_argument("--energie", type=int)
    conseil.add_argument("--motivation", type=int)
    for option in ("sans-code", "temps-demande", "concentration-basse", "sans-relance"):
        conseil.add_argument("--"+option, action="store_true")
    comparaison = choix.add_parser("comparer", help="Comparer les cibles de deux révisions")
    comparaison.add_argument("catalogue", type=Path)
    comparaison.add_argument("ancienne", type=Path)
    comparaison.add_argument("nouvelle", type=Path)
    carte = choix.add_parser("carte", help="Parcourir les liens techniques consignés")
    carte.add_argument("catalogue", type=Path)
    carte.add_argument("carte", type=Path)
    carte.add_argument("noeud")
    choix.add_parser("moyens", help="Décrire les moyens observables dans cette commande")
    migration = choix.add_parser("migrer", help="Conserver des mentions historiques sans les valider")
    migration.add_argument("suivi", type=Path)
    migration.add_argument("--catalogue", type=Path)
    migration.add_argument("--ouvertures", type=Path)
    fusion = choix.add_parser("fusionner", help="Comparer puis ajouter un profil ou un parcours")
    fusion.add_argument("profil", type=Path)
    fusion.add_argument("ajout", type=Path)
    lecture = choix.add_parser("controler", help="Vérifier et éventuellement réexporter un profil")
    lecture.add_argument("profil", type=Path)
    lecture.add_argument("--suivi", type=Path, help="Rapprocher une archive du journal d’origine")
    lecture.add_argument("--catalogue", type=Path)
    lecture.add_argument("--ouvertures", type=Path)
    suppression = choix.add_parser("supprimer", help="Supprimer un profil précis après accord exprès")
    suppression.add_argument("profil", type=Path)
    suppression.add_argument("--confirmer-sha256", required=True)
    reglages = choix.add_parser("preferences", help="Modifier une préférence dans une nouvelle copie du profil")
    reglages.add_argument("profil", type=Path)
    reglages.add_argument("--methode")
    reglages.add_argument("--bilan")
    for cle in ("confiance", "questions-facultatives"):
        reglages.add_argument("--"+cle, choices=("oui", "non"))
    reglages.add_argument("--effacer", action="append", default=[])
    for sous_commande in (plan, migration, fusion, lecture, reglages):
        sous_commande.add_argument("--sortie", type=Path, help="Nouveau fichier local autorisé")
    args = p.parse_args(argv)
    action = args.action
    if action == "moyens":
        # La lecture de cette ressource prouve ce seul accès. Aucune sonde d’écriture.
        from contrats import SCHEMAS
        schema_lu = charger(SCHEMAS / "profil.schema.json")
        disponibles = {"python", "lecture"} if schema_lu.get("$schema") else {"python"}
        return dict(perimetre="commande_seule", verification_python=True,
                    lecture="schema_local_uniquement", execution_eleve="non_autorisee_par_cette_commande",
                    operations=moyens(disponibles, {"lecture"}, {"lecture"}))
    if action == "supprimer":
        return supprimer_profil(args.profil, args.confirmer_sha256)
    if action == "comparer":
        return comparer_cibles(charger(args.ancienne), charger(args.nouvelle), charger(args.catalogue))
    if action == "carte":
        return cartographier(charger(args.carte), charger(args.catalogue), args.noeud)
    if action in {"progression", "bilan", "conseil"}:
        profils = []
        cible = charger(args.parcours)
        if isinstance(cible, dict) and cible.get("type") == "profil":
            verifier_profil(cible)
            profils.append(cible)
            plans = [p for p in cible["parcours"] if empreinte_document(p) == args.empreinte_confirmee]
            if len(plans) != 1:
                raise ValueError("Aucune cible unique correspondant à la référence indépendante")
            cible = plans[0]
        from parcours import Pieces
        pieces = Pieces(cible, charger(args.catalogue), charger(args.suivi) if args.suivi else None,
                        charger(args.ouvertures) if args.ouvertures else None,
                        empreinte_confirmee=args.empreinte_confirmee, empreinte_dossier=args.empreinte_dossier)
        prefs = {}
        if getattr(args, "utiliser_preferences", None):
            from personnalisation import choix_locaux
            profil = charger(args.utiliser_preferences)
            prefs = choix_locaux(pieces, profil, autorise=True)
            profils.append(profil)
        if _reprise_incertaine(pieces, profils):
            garde = dict(action="verifier_passage_sans_retour")
            if action == "conseil":
                from moteur import Budget
                budget = Budget(args.reste_s, echeance_s=args.echeance_s)
                return dict(action="suspendre_sans_retour") if budget.disponible == 0 else garde
            return dict(mode="protege", reprise=garde)
        if action == "progression":
            from suivi import protection_passage
            garde = protection_passage(pieces.journal)
            return dict(mode="protege", reprise=garde) if garde else pieces.vue
        from bilans import bilan
        from conseil import conseiller
        from moteur import Budget, Reglages, secondes
        options = Reglages(**charger(args.reglages)) if args.reglages else Reglages()
        if action == "bilan":
            if args.format:
                prefs["bilan"] = args.format
            return bilan(pieces, prefs, reglages=options)

        def durees(lignes):
            couts = {}
            for ligne in lignes:
                unite, _, cout = ligne.partition("=")
                if unite not in cible["unites"] or unite in couts:
                    raise ValueError("Unité hors cible ou répétée")
                couts[unite] = secondes(int(cout))
            return couts

        return conseiller(pieces, durees(args.cout), budget=Budget(args.reste_s, echeance_s=args.echeance_s),
                          reglages=options, choix=prefs, sans_code=args.sans_code, temps_demande=args.temps_demande,
                          integration_s=durees(args.integration), energie=args.energie, motivation=args.motivation,
                          concentration_basse=args.concentration_basse, sans_relance=args.sans_relance)
    if action == "proposer":
        poids = None
        if args.unite:
            poids = {}
            for choix in args.unite:
                cle, sep, valeur = choix.partition("=")
                if cle in poids:
                    raise ValueError("Unité répétée")
                poids[cle] = int(valeur) if sep else 1
        cat = charger(args.catalogue)
        doc = proposer(cat, args.apprenant, args.objectif, capacites=args.capacite,
                       notion_id=args.notion, niveau=args.niveau, diagnostic=args.diagnostic,
                       identifiant=args.id, revision=args.revision, poids=poids)
        resultat = progression(doc, cat)
    else:
        if action == "preferences":
            modifs = {k: getattr(args, k) for k in ("methode", "bilan") if getattr(args, k) is not None}
            modifs.update({k: getattr(args, k) == "oui" for k in ("confiance", "questions_facultatives")
                           if getattr(args, k) is not None})
            if set(modifs).intersection(args.effacer):
                raise ValueError("Effacement et remplacement simultanés")
            doc = preferences(charger(args.profil), **modifs, **dict.fromkeys(args.effacer))
        elif action == "migrer":
            doc = migrer(charger(args.suivi), charger(args.catalogue) if args.catalogue else None,
                         charger(args.ouvertures) if args.ouvertures else None)
        elif action == "fusionner":
            doc = fusionner(charger(args.profil), charger(args.ajout))
        else:
            doc = verifier_profil(charger(args.profil))
        resultat = dict(parcours=len(doc["parcours"]), archives_non_probantes=len(doc["archives"]),
                        notes_declarees=sum(len(a["notes"]) for a in doc["archives"]),
                        empreinte_profil=empreinte_document(doc), maitrise_importee=False)
        if action == "preferences":
            resultat["preferences"] = doc["preferences"]
        if action == "controler":
            if args.suivi:
                resultat.update(rapprocher(doc, charger(args.suivi),
                                           charger(args.catalogue) if args.catalogue else None,
                                           charger(args.ouvertures) if args.ouvertures else None))
            elif args.catalogue or args.ouvertures:
                raise ValueError("Suivi d’origine nécessaire pour le rapprochement")
            else:
                resultat["archive_concordante"] = None
        if action == "migrer":
            archive = doc["archives"][0]
            resultat.update(contrat_source=archive["contrat_source"], traces=len(archive["traces"]),
                            controle="liens_et_forme" if args.catalogue else "archive_sans_catalogue",
                            exclus=["code", "textes_libres", "corriges", "pieces_originales"],
                            conserver_originaux=True)
    if args.sortie is not None:
        resultat.update(exporter(doc, args.sortie))
    else:
        resultat["sauvegarde_verifiee"] = False
    return resultat


if __name__ == "__main__":
    import sys

    try:
        resultat = commande()
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, RecursionError) as exc:
        # Ne pas réafficher un extrait confidentiel ou un chemin issu des données.
        print(f"Opération refusée ou non confirmée ({type(exc).__name__}). "
              "Contrôler les versions, les preuves, le périmètre et les droits locaux.", file=sys.stderr)
        sys.exit(1)
    sys.stdout.buffer.write(serialiser(resultat))
