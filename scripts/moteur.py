"""Décisions de séance facultatives, sans horloge, écriture, exécution ni attribution d’acquis."""
from dataclasses import dataclass
from decimal import Decimal

from parcours import Pieces, dependants_pedagogiques
from suivi import protection_passage


def secondes(n):
    if (isinstance(n, bool) or not isinstance(n, (int, float, Decimal)) or
            (isinstance(n, Decimal) and not n.is_finite()) or
            not 0 <= n <= 10**12 or int(n) != n):
        raise ValueError("Durée attendue en secondes entières positives ou nulles")
    return int(n)


@dataclass(frozen=True)
class Reglages:
    """Repères de séance de l’hôte. Aucun seuil de note ni d’admissibilité ici."""
    reserve_s: int = 60
    urgence_s: int = 86400
    bas: int = 2
    haut: int = 4
    observations_min: int = 3
    seances_min: int = 2
    fenetre: int = 12
    ecart_confiance: int = 25
    ecart_methodes: int = 15

    def __post_init__(self):
        if (any(type(n) is not int for n in vars(self).values()) or
                not 0 <= self.reserve_s <= 86400 or not 0 <= self.urgence_s <= 31_536_000 or
                not 1 <= self.bas < self.haut <= 5 or
                not 3 <= self.observations_min <= self.fenetre <= 200 or
                not 2 <= self.seances_min <= self.fenetre or
                not 1 <= self.ecart_confiance <= 100 or not 1 <= self.ecart_methodes <= 100):
            raise ValueError("Réglages pédagogiques incohérents")


DEFAUTS = Reglages()


@dataclass(frozen=True)
class Budget:
    """Le reste sert à planifier. Il n’est jamais écrit dans les mesures du journal."""
    reste_s: int | None = None
    origine: str = "declare"
    echeance_s: int | None = None

    def __post_init__(self):
        if self.origine not in {"declare", "mesure", "estime"}:
            raise ValueError("Origine inconnue")
        for valeur in (self.reste_s, self.echeance_s):
            if valeur is not None:
                secondes(valeur)

    @property
    def disponible(self):
        bornes = (self.reste_s, self.echeance_s)
        return min((int(s) for s in bornes if s is not None), default=None)

    def apres(self, duree_s, *, mesure_fiable=False):
        """Un seul delta par activité, écoulé fiable ou coût estimé de planification."""
        duree = secondes(duree_s)
        origine = "mesure" if mesure_fiable is True and self.origine != "estime" else "estime"

        def diminuer(limite):
            return None if limite is None else max(0, int(limite) - duree)
        return Budget(diminuer(self.reste_s), origine, diminuer(self.echeance_s))

    def prolonger(self, ajout_s, *, accord=False):
        if accord is not True or self.reste_s is None:
            raise ValueError("Prolongation limitée à un créneau avec accord explicite")
        return Budget(int(self.reste_s) + secondes(ajout_s), self.origine, self.echeance_s)

    def tient(self, travail_s, reglages=DEFAUTS):
        """Inclus essais et correction. Réserve le temps du bilan une seule fois."""
        cout = secondes(travail_s)
        if not cout:
            raise ValueError("Une tâche doit avoir un coût estimé positif")
        return self.disponible is None or cout + reglages.reserve_s <= self.disponible


def rythme(budget, *, approfondir=False, energie=None, motivation=None,
           concentration_basse=False, pause_proposee=False, sans_relance=False, reglages=DEFAUTS):
    for score in (energie, motivation):
        if score is not None and (type(score) is not int or not 1 <= score <= 5):
            raise ValueError("Autoévaluation facultative de 1 à 5")
    urgent = budget.echeance_s is not None and budget.echeance_s <= reglages.urgence_s
    faible = concentration_basse or (energie is not None and energie <= reglages.bas)
    court = faible or (motivation is not None and motivation <= reglages.bas)
    fort = min(energie or 0, motivation or 0) >= reglages.haut
    mode = "echeance_imminente" if urgent else "approfondissement" if approfondir else "equilibre"
    return dict(rythme=mode, sans_duree=budget.reste_s is None, pause_possible=faible and not pause_proposee,
                longueur="courte" if court or urgent else "detaillee" if approfondir else "normale",
                relances_max=0 if court or sans_relance else 1,
                activite="consolidation" if faible else "but_concret" if court else
                         "transfert" if fort and not urgent else "progressive")


