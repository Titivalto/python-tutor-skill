"""Faisabilité des mesures imbriquées. Un instant actif est nécessairement écoulé."""
from fractions import Fraction


def reserver(fenetres, initial=()):
    """Réserver au plus tard, sans compter deux fois une zone commune."""
    reserves = list(initial)
    for fin, debut, duree in sorted(fenetres):
        recouvert = sum(max(0, min(b, fin) - max(a, debut)) for a, b in reserves)
        reste = duree - recouvert
        if reste <= 0:
            continue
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
    return reserves


def duree(reserves):
    return sum(b - a for a, b in reserves)


def _realisable(lignes, n):
    """Ax ≤ b, x ≥ 0. Simplexe dual à objectif nul, pivots de Bland, fractions exactes."""
    libres = list(range(n))
    base = list(range(n, n + len(lignes)))
    for _ in range(4096):
        i = min((i for i, l in enumerate(lignes) if l[-1] < 0), key=base.__getitem__, default=None)
        if i is None:
            return True
        ligne = lignes[i]
        j = min((j for j in range(n) if ligne[j] < 0), key=libres.__getitem__, default=None)
        if j is None:
            return False
        pivot, ligne[j] = Fraction(ligne[j]), 1
        lignes[i] = [v / pivot for v in ligne]
        for k, autre in enumerate(lignes):
            if k != i and autre[j]:
                facteur, autre[j] = autre[j], 0
                lignes[k] = [v - facteur * u for v, u in zip(autre, lignes[i])]
        libres[j], base[i] = base[i], libres[j]
    return None  # Données trop complexes. Ne déduire ni durée ni impossibilité.


def conjointes(actif, ecoule, plafond_actif, plafond_ecoule):
    """Appeler après les contrôles individuels. True, False ou None si hors budget."""
    # Une répartition concrète suffit le plus souvent. Un échec du glouton
    # n'est pas une preuve d'incompatibilité, car une autre répartition peut convenir.
    if plafond_actif == plafond_ecoule or duree(reserver(ecoule, reserver(actif))) <= plafond_ecoule:
        return True
    bords = sorted({t for fin, debut, n in ecoule if n for t in (debut, fin)})
    n = len(bords) - 1
    if n > 96 or len(actif) + len(ecoule) > 512:
        return None
    # Deux variables par tranche, activité puis reste du temps écoulé.
    lignes = [[1]*n + [0]*n + [Fraction(plafond_actif)], [1]*(2*n) + [Fraction(plafond_ecoule)]]
    for i, (a, b) in enumerate(zip(bords, bords[1:])):
        unite = [int(j == i) for j in range(n)]
        lignes.append(unite * 2 + [b-a])
    for groupe, inclure_reste in ((actif, False), (ecoule, True)):
        for fin, debut, minimum in groupe:
            if minimum:
                zone = [-int(debut <= t < fin) for t in bords[:-1]]
                lignes.append(zone + (zone if inclure_reste else [0]*n) + [-minimum])
    return _realisable(lignes, 2*n)
