"""Cohérence du journal d'un apprenant pour une version de catalogue."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from contrats import MODES_PREUVE, confidentialite, contenu_pedagogique, empreinte, prerequis_exercice, texte_normalise
from durees import conjointes, duree, reserver
from observations import difficultes
from regles import (AVEC_REGISTRE, VERSION_CIBLES, criteres_requis, empreinte_document,
                    empreinte_ouverture, erreurs_regle, sujet_public, type_admis)


@dataclass(frozen=True, order=True)
class Instant:
    seconde_utc: datetime
    fraction: Decimal

    def secondes_entieres_depuis(self, autre):
        secondes = (self.seconde_utc - autre.seconde_utc) // timedelta(seconds=1)
        return secondes - int(self.fraction < autre.fraction)


def horodatage(value):
    return datetime.fromisoformat(value.upper().replace("Z", "+00:00"))


def instant(value):
    # RFC 3339 permits more fractional digits than datetime's microseconds.
    fraction = re.search(r"\.([0-9]+)", value)
    utc = horodatage(value).astimezone(timezone.utc).replace(microsecond=0)
    return Instant(utc, Decimal("0." + fraction[1]) if fraction else Decimal(0))


def position(event):
    return instant(event["date"]), event["ordre"]


def fenetres_mesurees(tentatives, champ):
    """Minimum commun compatible avec des mesures partielles sur des créneaux chevauchants."""
    def secondes(event):
        t = instant(event["date"])
        delta = t.seconde_utc - datetime(1970, 1, 1, tzinfo=timezone.utc)
        return delta // timedelta(seconds=1) + Fraction(t.fraction)

    def minimum(t):
        # Une mesure active borne aussi le temps écoulé de CET essai.
        # Ne rien inscrire dans le journal lorsqu’un champ manque.
        borne = t.get(champ, 0)
        if champ == "temps_ecoule_s":
            borne = max(borne, t.get("temps_actif_s", 0))
        # Un entier JSON peut être lu comme Decimal (240.0, 24e1).
        return Fraction(borne)

    return [(secondes(t), secondes(t["debut"]), minimum(t)) for t in tentatives if minimum(t)]


def temps_minimal(tentatives, champ):
    """Minimum d'une mesure isolée sur les créneaux déclarés."""
    return duree(reserver(fenetres_mesurees(tentatives, champ)))


def note_ponderee(copies, bareme):
    """Barème public, pourcentages exacts, demi-centième vers le haut."""
    poids = {i: Fraction(str(bareme[i])) for i in copies}
    points = sum(Fraction(str(t["score"])) * poids[i] for i, t in copies.items())
    centiemes = points * 100 / sum(poids.values())
    arrondi = (2 * centiemes.numerator + centiemes.denominator) // (2 * centiemes.denominator)
    return Fraction(arrondi, 100)


def afficher_note(note):
    return f"{int(note * 100) // 100}.{int(note * 100) % 100:02d}"


