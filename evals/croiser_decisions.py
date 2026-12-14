"""Plan binaire à 64 lignes. Les vingt facteurs restent des représentants des exigences."""
from copy import deepcopy
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from bilans import bilan
    from conseil import conseiller
    from migration import migrer_projet
    from moteur import Budget, Epreuve, ETAPES
    from parcours import proposer
    from personnalisation import choix_locaux, tendances
    from profil import charger, exporter, nouveau, preferences
    from revisions import calendrier
    from transfert import transferer
finally:
    sys.path.pop(0)


FACTEURS = [
    "lecture ou production admise", "diagnostic progressif ou rapide et niveau avancé déclaré",
    "notion nouvelle ou exemple déjà travaillé", "visuel absent ou demandé",
    "réussites ou même erreur récurrente", "poids uniforme ou objectif renforcé",
    "budget confortable ou échéance dans la réserve", "énergie haute ou basse",
    "séance ordinaire ou épreuve active", "rappels ciblés seuls ou usage indirect aidé",
    "source constante ou modifiée", "journal intact ou rectificatif du tuteur",
    "méthode libre ou préférence texte", "lien local ou appel indirect",
    "transfert refusé ou autorisé entre projets", "bilan refusé ou détaillé",
    "confiance refusée ou activée", "en mémoire ou après relecture du profil",
    "visuel indisponible ou moyen vérifié", "journal ordonné ou rejoué en ordre inverse",
]


def combinaisons():
    # 20 masques non nuls distincts avec même bit de tête.
    # Chaque paire et chaque triplet sont linéairement indépendants sur F2.
    for n in range(64):
        yield tuple(bool((n & (32 + i)).bit_count() % 2) for i in range(len(FACTEURS)))


