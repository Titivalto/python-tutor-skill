"""Comparaison hors ligne facultative sans données réelles ni installation de FSRS."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from statistics import mean
import argparse
import json
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
try:
    from revisions import avancer
finally:
    sys.path.pop(0)


ROUE = "53c9f3fa971cbb7cc8e16e920b7cb83720e82e9139d0b622a3954cd2444e36b1"
GRAINE = 130410
MONDES = {"rapide": 6, "modere": 18, "lent": 54}
DELAIS = (3, 7, 15, 30)
N = 180
DEBUT = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)


def memoire(demi_vie, ecart, acquis):
    # Monde artificiel indépendant des deux ordonnanceurs.
    return 2 ** (-ecart / (demi_vie * (1 + 0.35 * acquis ** 0.5)))


def histories(demi_vie):
    rng = random.Random(GRAINE + demi_vie)
    for i in range(N):
        acquis, jour, historique = 0, 0, []
        for n in range(12):
            ecart = rng.choice((1, 2, 4, 6, 9, 13, 22, 35))
            jour += ecart
            aide = rng.random() < 0.20
            reussi = rng.random() < memoire(demi_vie, ecart, acquis)
            historique.append((n, jour, aide, reussi))
            if reussi and not aide:
                acquis += 1
        yield i, historique


def indicateurs(valeurs):
    n = len(valeurs)
    brier = mean((p - y)**2 for p, y, _ in valeurs)
    classes = [[] for _ in range(10)]
    for p, y, _ in valeurs:
        classes[min(9, int(p * 10))].append(p - y)
    ece = sum(abs(sum(g)) for g in classes) / n
    return dict(n=n, brier=round(brier, 6), ece=round(ece, 6),
                dus=sum(d for _, _, d in valeurs), reussites=sum(y for _, y, _ in valeurs))


def machine(fsrs, cible=0.90):
    return fsrs.Scheduler(learning_steps=(), relearning_steps=(), desired_retention=cible, enable_fuzzing=False)


def init(fsrs, moteur, i):
    carte = fsrs.Card(card_id=i+1, due=DEBUT)
    return moteur.review_card(carte, fsrs.Rating.Good, review_datetime=DEBUT)[0]


def observations(fsrs, demi_vie, succes="Good"):
    moteur = machine(fsrs)
    simple, complexe, exclus = [], [], 0
    proxies = {80: [], 95: []}
    for i, historique in histories(demi_vie):
        carte = init(fsrs, moteur, i)
        base = palier = 0
        for n, jour, aide, reussi in historique:
            if aide:
                exclus += int(n >= 4)
                continue
            date = DEBUT + timedelta(days=jour)
            if n >= 4:
                # Proxy de risque pour ce banc uniquement. Le produit ne prédit pas de probabilité.
                intervalle = DELAIS[palier]
                p = 0.90 ** ((jour - base) / intervalle)
                simple.append((p, reussi, jour - base >= intervalle))
                for cible, valeurs in proxies.items():
                    valeurs.append(((cible/100) ** ((jour-base)/intervalle), reussi, jour-base >= intervalle))
                r = moteur.get_card_retrievability(carte, current_datetime=date)
                complexe.append((r, reussi, date >= carte.due))
            note = getattr(fsrs.Rating, succes) if reussi else fsrs.Rating.Again
            carte, _ = moteur.review_card(carte, note, review_datetime=date)
            palier = avancer(palier, "autonome" if reussi else "echec", len(DELAIS))
            base = jour
    return dict(aides_ecartees=exclus, paliers=indicateurs(simple), fsrs=indicateurs(complexe),
                sensibilite_proxy={str(p): indicateurs(v) for p, v in proxies.items()})


def boucle(fsrs, demi_vie, cible=None):
    """J1–90 selon les dates proposées, puis même test à J91. Tirages communs par carte et jour."""
    moteur = machine(fsrs, cible) if cible else None
    rng = random.Random(GRAINE + 10_000 + demi_vie)
    total = corrections = retenus = 0
    disponibilite = 0.0
    for i in range(N):
        base = acquis = palier = 0
        if moteur:
            carte = init(fsrs, moteur, i)
        for jour in range(1, 92):
            tirage = rng.random()
            date = DEBUT + timedelta(days=jour)
            prob = memoire(demi_vie, jour - base, acquis)
            if jour > 61:
                disponibilite += prob
            if jour == 91:
                retenus += tirage < prob
                break
            due = date >= carte.due if moteur else jour - base >= DELAIS[palier]
            if not due:
                continue
            ok = tirage < prob
            total += 1
            corrections += not ok
            acquis += ok
            base = jour
            if moteur:
                note = fsrs.Rating.Good if ok else fsrs.Rating.Again
                carte, _ = moteur.review_card(carte, note, review_datetime=date)
            else:
                palier = avancer(palier, "autonome" if ok else "echec", len(DELAIS))
    return dict(rappels=total, echecs=corrections, reussites_j91=retenus, cartes=N,
                probabilite_moyenne_j62_j91=round(disponibilite / (30 * N), 6))


def comparer(roue):
    if sha256(roue.read_bytes()).hexdigest() != ROUE:
        raise ValueError("Roue FSRS 6.3.4 différente du témoin")
    sys.path.insert(0, str(roue.resolve()))
    try:
        import fsrs
        if Path(fsrs.__loader__.archive).resolve() != roue.resolve():
            raise ValueError("FSRS chargé depuis un autre emplacement")
        mondes = {}
        for nom, duree in MONDES.items():
            direct = observations(fsrs, duree)
            stress = observations(fsrs, duree, "Hard")
            assert direct["paliers"] == stress["paliers"]
            assert direct["fsrs"]["n"] + direct["aides_ecartees"] == N*8
            assert direct["fsrs"]["reussites"] == direct["paliers"]["reussites"]
            charge = {"paliers": boucle(fsrs, duree)}
            for pct in (85, 90, 95):
                charge["fsrs_"+str(pct)] = boucle(fsrs, duree, pct/100)
            mondes[nom] = dict(demi_vie=duree, retrospectif=direct, sensibilite_hard=stress["fsrs"], boucle=charge)
        return dict(nature="simulation_synthetique_non_humaine", graine=GRAINE, cartes_par_monde=N,
                    version_fsrs="6.3.4", sha256=ROUE, poids=list(machine(fsrs).parameters), delais=DELAIS,
                    mondes=mondes)
    finally:
        sys.path.pop(0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--roue", type=Path, required=True)
    print(json.dumps(comparer(cli.parse_args().roue), indent=2, sort_keys=True))