class Suivi:
    def __init__(self, verification, data, pratiques):
        self.v = verification
        self.data = data
        self.pratiques = pratiques
        self.errors = verification.erreurs
        self.ex = verification.index["exercices"]
        self.comps = verification.index["competences"]
        self.evals = verification.index["evaluations"]
        self.ts = verification.indexer(data["tentatives"], "id", "tentatives")
        self.states = verification.indexer(data["competences"], "competence_id", "états de compétence")
        self.results = verification.indexer(data["evaluations"], "id", "résultats d'évaluation")
        historique = data["schema_version"] != VERSION_CIBLES
        self.digests = {k: empreinte(v, historique=historique) for k, v in self.ex.items()}
        self.contenus = ({k: contenu_pedagogique(v) for k, v in self.ex.items()}
                         if data["schema_version"] == VERSION_CIBLES else self.digests)
        self.by_content = defaultdict(list)
        self.contextes_vus = defaultdict(list)
        self.aides = {t["id"] for t in self.ts.values() if t["indices_vus"] or t["correction_vue"]}
        if data["schema_version"] == VERSION_CIBLES:
            # L'aide peut être signalée dans la révision sans indice numéroté.
            self.aides.update(r["tentative_id"] for r in data["revisions"] if "tentative_id" in r
                              and ("aide" in r or r["resultat"] == "aidee"))
        self.expositions = defaultdict(list)
        self.starts = {}
        self.decisions = defaultdict(list)
        self.validations = []
        self.ecartees = set()
        self.rectification = None
        self.difficultes = []
        self.documented = set()
        self.invalid_attempts = set()
        self.regles = {}
        self.bloques = set()
        self.contradictions_seuils = set()
        self.evenements = []
        self.chronological = True
        self.cutoff = instant(data["arrete_le"])
        self.zone = horodatage(data["arrete_le"]).tzinfo
        if "fuseau_horaire" in data:
            try:
                self.zone = ZoneInfo(data["fuseau_horaire"])
            except (ZoneInfoNotFoundError, ValueError):
                self.errors.append("Suivi : fuseau IANA inconnu ou indisponible")

    def day(self, stamp):
        return stamp.seconde_utc.astimezone(self.zone).date()

    def run(self):
        self.v.enveloppe(self.data, "suivi")
        self.errors.extend(confidentialite(self.data))
        self.events()
        self.lier_ouvertures()
        self.results_check()
        self.sessions()
        self.mastery()
        self.objectives_check()
        self.reviews()
        self.projets()
        # Ne jamais se servir d’une rectification pour rendre acceptable un original invalide.
        observations = any("points_observes" in t for t in self.ts.values())
        if not self.errors and observations:
            self.difficultes = difficultes(self)
        if not self.errors:
            self.rectifier((self.v.registre_ouvertures or {}).get("rectificatifs", []))
        if not self.errors and observations and self.ecartees:
            self.difficultes = difficultes(self)

    def events(self):
        timeline = []
        for t in self.ts.values():
            key = t["id"]
            before = len(self.errors)
            start, finish = position(t["debut"]), position(t)
            timeline.extend(((t["debut"]["ordre"], start[0]), (t["ordre"], finish[0])))
            if start >= finish:
                self.errors.append(f"{key} : ordre de début et de fin incohérent")
            ex = self.v.exercice_version(t["exercice_id"], t["exercice_version"], key)
            if ex:
                self.by_content[self.contenus[ex["id"]]].append(t)
                if ex.get("contexte_id"):
                    self.contextes_vus[ex["contexte_id"]].append((start, ex["id"]))
                if "attestation" in t and t["attestation"]["empreinte_contenu"] != self.digests[ex["id"]]:
                    self.errors.append(f"{key} : empreinte de contenu différente")
                allowed = {x["id"] for x in ex.get("tests_publics", [])}
                for x in t.get("tests_publics", []):
                    if x["test_id"] not in allowed:
                        self.errors.append(f"{key} : test public inconnu")
            if t["autonome"] and (t["indices_vus"] or t["correction_vue"]):
                self.errors.append(f"{key} : tentative autonome avec une aide révélée")
            if "evaluation_id" in t:
                passage = t["passage_id"]
                self.starts[passage] = min(start, self.starts.get(passage, start))
                ev = self.v.lien(t["evaluation_id"], self.evals, key)
                if ev and t["exercice_id"] not in ev["exercices"]:
                    self.errors.append(f"{key} : tentative hors de l'évaluation")
                r = self.results.get(t["passage_id"])
                if r and (r["evaluation_id"] != t["evaluation_id"] or
                          (t["remise"] == "finale" and key not in r["tentatives"])):
                    self.errors.append(f"{key} : rattachement au passage incohérent")
            self.v.duree(t, key, start[0], finish[0])
            if len(self.errors) != before or finish[0] > self.cutoff:
                self.invalid_attempts.add(key)
        timeline.extend((r["ordre"], instant(r["date"])) for r in self.results.values())
        self.evenements = timeline
        ordered = sorted(timeline)
        if len({n for n, stamp in ordered}) != len(ordered):
            self.chronological = False
            self.errors.append("Journal : ordre simultané ou dupliqué")
        if any(a[1] > b[1] for a, b in zip(ordered, ordered[1:])):
            self.chronological = False
            self.errors.append("Journal : ordre et chronologie contradictoires")
        if any(stamp > self.cutoff for _, stamp in timeline):
            self.errors.append("Journal : événement postérieur à l'arrêté")

    def ancrage_valide(self, evenement, coincidences):
        stamp, order = position(evenement)
        for n, other in self.evenements:
            if n == order:
                if other != stamp or (stamp, order) not in coincidences:
                    return False
            elif (n < order and other > stamp) or (n > order and other < stamp):
                return False
        return stamp <= self.cutoff

    def lier_ouvertures(self):
        registre = self.v.registre_ouvertures
        if any(self.data[k] != self.v.catalogue[k] for k in ("schema_version", "catalogue_version", "catalogue_id")):
            self.errors.append("Suivi : le passage et le catalogue doivent avoir la même version et le même identifiant")
            return
        if registre and registre["apprenant_id"] != self.data["apprenant_id"]:
            self.errors.append("Registre d'ouverture : apprenant incompatible")
            return
        for key, opening in self.v.ouvertures.items():
            repere = position(opening)
            if repere[0] > self.cutoff:
                continue  # Le registre peut couvrir une période plus large que l'instantané.
            if not self.ancrage_valide(opening, {self.starts.get(key)}):
                self.errors.append(f"{key} : ordre d’ouverture incohérent")
            if key in self.starts and repere > self.starts[key]:
                self.errors.append(f"{key} : ouverture incompatible avec le début du passage")
            for ex in self.evals[opening["evaluation_id"]]["exercices"]:
                self.expositions[self.contenus[ex]].append((repere, key))
        for t in self.ts.values():
            ouverture = self.v.ouvertures.get(t.get("passage_id"))
            if ouverture and t["evaluation_id"] != ouverture["evaluation_id"]:
                self.errors.append(f"{t['id']} : évaluation différente du reçu")
        for key, r in self.results.items():
            if r["statut_preuve"] != "documentee":
                continue
            ev = self.evals.get(r["evaluation_id"])
            opening = self.v.ouvertures.get(key)
            if not (self.data["schema_version"] in AVEC_REGISTRE and
                    registre and ev and opening and key in self.starts):
                if r["competences_demontrees"]:
                    self.errors.append(f"{key} : ouverture indépendante manquante, déblocage suspendu")
                continue
            if (ev["id"] in self.v.sujets_invalides or erreurs_regle(ev, self.ex, self.comps) or
                    any(k not in self.ex for k in ev["exercices"])):
                self.errors.append(f"{key} : règle du sujet absente ou incohérente")
                continue
            rule = ev["regle_validation"]
            subject = sujet_public(self.v.catalogue, ev, self.ex)
            if (opening["evaluation_id"] != ev["id"] or opening["regle_id"] != rule["id"] or
                    opening["regle_version"] != rule["version"] or
                    opening["empreinte_sujet"] != empreinte_document(subject) or
                    opening["concordance_sujet"] != "confirmee" or
                    r.get("empreinte_ouverture") != empreinte_ouverture(registre, opening)):
                self.errors.append(f"{key} : sujet, règle ou référence du passage en contradiction avec l'ouverture")
                continue
            if position(opening) > self.starts[key] or not self.ancrage_valide(opening, {self.starts[key]}):
                self.errors.append(f"{key} : ouverture incompatible avec le début du passage")
                continue
            self.regles[key] = rule
            if r["seuils_appliques"] != rule["seuils"]:
                self.bloques.add(key)
                self.contradictions_seuils.add(key)
                self.errors.append(f"{key} : contradiction entre les seuils du sujet à l'ouverture et le relevé")

    def missing_prerequisites(self, t):
        ex = self.ex.get(t["exercice_id"])
        if not ex:
            return set()
        key = t.get("passage_id")
        start = self.starts.get(key, position(t["debut"]))
        required = prerequis_exercice(ex, self.comps)
        if key in self.regles:
            start = position(self.v.ouvertures[key])
            required.update(self.regles[key]["prerequis"])
        return {p for p in required
                if not any(d < start for d in self.decisions[p])}

    def competence_limits(self, t, skill):
        state = self.states.get(skill, {})
        for verdict in state.get("validations_anterieures", []):
            if t["id"] in verdict["preuves"]:
                return verdict["seuils_appliques"]
        # Une copie non retenue dans une série ne dépend pas d'un seuil choisi ultérieurement.
        if t["id"] not in state.get("preuves", ()) and t.get("passage_id") in self.regles:
            return self.regles[t["passage_id"]]["seuils"]
        return state.get("seuils_appliques", self.data["seuils"])

    def seuil_effectif(self, t, skill, limits, field):
        rule = self.regles[t["passage_id"]]
        public = rule.get("seuils_par_competence", {}).get(skill, rule["seuils"])
        return max(limits[field], rule["seuils"][field], public[field])

    def inedit(self, t):
        """Une délivrance antérieure du même contenu suffit, même sans copie."""
        contenu = self.contenus[t["exercice_id"]]
        debut = position(t["debut"])
        pid = t.get("passage_id")
        return (not any(autre != pid and moment <= debut for moment, autre in self.expositions[contenu])
                and not any(x["id"] != t["id"] and position(x["debut"]) < debut
                            for x in self.by_content[contenu]))

    def aide_deja_vue(self, t):
        debut = position(t["debut"])
        return any(x["id"] in self.aides and position(x) < debut
                   for x in self.by_content[self.contenus[t["exercice_id"]]])

    def autonome(self, t, *, exercice_complet=True):
        """La fenêtre sans aide se ferme à la remise collective, sinon à la remise de la tâche."""
        if not t["autonome"] or t["id"] in self.aides:
            return False
        if exercice_complet and self.data["schema_version"] == VERSION_CIBLES and self.aide_deja_vue(t):
            return False
        resultat = self.results.get(t.get("passage_id"), {})
        # Les contrats historiques clôturaient chaque copie séparément. Leurs
        # mentions ne sont jamais validantes lors d'une migration vers 3.0.
        remise = (position(resultat.get("soumission_finale", t))
                  if self.data["schema_version"] == VERSION_CIBLES else position(t))
        debut = position(t["debut"])
        for autre in self.by_content[self.contenus[t["exercice_id"]]]:
            if autre["id"] in self.aides and (
                    position(autre["debut"]) <= remise and position(autre) >= debut):
                return False
        return True

    def admissible(self, t, skill, limits=None):
        ex = self.ex.get(t["exercice_id"])
        ev = self.evals.get(t.get("evaluation_id"))
        r = self.results.get(t.get("passage_id"))
        att = t.get("attestation", {})
        if t['id'] in self.ecartees:
            return False
        if not (ex and ev and r and skill in self.comps and skill in ex["competences"] and skill in ev["competences"] and
                ex["id"] in ev["exercices"] and r["evaluation_id"] == ev["id"] and
                ev["mode"] in MODES_PREUVE and t["id"] not in self.invalid_attempts and
                ex["usage"] != "entrainement" and type_admis(ex, self.comps[skill], self.pratiques) and
                t["id"] in r["tentatives"] and r["id"] in self.documented and
                t["remise"] == "finale" and t["resultat"] == "reussite" and t["autonome"] and
                not t["indices_vus"] and not t["correction_vue"] and t.get("criteres_pratiques_respectes") and
                "score" in t and "rappel_immediat" in t and
                all(att.get(k) for k in ("inedit", "autonomie_annoncee", "contexte_verifie")) and
                att.get("empreinte_contenu") == self.digests[ex["id"]]):
            return False
        rule = self.regles.get(t["passage_id"])
        if (not rule or not criteres_requis(ex, rule, skill) <= set(att.get("criteres_observes", [])) or
                (rule["autonomie"]["rappel_differe"] == "chaque_preuve" and t["rappel_immediat"])):
            return False
        limits = limits or self.competence_limits(t, skill)
        if t["score"] < self.seuil_effectif(t, skill, limits, "fragile") or self.missing_prerequisites(t):
            return False
        return self.inedit(t) and self.autonome(t)

    def results_check(self):
        for key, r in self.results.items():
            before = len(self.errors)
            ev = self.v.lien(r["evaluation_id"], self.evals, key)
            attempts = [self.v.lien(k, self.ts, key) for k in r["tentatives"]]
            if not ev or any(t is None for t in attempts):
                continue
            for t in attempts:
                if (t.get("passage_id") != key or t.get("evaluation_id") != ev["id"] or
                        t["exercice_id"] not in ev["exercices"] or position(t) >= position(r)):
                    self.errors.append(f"{key} : rattachement ou chronologie de tentative incompatible")
            if r["statut_preuve"] != "documentee":
                continue
            counts = [t["exercice_id"] for t in attempts]
            by_ex = {t["exercice_id"]: t for t in attempts}
            if (set(counts) != set(ev["exercices"]) or len(counts) != len(by_ex) or
                    any(t["remise"] != "finale" or "score" not in t for t in attempts)):
                self.errors.append(f"{key} : remise finale documentée incomplète")
                continue
            if self.data["schema_version"] in AVEC_REGISTRE:
                final = r.get("soumission_finale")
                last = max(position(t) for t in attempts)
                if (not final or not last <= position(final) <= position(r) or
                        not self.ancrage_valide(final, {last, position(r)})):
                    self.bloques.add(key)
                    self.errors.append(f"{key} : remise finale non située entre la dernière copie et le résultat")
                elif any(t.get("passage_id") == key and t["remise"] != "finale" and
                         position(t) > position(final) for t in self.ts.values()):
                    self.bloques.add(key)
                    self.errors.append(f"{key} : état de tentative postérieur à la remise finale")
            weights = {i["exercice_id"]: i["points"] for i in ev["bareme"]}
            if set(weights) != set(by_ex):
                self.errors.append(f"{key} : barème incompatible")
                continue
            if note_ponderee(by_ex, weights) != Fraction(str(r["score"])):
                self.errors.append(f"{key} : note incompatible avec les tentatives et le barème")
            limits = r["seuils_appliques"]
            if limits["fragile"] >= limits["acquise"]:
                self.errors.append(f"{key} : seuils du résultat non croissants")
            if (len(self.errors) == before and self.chronological and
                    r["remise_finale"] and position(r)[0] <= self.cutoff):
                self.documented.add(key)

    def objectives_check(self):
        for key in sorted(self.documented):
            r = self.results[key]
            if key in self.contradictions_seuils:
                for skill in self.evals[r["evaluation_id"]]["competences"]:
                    count = sum(self.admissible(self.ts[k], skill) for k in r["tentatives"])
                    self.errors.append(f"{key} : note {r['score']} %, {skill} : {count} copie(s) "
                                       "individuellement admissible(s) selon le sujet, déblocage suspendu")
            for skill in r["competences_demontrees"]:
                if not any(self.admissible(self.ts[k], skill) for k in r["tentatives"]):
                    self.errors.append(f"{key} : compétence hors objectifs ou sans preuve autonome")

    def mastery(self):
        thresholds = self.data["seuils"]
        if thresholds["fragile"] >= thresholds["acquise"]:
            self.errors.append("Suivi : seuils de validation non croissants")
        candidates = []
        for skill, state in self.states.items():
            if "derniere_utilisation" in state and date.fromisoformat(state["derniere_utilisation"]) > self.day(self.cutoff):
                self.errors.append(f"{skill} : dernière utilisation future")
            if not self.v.lien(skill, self.comps, "état de compétence") or state["statut"] == "non_acquise":
                continue
            previous = None
            used = set()
            for verdict in [*state.get("validations_anterieures", []), state]:
                if self.data["schema_version"] == VERSION_CIBLES and used.intersection(verdict["preuves"]):
                    self.errors.append(f"{skill} : preuve réutilisée dans des validations successives")
                    continue
                used.update(verdict["preuves"])
                limits = verdict.get("seuils_appliques", thresholds)
                attempts = [self.v.lien(k, self.ts, skill) for k in verdict["preuves"]]
                if not attempts or any(not t or t.get("passage_id") not in self.documented for t in attempts):
                    self.errors.append(f"{skill} : preuve non admissible ou passage non documenté")
                    continue
                when = max(position(self.results[t["passage_id"]]) for t in attempts)
                if previous and when <= previous:
                    self.errors.append(f"{skill} : historique des validations non chronologique")
                    continue
                previous = when
                candidates.append((when, skill, verdict, limits, attempts))
        # A later claim cannot establish a prerequisite retroactively. Equal result
        # positions also cannot precede a start that produced that same result.
        for when, skill, verdict, limits, attempts in sorted(candidates, key=lambda x: x[0]):
            if self.valid_verdict(skill, verdict, limits, attempts):
                self.decisions[skill].append(when)
                self.validations.append((when, skill, verdict, limits, attempts))
        for t in self.ts.values():
            if "evaluation_id" in t:
                for parent in sorted(self.missing_prerequisites(t)):
                    self.errors.append(f"{t['id']} : prérequis {parent} non validé avant l'épreuve")

    def valid_verdict(self, skill, verdict, limits, attempts):
        if limits["fragile"] >= limits["acquise"]:
            self.errors.append(f"{skill} : seuils historiques non croissants")
            return False
        for t in attempts:
            r = self.results[t["passage_id"]]
            if (t["passage_id"] in self.bloques or skill not in r["competences_demontrees"] or
                    not self.admissible(t, skill, limits)):
                self.errors.append(f"{skill} : preuve non admissible {t['id']}")
                return False
        minimum = max(self.seuil_effectif(t, skill, limits, "preuves_min") for t in attempts)
        contents = {self.contenus[t["exercice_id"]] for t in attempts}
        contexts = {self.ex[t["exercice_id"]]["contexte_id"] for t in attempts}
        toutes_differees = self.data["schema_version"] == VERSION_CIBLES and any(
            self.regles[t["passage_id"]]["autonomie"]["rappel_differe"] == "chaque_preuve" for t in attempts)
        if (toutes_differees and any(t["rappel_immediat"] for t in attempts) or
                len(attempts) < minimum or len(contents) != len(attempts) or
                len(contexts) != len(attempts) or all(t["rappel_immediat"] for t in attempts)):
            self.errors.append(f"{skill} : preuves distinctes autonomes insuffisantes")
            return False
        score = min(t["score"] for t in attempts)
        acquired = all(t["score"] >= self.seuil_effectif(t, skill, limits, "acquise") for t in attempts)
        if verdict["score"] != score or verdict["statut"] != ("acquise" if acquired else "fragile"):
            self.errors.append(f"{skill} : score ou statut incompatible avec les preuves")
            return False
        return True

    def revision_distincte(self, t, skill):
        """Une pratique ciblée n'exige pas de reçu d'épreuve. Respecter toute réserve explicite."""
        att = t.get("attestation", {})
        if any(att.get(champ) is False for champ in ("inedit", "contexte_verifie", "autonomie_annoncee")):
            return False
        contexte = self.ex[t["exercice_id"]].get("contexte_id")
        if not contexte:
            return False
        debut = position(t["debut"])
        return (t.get("rappel_immediat") is False and self.inedit(t) and not self.aide_deja_vue(t)
                and not any(date < debut and skill in self.ex[ex]["competences"]
                            for date, ex in self.contextes_vus[contexte]))

    def revisions_datees(self, skill, evenements):
        """Même recul local pour contrôler l'import et reconstruire le calendrier."""
        validation = max(self.decisions[skill])
        base = self.day(validation[0])
        for t, r in sorted(evenements, key=lambda paire: position(paire[0])):
            debut = position(t["debut"])
            if debut <= validation:
                continue
            jour = self.day(position(t)[0])
            resultat = r["resultat"]
            if t["resultat"] == "echec" and len(self.v.objectifs_admis(self.ex.get(t["exercice_id"], {"competences": []}))) == 1:
                resultat = "echec"
            if resultat == "autonome" and (self.day(debut[0]) <= base or not self.revision_distincte(t, skill)):
                resultat = "immediat_ou_inconnu"
            else:
                base = jour
            yield t, r, jour, resultat

    def critere_attribuable(self, t, ex, skill):
        cibles = self.v.objectifs_admis(ex)
        if skill not in cibles:
            return False
        if len(cibles) == 1:
            return True
        # Une synthèse ne multiplie pas une observation commune en plusieurs réussites.
        requis = set(self.comps[skill]["criteres_pratiques"])
        autres = {texte_normalise(c).casefold() for k in cibles - {skill}
                  for c in self.comps[k]["criteres_pratiques"]}
        attestes = set(t.get("attestation", {}).get("criteres_observes", ()))
        observations = {p["critere"] for p in t.get("points_observes", ())
                        if p["competence_id"] == skill and p["constat"] == "reussi"}
        return (bool(requis) and requis <= (attestes | observations) and
                all(texte_normalise(c).casefold() not in autres for c in requis))

    def reviews(self):
        intervals = self.data["intervalles_jours"]
        if intervals != sorted(set(intervals)):
            self.errors.append("Suivi : intervalles non strictement croissants")
        recalls = self.v.indexer(self.data["rappels"], "competence_id", "rappels")
        today = self.day(self.cutoff)
        credited = defaultdict(dict)
        bases = defaultdict(set)
        reprises = defaultdict(list)
        resultats_par_tentative = {}
        traces = defaultdict(list)
        for item in self.data["revisions"]:
            before = len(self.errors)
            skill, day = item["competence_id"], date.fromisoformat(item["date"])
            self.v.lien(skill, self.comps, "révision")
            if day > today:
                self.errors.append(f"{skill} : révision postérieure à l'arrêté")
            if "tentative_id" in item:
                t = self.v.lien(item["tentative_id"], self.ts, "révision")
                if t:
                    traces[skill].append((t, item))
                    pair = (skill, t["id"])
                    if self.data["schema_version"] == VERSION_CIBLES:
                        if pair in resultats_par_tentative:
                            self.errors.append(f"{skill} : révision répétée sur la même tentative")
                        if t["remise"] != "finale" or ("passage_id" in t and t["passage_id"] not in self.documented):
                            self.errors.append(f"{skill} : révision sans remise exploitable")
                        if ("aide" in item or item["resultat"] == "aidee") and t["autonome"]:
                            self.errors.append(f"{skill} : aide incompatible avec une tentative autonome")
                        if t["resultat"] not in {"reussite", "echec"}:
                            self.errors.append(f"{skill} : résultat de révision indéterminé")
                        if item["resultat"] == "autonome" and not t.get("criteres_pratiques_respectes"):
                            self.errors.append(f"{skill} : critères non constatés")
                        if item["resultat"] == "echec" and t["resultat"] == "reussite":
                            self.errors.append(f"{skill} : échec contredit par la remise")
                    precedente = resultats_par_tentative.setdefault(pair, item["resultat"])
                    if precedente != item["resultat"]:
                        self.errors.append(f"{skill} : résultats de révision contradictoires pour la même tentative")
                    ex = self.ex.get(t["exercice_id"], {})
                    if skill not in ex.get("competences", []) or self.day(position(t)[0]) != day:
                        self.errors.append(f"{skill} : tentative de révision incompatible")
                    if self.data["schema_version"] == VERSION_CIBLES and (
                            skill not in self.v.objectifs_admis(ex) or
                            ("evaluation_id" in t and skill not in self.evals.get(t["evaluation_id"], {}).get("competences", []))):
                        self.errors.append(f"{skill} : capacité non observable sur ce travail")
                    if item["resultat"] == "autonome":
                        indirect = item["origine"] == "indirecte"
                        ecart = any(p["competence_id"] == skill and p["constat"] == "ecart"
                                    for p in t.get("points_observes", ()))
                        if (not ex or not self.autonome(t, exercice_complet=False) or ecart or
                                (self.data["schema_version"] == VERSION_CIBLES and
                                 not self.critere_attribuable(t, ex, skill)) or
                                t["id"] in self.invalid_attempts or t["remise"] != "finale" or
                                t["resultat"] != "reussite" or t.get("criteres_pratiques_respectes") is False or
                                (indirect and (skill not in self.comps or not type_admis(ex, self.comps[skill], self.pratiques) or
                                               not t.get("criteres_pratiques_respectes"))) or
                                not any(d < position(t["debut"]) for d in self.decisions[skill])):
                            self.errors.append(f"{skill} : réactivation autonome non étayée")
                        if t["id"] in credited[skill]:
                            self.errors.append(f"{skill} : tentative de révision déjà créditée")
                        if len(self.errors) == before and (self.data["schema_version"] != VERSION_CIBLES or
                                                           t.get("rappel_immediat") is False):
                            credited[skill][t["id"]] = day
            elif item["resultat"] == "autonome":
                self.errors.append(f"{skill} : réactivation autonome sans tentative")
            if len(self.errors) == before:
                bases[skill].add(day)
                reprises[skill].append((day, item["resultat"]))
        for skill, recall in recalls.items():
            decisions = self.decisions[skill]
            if not decisions or recall["palier"] >= len(intervals):
                self.errors.append(f"{skill} : rappel sans validation ou palier inconnu")
                continue
            base = date.fromisoformat(recall["date_base"])
            bases[skill].update(self.day(stamp) for stamp, _ in decisions)
            last_use = self.states[skill].get("derniere_utilisation")
            if last_use:
                bases[skill].add(date.fromisoformat(last_use))
            if base > today or base < self.day(min(decisions)[0]) or base not in bases[skill]:
                self.errors.append(f"{skill} : date de base du rappel incohérente")
            validation = self.day(max(decisions)[0])
            if self.data["schema_version"] == VERSION_CIBLES:
                eligibles = {t["id"] for t, _, _, etat in self.revisions_datees(skill, traces[skill])
                             if etat == "autonome"}
                credited[skill] = {i: d for i, d in credited[skill].items() if i in eligibles}
            dates = [d for d in credited[skill].values() if d >= validation]
            recente = max([validation, *dates, *([date.fromisoformat(last_use)] if last_use else [])])
            if base < recente:
                self.errors.append(f"{skill} : base de rappel antérieure à la dernière preuve ou utilisation significative")
            # An unsuccessful or partial review may shorten the interval; the existing
            # journal does not distinguish every strategy used with assistance.
            limite = max((d for d, resultat in reprises[skill] if resultat != "autonome"), default=date.min)
            if self.data["schema_version"] == VERSION_CIBLES:
                # Ne pas exiger deux paliers pour des observations le même jour local.
                succes = len({d for d in dates if d > max(limite, validation)})
            else:
                succes = sum(d > limite for d in dates)
            if recall["palier"] < min(succes, len(intervals) - 1):
                self.errors.append(f"{skill} : palier sans avancement après révision autonome")
            if recall["palier"] > sum(d <= base for d in credited[skill].values()):
                self.errors.append(f"{skill} : palier sans révisions autonomes distinctes suffisantes")
        self.v.indexer(self.data["recommandations"], "id", "recommandations")
        for item in self.data["recommandations"]:
            if "competence_id" in item:
                self.v.lien(item["competence_id"], self.comps, item["id"])
            if item["type"] != "revision" or item["statut"] not in {"proposee", "acceptee"}:
                continue
            recall = recalls.get(item["competence_id"])
            if (not recall or recall["mode"] == "desactive" or
                    (recall["mode"] == "suspendu" and today <= date.fromisoformat(recall["suspendu_jusqu_au"]))):
                self.errors.append(f"{item['id']} : rappel inactif, recommandation active")
                continue
            if recall["palier"] >= len(intervals):
                continue
            level = int(recall["palier"])
            delay = intervals[level]
            if recall["mode"] == "renforce":
                delay = intervals[level - 1] if level else 1
            gap = date.fromisoformat(item["echeance"]) - date.fromisoformat(recall["date_base"])
            if gap.days != delay:
                self.errors.append(f"{item['id']} : échéance active incompatible avec le palier")

    def sessions(self):
        self.v.indexer(self.data["seances"], "id", "séances")
        for session in self.data["seances"]:
            key = session["id"]
            start = instant(session["debut"])
            end = instant(session["fin"]) if "fin" in session else self.cutoff
            self.v.duree(session, key, start, end)
            if end < start or end > self.cutoff:
                self.errors.append(f"{key} : chronologie de séance incohérente")
            for field, section in (("competence_id", "competences"), ("cours_id", "cours"), ("evaluation_id", "evaluations")):
                if field in session:
                    self.v.lien(session[field], self.v.index[section], key)
            if "exercice_id" in session:
                self.v.exercice_version(session["exercice_id"], session["exercice_version"], key)
            self.v.liens(session.get("abordees", []), "competences", key)
            linked = []
            for tid in session["tentatives"]:
                t = self.v.lien(tid, self.ts, key)
                if t and not (start <= position(t["debut"])[0] <= position(t)[0] <= end):
                    self.errors.append(f"{key} : tentative hors du créneau")
                if t is not None:
                    linked.append(t)
            mesures = {}
            for champ in ("temps_actif_s", "temps_ecoule_s"):
                if champ in session:
                    mesures[champ] = fenetres_mesurees(linked, champ)
                    if duree(reserver(mesures[champ])) > session[champ]:
                        self.errors.append(f"{key} : {champ} de séance insuffisant pour les tentatives liées")
            if len(mesures) == 2 and not self.errors:
                ok = conjointes(mesures["temps_actif_s"], mesures["temps_ecoule_s"],
                                session["temps_actif_s"], session["temps_ecoule_s"])
                if ok is None:
                    self.errors.append(f"{key} : chevauchements trop complexes pour conclure")
                elif not ok:
                    self.errors.append(f"{key} : temps actif et écoulé incompatibles sur ces créneaux")
            if "statut_evaluation" in session:
                self.etat_passage(session, linked, end)

    def etat_passage(self, session, linked, end):
        key = session["id"]
        evaluation = session["evaluation_id"]
        candidats = {t["passage_id"] for t in linked if t.get("evaluation_id") == evaluation}
        passage = session.get("passage_id")
        if not passage and len(candidats) == 1:
            passage = next(iter(candidats))
        if not passage or candidats - {passage}:
            self.errors.append(f"{key} : passage de la séance indéterminé ou contradictoire")
            self.bloques.update(candidats)
            if passage:
                self.bloques.add(passage)
            return
        r = self.results.get(passage)
        statut = session["statut_evaluation"]
        incompatible = r is not None and r["evaluation_id"] != evaluation
        if r and r["remise_finale"]:
            final = r.get("soumission_finale")
            remise_avant_sortie = final is not None and position(final)[0] <= end
            if statut == "abandonnee" or (statut == "soumise") != remise_avant_sortie:
                incompatible = True
        elif statut == "soumise":
            incompatible = True
        if incompatible:
            self.bloques.add(passage)
            self.errors.append(f"{key} : état de l'épreuve incompatible avec la remise du passage {passage}")

    def projets(self):
        for item in self.data["projets"]:
            project = self.v.lien(item["projet_id"], self.v.index["projets"], "résultat de projet")
            day = date.fromisoformat(item["date"])
            if day > self.day(self.cutoff):
                self.errors.append("Résultat de projet postérieur à l'arrêté")
            if project and any(not any(self.day(d[0]) <= day for d in self.decisions[skill]) for skill in project["competences"]):
                self.errors.append(f"{project['id']} : compétences du projet non établies")

    def rectifier(self, avis):
        """Projection révocable sur les originaux, jamais une réécriture du relevé."""
        if not avis:
            return
        ids, retraits = set(), {}
        for a in avis:
            key, ex = a["passage_id"], a["exercice_id"]
            r = self.results.get(key)
            if (key not in self.regles or key not in self.documented or
                    not instant(r["date"]) <= instant(a["date"]) <= self.cutoff):
                self.errors.append(f"{a['id']} : rectificatif du registre incohérent")
                continue
            ids.add(a["id"])
            retraits[key, ex] = a["motif"]
        if self.errors:
            return

        self.ecartees = {t["id"] for t in self.ts.values()
                         if (t.get("passage_id"), t["exercice_id"]) in retraits}
        self.decisions.clear()
        suspendues, plafonnees = [], set()
        for when, skill, verdict, limites, essais in self.validations:
            # On ne fabrique aucune nouvelle série. Garder les minima les plus exigeants
            # de la série initiale, y compris si l’exercice retiré les portait.
            minimum = max(self.seuil_effectif(t, skill, limites, "preuves_min") for t in essais)
            valides = [t for t in essais if t["id"] not in self.ecartees and not self.missing_prerequisites(t)]
            if len(valides) < minimum or all(t["rappel_immediat"] for t in valides):
                suspendues.append(dict(unite=skill, preuves=verdict["preuves"]))
                continue
            self.decisions[skill].append(when)
            # Une exclusion ne promeut jamais un acquis fragile.
            plafonnees.discard(skill)
            if verdict["statut"] == "fragile" and all(
                    t["score"] >= self.seuil_effectif(t, skill, limites, "acquise") for t in valides):
                plafonnees.add(skill)
            self.states[skill] = {**verdict, "competence_id": skill, "preuves": [t["id"] for t in valides],
                                  "score": min(t["score"] for t in valides)}
        for skill in self.states:
            if not self.decisions.get(skill):
                self.states[skill] = {"competence_id": skill, "statut": "non_acquise"}

        for t in self.ts.values():
            if "evaluation_id" in t and self.missing_prerequisites(t):
                self.ecartees.add(t["id"])
                retraits.setdefault((t["passage_id"], t["exercice_id"]), "prerequis_suspendu")
        notes = {}
        for key in sorted(self.documented):
            resultat = self.results[key]
            if self.ecartees.isdisjoint(resultat["tentatives"]):
                continue
            ev = self.evals[resultat["evaluation_id"]]
            bareme = {p["exercice_id"]: p["points"] for p in ev["bareme"]}
            copies = {self.ts[i]["exercice_id"]: self.ts[i] for i in resultat["tentatives"]
                      if i not in self.ecartees}
            originale = Fraction(str(resultat["score"]))
            note = dict(initiale=afficher_note(originale), recalculee=None, retenue=None,
                        motifs={i: retraits[key, i] for i in bareme if i not in copies})
            if copies and self.regles.get(key, {}).get("incident_tuteur") == "neutraliser_sans_baisse":
                nouvelle = note_ponderee(copies, bareme)
                note.update(recalculee=afficher_note(nouvelle), retenue=afficher_note(max(originale, nouvelle)))
            notes[key] = note
        # Signaler les effets indirects à reprendre, sans déclencher ni réactiver de rappel.
        touches = {v["unite"] for v in suspendues}
        for ident in self.ecartees:
            touches.update(self.v.objectifs_admis(self.ex[self.ts[ident]["exercice_id"]]))
        rappels = sorted(r["competence_id"] for r in self.data["rappels"] if r["competence_id"] in touches)
        recommandations = sorted(r["id"] for r in self.data["recommandations"]
                                  if r.get("competence_id") in touches and r["statut"] in {"proposee", "acceptee"})
        projets = sorted({p["projet_id"] for p in self.data["projets"]
                          if touches.intersection(self.v.index["projets"][p["projet_id"]]["competences"])})
        self.rectification = dict(avis=sorted(ids), tentatives_ecartees=sorted(self.ecartees),
                                  validations_suspendues=suspendues, fragiles_maintenues=sorted(plafonnees), notes=notes,
                                  a_revoir=dict(rappels=rappels, recommandations=recommandations, projets=projets))