def croisement(ligne, repertoire):
    etat = dict(enumerate(ligne, 1))
    cas = f.Cas()
    cas.setUp()
    src = cas.dossier()
    cas.projet("watt")
    for n in range(1, 4):
        t = cas.essai(n, estimation=90 if etat[5] else 40, reussi=not etat[5])
        if etat[5]:
            t["points_observes"][0]["hypothese"] = "calcul"
    if etat[10]:
        cas.essai(4, aide=True, revision="aidee", soutien="syntaxe")
    if etat[12]:
        cas.retrait()
    poids = dict(predire=1, expliquer=4 if etat[6] else 1, lire=1)
    if etat[1]:
        poids["produire"] = 2
    cas.plan = proposer(cas.cat, "demo", ["soutenance", "creer_application"] if etat[1] else ["soutenance"],
                        niveau="avance" if etat[2] else None, diagnostic="rapide" if etat[2] else "progressif",
                        poids=poids)
    d = cas.dossier()
    avant = deepcopy(d.vue)
    if etat[20]:
        for k in ("tentatives", "seances", "evaluations", "competences"):
            cas.s[k].reverse()
        d = cas.dossier()
        assert d.vue == avant
    p = preferences(nouveau("demo"), confiance=etat[17], methode="texte" if etat[13] else None,
                    bilan="detaille" if etat[16] else "aucun", questions_facultatives=False)
    if etat[18]:
        chemin = repertoire / ("p-" + "".join(str(int(x)) for x in ligne) + ".json")
        exporter(p, chemin)
        assert p == charger(chemin)
        p = charger(chemin)
    choix = choix_locaux(d, p, autorise=True)
    analyse = tendances(d, choix)
    assert bool(analyse["groupes"][0]["calibration"]) == etat[17]
    assert analyse["groupes"][0]["essai"] is None
    r = next(r for r in calendrier(d)["rappels"] if r["unite"] == "lire")
    assert r["palier"] == 0 and bool(r["historique"]) == etat[10]
    assert d.vue["unites"]["lire"]["etat"] == "maitrise"
    assert (d.vue["unites"]["predire"]["etat"] == "fragile") != etat[12]
    assert bool(d.vue.get("difficultes")) == etat[5]
    assert d.vue["global_parcours"]["maitrise"]["numerateur"] == 1
    assert d.vue["global_parcours"]["maitrise"]["denominateur"] == sum(poids.values())
    texte = "def valeur(x):return x+1\ndef signal(x):return valeur(x)"
    a = dict(projet="lampe", version="a", complet=True, modules={"m": texte})
    b = dict(a, version="b", modules={"m": texte.replace("+1", "+2") if etat[11] else texte})
    lien = "m.signal" if etat[14] else "m.valeur"
    options = dict(autorise=True, avant=a, apres=b, liens={"predire": [lien]})
    mig = migrer_projet(d, **options)
    assert ("predire" in mig["revalidation"]) == etat[11]
    partage = None
    if etat[15]:
        partage = dict(dossiers=[src], autorise=True, contextes_confirmes=["lire"])
        transfert = transferer(destination=d, **partage)
        assert transfert["validations_importees"] == transfert["preuves_ajoutees"] == 0
    else:
        try:
            transferer([src], d, autorise=False)
        except PermissionError:
            pass
        else:
            raise AssertionError("Transfert non autorisé")
    budget = Budget(540, echeance_s=55 if etat[7] else 200_000)
    protection = Epreuve() if etat[9] else None
    opt = dict(budget=budget, energie=1 if etat[8] else 5, motivation=5, choix=choix,
               visuel="branche" if etat[4] else None, protection=protection,
               moyens={"visuels": {"etat": "verifie"}} if etat[19] else {},
               solliciter_confiance=True, sans_code=not etat[1], partage=partage, integration_s={"lire": 30},
               etapes={k: ETAPES[:6] for k in poids} if etat[3] else {}, migration=options)
    action = conseiller(d, dict.fromkeys(poids, 90), **opt)
    if etat[9]:
        assert action == dict(action="suspendre_sans_retour" if budget.disponible == 0 else "attendre_sans_jugement")
    elif etat[7]:
        assert action == dict(action="bilan_avant_prolongation")
    else:
        assert action["cout_estime_s"] + 60 <= budget.disponible
        assert action["unite"] not in mig["revalidation"]
        assert etat[1] or action["format"] != "fonction"
        if etat[8]:
            assert action["longueur"] == "courte" and action["relances_max"] == 0
        if etat[13] or not etat[19]:
            assert action.get("support", "texte") == "texte"
        if not etat[3] and action["unite"] == "expliquer":
            assert action["action"].startswith("expliquer_depuis")
    assert "question" not in action
    # Une épreuve vivante ne doit pas obtenir de bilan en amont de sa remise.
    resume = bilan(d, choix, migration=options, protection=protection)
    if etat[9] or not etat[16]:
        assert "maitrise" not in resume
    else:
        assert resume["migration"]["revalidation"] == mig["revalidation"]
    assert d.vue == avant
    return dict(facteurs="".join(str(int(x)) for x in ligne), etape=action,
                mode=resume["mode"], revalidation=mig["revalidation"],
                etat_predire=avant["unites"]["predire"]["etat"], palier=r["palier"],
                diagnostic=avant["diagnostic"]["mode"], methode=analyse["preference"],
                confiance_active=bool(analyse["groupes"][0]["calibration"]))


def executer():
    lignes = list(combinaisons())
    couvertures = {}
    for taille in (2, 3):
        couples = list(combinations(range(20), taille))
        for colonnes in couples:
            motifs = [tuple(l[c] for c in colonnes) for l in lignes]
            assert len(set(motifs)) == 2**taille and all(motifs.count(m) == 64//2**taille for m in set(motifs))
        couvertures[taille] = dict(groupes=len(couples), modalites=2**taille, repetitions=64//2**taille)
    with TemporaryDirectory() as dossier:
        essais = [croisement(ligne, Path(dossier)) for ligne in lignes]
    return dict(facteurs=FACTEURS, couverture=couvertures, essais=essais)


if __name__ == "__main__":
    print(json.dumps(executer(), indent=2, sort_keys=True))