PRODUCTION = {"ecriture", "modification", "debogage", "optimisation"}
FORMATS = {"comprehension": "lecture", "explication": "justification", "prediction": "prediction",
           "modification": "modification", "ecriture": "fonction", "debogage": "debogage",
           "architecture": "logigramme", "optimisation": "optimisation"}


def planifier(plan, cat, budget, couts_s, suivi=None, ouvertures=None, *,
              empreinte_confirmee=None, sans_code=False, deja_travaille=(), **preferences):
    """Une tâche accessible à la fois. Les coûts couvrent le travail et son retour."""
    pieces = Pieces(plan, cat, suivi, ouvertures, empreinte_confirmee=empreinte_confirmee)
    garde = protection_passage(pieces.journal)
    if garde:
        return dict(action="suspendre_sans_retour") if budget.disponible == 0 else garde
    from revisions import calendrier
    masques = {r["unite"] for r in calendrier(pieces)["rappels"] if r["masquee"]}
    nouveautes = set(preferences.pop("nouveautes", ()))
    exclus = set(deja_travaille) | (masques - nouveautes) | set(dependants_pedagogiques(pieces, nouveautes))
    return choisir(plan, pieces.vue, budget, couts_s, sans_code=sans_code, deja_travaille=exclus,
                   nouveautes=nouveautes, **preferences)


def choisir(plan, vue, budget, couts_s, *, sans_code=False, deja_travaille=(), reglages=DEFAUTS,
            nouveautes=(), **preferences):
    """Sélection à partir d’une projection déjà calculée, sans modifier la progression."""
    cadence = rythme(budget, reglages=reglages, **preferences)
    unites = vue["unites"]
    bloques = vue["diagnostic"]["prerequis_manquants"]
    parents = {p for manquants in bloques.values() for p in manquants}
    cibles = set(plan["unites"])
    obstacles = {d["unite"]: d["suggestion"] for d in vue.get("difficultes", [])
                 if d["etat"] in {"recurrent", "rechute"}}
    exclus = {k for k in cibles if sans_code and unites[k]["capacite"] in PRODUCTION}
    candidats = {k for k in cibles - bloques.keys() - exclus - set(deja_travaille)
                 if unites[k]["etat"] != "maitrise" or k in obstacles or k in nouveautes}
    if set(couts_s) - cibles:
        raise ValueError("Coût hors cible")
    reportes = {k for k in candidats if k not in couts_s or not budget.tient(couts_s[k], reglages)}

    def priorite(cle):
        unite = unites[cle]
        etat = unite["etat"]
        besoin = {"en_cours": 0, "decouvert": 1, "non_evalue": 2, "fragile": 3, "maitrise": 4}
        return (cle not in parents, -unite["poids"], cle not in obstacles,
                besoin[etat], couts_s[cle], cle)

    choix = None
    solde = budget
    for cle in sorted(candidats - reportes, key=priorite):
        if solde.tient(couts_s[cle], reglages):
            choix = choix or cle
            solde = solde.apres(couts_s[cle])
        else:
            reportes.add(cle)
    action = "bilan"
    if choix:
        action = "activite"
    elif not candidats and (exclus or bloques):
        action = "revoir_cible"
    if not choix and any(k not in couts_s for k in reportes):
        action = "estimer" if budget.disponible is None or budget.disponible > reglages.reserve_s else "bilan"
    return dict(**cadence, action=action, unite=choix,
                format=FORMATS[unites[choix]["capacite"]] if choix else None,
                travail_s=couts_s.get(choix), origine=budget.origine, obstacle=obstacles.get(choix),
                bloques=bloques, hors_modalite=sorted(exclus), reportes=sorted(reportes),
                perimetre=vue["empreinte_parcours"])


SUPPORTS = {"valeur": "tableau", "branche": "logigramme", "alias": "memoire", "formule": "graduation",
            "iteration": "algorithme", "appels": "architecture", "interface": "capture"}


def support(obstacle, moyens, *, souhaite=True, masquage_verifie=False, protege=False):
    """Les moyens sont ceux contrôlés par l’hôte pour cette opération, jamais ceux d’un import."""
    if protege:
        return "attendre_reponse"
    if souhaite is not True or moyens.get("visuels", {}).get("etat") != "verifie":
        return "texte"
    if obstacle == "interface" and (masquage_verifie is not True or
                                    moyens.get("ordinateur", {}).get("etat") != "verifie"):
        return "texte"
    return SUPPORTS.get(obstacle, "texte")


