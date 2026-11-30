"""Cohérence du journal d'un apprenant pour une version de catalogue."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from contrats import MODES_PREUVE, confidentialite, empreinte, prerequis_exercice
from regles import VERSION, criteres_requis, empreinte_document, empreinte_ouverture, erreurs_regle, sujet_public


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


def temps_minimal(tentatives, champ):
    """Minimum commun compatible avec des mesures partielles sur des créneaux chevauchants."""
    def secondes(event):
        t = instant(event["date"])
        delta = t.seconde_utc - datetime(1970, 1, 1, tzinfo=timezone.utc)
        return delta // timedelta(seconds=1) + Fraction(t.fraction)

    reserves = []
    fenetres = sorted((secondes(t), secondes(t["debut"]), t.get(champ, 0)) for t in tentatives)
    for fin, debut, duree in fenetres:
        recouvert = sum(max(0, min(b, fin) - max(a, debut)) for a, b in reserves)
        reste = duree - recouvert
        if reste <= 0:
            continue
        # Reserve the still-needed time as late as possible; later windows can share it.
        droite = fin
        ajouts = []
        for a, b in reversed(reserves):
            if b <= debut or droite <= debut or reste <= 0:
                break
            if a >= droite:
                continue
            n = min(reste, max(0, droite - max(b, debut)))
            if n:
                ajouts.append((droite - n, droite))
                reste -= n
            droite = min(droite, a)
        if reste > 0:
            ajouts.append((droite - reste, droite))
        reserves = sorted(reserves + ajouts)
    return sum(b - a for a, b in reserves)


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
        self.digests = {k: empreinte(v) for k, v in self.ex.items()}
        self.by_content = defaultdict(list)
        self.starts = {}
        self.decisions = defaultdict(list)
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
                self.by_content[self.digests[ex["id"]]].append(t)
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
        for key, r in self.results.items():
            if r["statut_preuve"] != "documentee":
                continue
            ev = self.evals.get(r["evaluation_id"])
            opening = self.v.ouvertures.get(key)
            if not (self.data["schema_version"] == self.v.catalogue["schema_version"] == VERSION and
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
        return state.get("seuils_appliques", self.data["seuils"])

    def seuil_effectif(self, t, skill, limits, field):
        rule = self.regles[t["passage_id"]]
        public = rule.get("seuils_par_competence", {}).get(skill, rule["seuils"])
        return max(limits[field], rule["seuils"][field], public[field])

    def admissible(self, t, skill, limits=None):
        ex = self.ex.get(t["exercice_id"])
        ev = self.evals.get(t.get("evaluation_id"))
        r = self.results.get(t.get("passage_id"))
        att = t.get("attestation", {})
        if not (ex and ev and r and skill in ex["competences"] and skill in ev["competences"] and
                ex["id"] in ev["exercices"] and r["evaluation_id"] == ev["id"] and
                ev["mode"] in MODES_PREUVE and t["id"] not in self.invalid_attempts and
                ex["usage"] != "entrainement" and ex["type"] in self.pratiques and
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
        for other in self.by_content[self.digests[ex["id"]]]:
            if other["id"] == t["id"]:
                continue
            if position(other["debut"]) < position(t["debut"]):
                return False
            if (other["indices_vus"] or other["correction_vue"]) and position(other) <= position(t):
                return False
        return True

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
            if self.data["schema_version"] == VERSION:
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
            # Use the exact JSON numbers, including integral decimal and exponent forms.
            weights = {i: Fraction(str(w)) for i, w in weights.items()}
            earned = sum(Fraction(str(t["score"])) * weights[i] for i, t in by_ex.items())
            hundredths = earned * 100 / sum(weights.values())
            rounded = (2 * hundredths.numerator + hundredths.denominator) // (2 * hundredths.denominator)
            if Fraction(rounded, 100) != Fraction(str(r["score"])):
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
            for verdict in [*state.get("validations_anterieures", []), state]:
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
        contents = {self.digests[t["exercice_id"]] for t in attempts}
        contexts = {self.ex[t["exercice_id"]]["contexte_id"] for t in attempts}
        if (len(attempts) < minimum or len(contents) != len(attempts) or
                len(contexts) != len(attempts) or all(t["rappel_immediat"] for t in attempts)):
            self.errors.append(f"{skill} : preuves distinctes autonomes insuffisantes")
            return False
        score = min(t["score"] for t in attempts)
        acquired = all(t["score"] >= self.seuil_effectif(t, skill, limits, "acquise") for t in attempts)
        if verdict["score"] != score or verdict["statut"] != ("acquise" if acquired else "fragile"):
            self.errors.append(f"{skill} : score ou statut incompatible avec les preuves")
            return False
        return True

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
        for item in self.data["revisions"]:
            before = len(self.errors)
            skill, day = item["competence_id"], date.fromisoformat(item["date"])
            self.v.lien(skill, self.comps, "révision")
            if day > today:
                self.errors.append(f"{skill} : révision postérieure à l'arrêté")
            if "tentative_id" in item:
                t = self.v.lien(item["tentative_id"], self.ts, "révision")
                if t:
                    pair = (skill, t["id"])
                    precedente = resultats_par_tentative.setdefault(pair, item["resultat"])
                    if precedente != item["resultat"]:
                        self.errors.append(f"{skill} : résultats de révision contradictoires pour la même tentative")
                    ex = self.ex.get(t["exercice_id"], {})
                    if skill not in ex.get("competences", []) or self.day(position(t)[0]) != day:
                        self.errors.append(f"{skill} : tentative de révision incompatible")
                    if item["resultat"] == "autonome":
                        indirect = item["origine"] == "indirecte"
                        if (not t["autonome"] or t["indices_vus"] or t["correction_vue"] or
                                t["id"] in self.invalid_attempts or t["remise"] != "finale" or
                                t["resultat"] != "reussite" or t.get("criteres_pratiques_respectes") is False or
                                (indirect and (ex.get("type") not in self.pratiques or
                                               not t.get("criteres_pratiques_respectes"))) or
                                not any(d < position(t["debut"]) for d in self.decisions[skill])):
                            self.errors.append(f"{skill} : réactivation autonome non étayée")
                        if t["id"] in credited[skill]:
                            self.errors.append(f"{skill} : tentative de révision déjà créditée")
                        if len(self.errors) == before:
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
            dates = [d for d in credited[skill].values() if d >= validation]
            recente = max([validation, *dates, *([date.fromisoformat(last_use)] if last_use else [])])
            if base < recente:
                self.errors.append(f"{skill} : base de rappel antérieure à la dernière preuve ou utilisation significative")
            # An unsuccessful or partial review may shorten the interval; the existing
            # journal does not distinguish every strategy used with assistance.
            limite = max((d for d, resultat in reprises[skill] if resultat != "autonome"), default=date.min)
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
            linked = []
            for tid in session["tentatives"]:
                t = self.v.lien(tid, self.ts, key)
                if t and not (start <= position(t["debut"])[0] <= position(t)[0] <= end):
                    self.errors.append(f"{key} : tentative hors du créneau")
                if t is not None:
                    linked.append(t)
            for champ in ("temps_actif_s", "temps_ecoule_s"):
                if champ in session and temps_minimal(linked, champ) > session[champ]:
                    self.errors.append(f"{key} : {champ} de séance insuffisant pour les tentatives liées")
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