def passage_seance(j, s):
    if "passage_id" in s:
        return s["passage_id"]
    return next(j.ts[t]["passage_id"] for t in s["tentatives"]
                if j.ts[t].get("evaluation_id") == s["evaluation_id"])


def protection_passage(j):
    """Une autre séance ou un changement d'objectif ne clôt pas une épreuve."""
    if j is None:
        return None
    par_passage = defaultdict(list)
    for pid, o in j.v.ouvertures.items():
        if position(o)[0] <= j.cutoff:
            par_passage[pid] = []
    for s in j.data["seances"]:
        if "statut_evaluation" in s:
            par_passage[passage_seance(j, s)].append(s)
    # Un résultat déclaré, même documenté, ne prouve pas la clôture.
    # Examiner aussi les passages sans séance liée ou sans première copie.
    for pid in j.results:
        par_passage.setdefault(pid, [])
    for t in j.ts.values():
        if "passage_id" in t:
            par_passage.setdefault(t["passage_id"], [])
    en_attente = []
    for pid, visites in sorted(par_passage.items()):
        r = j.results.get(pid, {})
        if pid in j.documented and r.get("remise_finale") and r.get("soumission_finale"):
            if pid not in j.regles:
                return dict(action="verifier_passage_sans_retour", passage=pid)
            continue
        if not visites:
            return dict(action="verifier_passage_sans_retour", passage=pid)
        visites.sort(key=lambda s: instant(s["debut"]))
        s = visites[-1]
        if any(instant(v["debut"]) == instant(s["debut"]) or "fin" not in v
               or instant(v["fin"]) > instant(s["debut"]) for v in visites[:-1]):
            return dict(action="verifier_passage_sans_retour", passage=pid)
        o = j.v.ouvertures.get(pid, {})
        ev = j.evals[s["evaluation_id"]]
        regle = ev.get("regle_validation", {})
        limite = instant(s["fin"]) if "fin" in s else j.cutoff
        if (not o or o["evaluation_id"] != ev["id"] or o["concordance_sujet"] != "confirmee" or
                regle.get("id") != o["regle_id"] or regle.get("version") != o["regle_version"] or
                o["empreinte_sujet"] != empreinte_document(sujet_public(j.v.catalogue, ev, j.ex)) or
                position(o)[0] > limite or (pid in j.starts and position(o) > j.starts[pid]) or
                s["statut_evaluation"] == "soumise"):
            return dict(action="verifier_passage_sans_retour", passage=pid)
        if any(not any(d < position(o) for d in j.decisions[p]) for p in regle.get("prerequis", ())):
            return dict(action="verifier_passage_sans_retour", passage=pid)
        if s["statut_evaluation"] == "abandonnee":
            if (s["statut"] != "terminee" or "fin" not in s or
                    any(t.get("passage_id") == pid and position(t)[0] > limite for t in j.ts.values())):
                return dict(action="verifier_passage_sans_retour", passage=pid)
            continue
        en_attente.append(dict(action="reprendre_sans_retour", seance=s["id"], passage=pid,
                               regle=o["regle_id"], version=o["regle_version"], evaluation=ev["id"],
                               etat=s["statut_evaluation"]))
    if len(en_attente) > 1:
        return dict(action="identifier_passage_sans_retour")
    return en_attente[0] if en_attente else None