ETAPES = ("probleme", "utilite", "mecanisme", "exemple_resolu", "comprehension", "application",
          "transfert")


def enseignement(capacite, faits=(), *, maitrise=False, diagnostic_choisi=False,
                 recul_verifie=False, sans_code=False, blocage=False):
    """Étapes constatées en séance, pour une seule cible. Aucun crédit décerné ici."""
    if capacite not in FORMATS or tuple(faits) != ETAPES[:len(faits)]:
        raise ValueError("Capacité inconnue ou étapes manquantes")
    if sans_code and capacite in PRODUCTION:
        return "revoir_cible"
    if diagnostic_choisi is True:
        return "diagnostic"
    if blocage:
        return "changer_explication"
    if maitrise is True:
        return "rappel_cible_ou_transfert"
    if len(faits) < 4:
        return "expliquer_depuis_" + ETAPES[len(faits)]
    if len(faits) < 6:
        return ETAPES[len(faits)]
    if len(faits) == 6:
        return FORMATS[capacite] if capacite in PRODUCTION else "variante_sans_production"
    return "autonomie_sur_inedit" if recul_verifie is True else "differer"


def prochaine_action(etapes, budget, cout_s, *, arret=False, incident=False, source_manquante=False,
                      ponctuel=False, pause=False, evaluation=False, epreuve=None, acte="brouillon",
                      reglages=DEFAUTS):
    """Une épreuve en cours conserve toujours la priorité sur la demande d’aide."""
    if epreuve is not None:
        anomalie = incident or acte in {"divulgation", "question_fautive"}
        if anomalie:
            epreuve.traiter("question_fautive")
        if acte == "quitter":
            return epreuve.traiter(acte)
        # L'arrêt diffère le retour. Il ne doit pas faire perdre une remise explicite.
        if acte == "remise_finale" and epreuve.statut == "ouverte":
            suite = epreuve.traiter(acte)
            return "remise_recue_retour_differe" if arret or pause else suite
        if anomalie and not (arret or pause):
            return "isoler_travaux_touches_et_rectifier"
        if arret or pause:
            return epreuve.traiter("pause")
        if budget.disponible == 0 and acte not in {"remise_finale", "quitter"}:
            return epreuve.traiter("budget_epuise")
        return epreuve.traiter(acte)
    if arret or pause:
        return "interrompre"
    if incident:
        return "retirer_jugement_et_verifier"
    if source_manquante:
        return "borner_aux_sources_verifiees"
    if ponctuel:
        return "reponse_directe"
    if not budget.tient(cout_s, reglages):
        return "bilan_avant_prolongation"
    if not etapes or "revoir_cible" in etapes:
        return "revoir_cible"
    prets = {"autonomie_sur_inedit", "rappel_cible_ou_transfert", "diagnostic"}
    if evaluation:
        manque = next((e for e in etapes if e not in prets), None)
        if manque is None:
            return "verifier_prerequis_et_regle"
        return manque
    return etapes[0]


@dataclass
class Epreuve:
    """Garde de dialogue après ouverture. La décision sur pièces appartient à Suivi."""
    oral: bool = False
    statut: str = "ouverte"
    clarification: bool = False
    incident: bool = False

    def traiter(self, evenement):
        if evenement in {"divulgation", "question_fautive"}:
            self.incident = True
            return "isoler_travaux_touches_et_rectifier"
        if self.statut in {"quitter", "remise_finale"}:
            return "cloturee"
        if evenement == "quitter":
            self.statut = evenement
            return "sortie_sans_validation"
        if evenement in {"pause", "arret", "budget_epuise"}:
            self.statut = "suspendue"
            return "suspendre_sans_retour"
        if self.statut == "suspendue":
            if evenement != "reprendre":
                return "attendre_reprise"
            self.statut = "ouverte"
            return "reprendre_meme_regle"
        if evenement == "remise_finale":
            self.statut = evenement
            return "correction_apres_rectification" if self.incident else "corriger_selon_regle"
        if evenement == "ambiguite" and self.oral and not self.clarification and not self.incident:
            self.clarification = True
            return "clarification_neutre"
        if evenement == "question_suivante":
            self.clarification = False
        return "attendre_sans_jugement"
