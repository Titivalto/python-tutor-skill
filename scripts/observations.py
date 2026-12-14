"""Difficultés par critère. Cette lecture ne décide ni des notes ni des acquis."""
from collections import defaultdict


VARIANTES = {
    "inattention": "relire_une_valeur",
    "calcul": "isoler_une_operation",
    "consigne": "reformuler_le_resultat_attendu",
    "vocabulaire": "decrire_en_mots_courants",
    "syntaxe": "localiser_instruction",
    "raisonnement": "tracer_une_branche",
    "notion": "reprendre_le_mecanisme",
    "transfert": "changer_de_domaine",
    "fatigue_declaree": "proposer_un_autre_rythme",
}


def points_valides(journal, t):
    """Le constat doit avoir son propre critère public. Aucune inférence depuis la note."""
    ex = journal.ex[t["exercice_id"]]
    admis = set(journal.v.objectifs_admis(ex))
    if "evaluation_id" in t:
        admis.intersection_update(journal.evals[t["evaluation_id"]]["competences"])
    vus = set()
    for point in t.get("points_observes", ()):
        cle = point["competence_id"], point["critere"]
        unite, critere = cle
        hypothese = point.get("hypothese")
        if (cle in vus or unite not in admis or
                critere not in journal.comps[unite]["criteres_pratiques"] or
                t["remise"] != "finale" or
                ("passage_id" in t and t["passage_id"] not in journal.documented) or
                (hypothese == "fatigue_declaree" and not point.get("fatigue_declaree")) or
                (hypothese and point["constat"] != "ecart") or
                (point["constat"] == "ecart" and
                 (critere in t.get("attestation", {}).get("criteres_observes", []) or
                  t.get("criteres_pratiques_respectes") and len(admis) == 1))):
            journal.errors.append(f"{t['id']} : observation ambiguë ou incompatible avec le travail")
            continue
        vus.add(cle)
        yield cle, point


def controle_neuf(journal, t, unite, critere, contenu):
    att = t.get("attestation", {})
    if not (t["resultat"] == "reussite" and t["autonome"] and
            not t["indices_vus"] and not t["correction_vue"] and t.get("rappel_immediat") is False
            and t.get("criteres_pratiques_respectes") and att.get("inedit") and
            att.get("contexte_verifie") and critere in att.get("criteres_observes", [])):
        return False
    if "passage_id" in t and not journal.admissible(t, unite):
        return False
    # Une autre étiquette, même après retrait d’une copie, n’efface pas l’exposition.
    return journal.inedit(t) and journal.autonome(t)


def difficultes(journal):
    groupes = defaultdict(list)
    for t in sorted(journal.ts.values(), key=lambda x: x["ordre"]):
        if t["id"] in journal.ecartees:
            continue
        for cle, point in points_valides(journal, t):
            groupes[cle].append((t, point))

    sortie = []
    for (unite, critere), traces in sorted(groupes.items()):
        ecarts, controles, contextes = {}, [], set()
        etat = hypothese = None
        derniere_fin = 0
        for t, point in traces:
            contenu = journal.contenus[t["exercice_id"]]
            contexte = journal.ex[t["exercice_id"]].get("contexte_id")
            if point["constat"] == "ecart":
                ecarts.setdefault(contenu, t["id"])
                hypothese = point.get("hypothese")
                controles.clear()
                contextes.clear()
                derniere_fin = t["ordre"]
                if etat in {"veille", "rechute"}:
                    etat = "rechute"
                else:
                    etat = "recurrent" if len(ecarts) > 1 else "isole"
            elif (etat and etat != "veille" and t["debut"]["ordre"] > derniere_fin
                  and contexte and contexte not in contextes
                  and controle_neuf(journal, t, unite, critere, contenu)):
                contextes.add(contexte)
                controles.append(t["id"])
                derniere_fin = t["ordre"]
                if len(controles) == 2:
                    etat = "veille"
        if etat:
            action = "observer" if etat == "veille" else VARIANTES.get(hypothese, "varier_un_seul_parametre")
            sortie.append(dict(unite=unite, critere=critere, etat=etat, ecarts_distincts=list(ecarts.values()),
                               hypothese=hypothese, controles=controles, suggestion=action))
    return sortie
