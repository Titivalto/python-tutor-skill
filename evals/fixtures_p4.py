"""Journaux synthétiques. Les copies d'évaluation et les registres restent séparés."""
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
import sys

if __package__:
    from . import test_incidents_moteur as base
else:
    import test_incidents_moteur as base

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from parcours import Pieces
    from regles import empreinte_document
finally:
    sys.path.pop(0)


class Cas(base.Dossier):
    def dossier(self):
        self.plan["empreinte_catalogue"] = empreinte_document(self.cat)
        plan, cat, suivi, registre = deepcopy((self.plan, self.cat, self.s, self.reg))
        return Pieces(plan, cat, suivi, registre, empreinte_confirmee=empreinte_document(plan))

    def essai(self, n, *, methode="trace", estimation=None, reussi=True, aide=False, meme=None,
              revision=None, origine="indirecte", soutien=None, score=None, jour=None):
        t = base.Observations.trace(self, n, reussi, aide=aide, meme=meme)
        jour = jour or (date(2026, 3, 2) + timedelta(days=n)).isoformat()
        t["debut"].update(date=jour+"T10:00:00Z")
        t["date"] = jour+"T10:02:00Z"
        t["score"] = (100 if reussi else 20) if score is None else score
        if methode is not None:
            t["debut"]["methode"] = methode
        if estimation is not None:
            t["debut"]["confiance_avant_pct"] = estimation
        self.s["seances"].append(dict(id=f"visite-{n}", mode="cible", objectif="Comprendre les calculs",
                                      statut="terminee", debut=jour+"T09:55:00Z", fin=jour+"T10:06:00Z",
                                      tentatives=[t["id"]], abordees=["lire"], prochaine_action="Varier"))
        if revision is not None:
            r = dict(competence_id="lire", date=jour, resultat=revision, origine=origine, tentative_id=t["id"])
            if soutien:
                r["aide"] = soutien
            self.s["revisions"].append(r)
        return t

    def serie(self, *succes, methode="trace", debut=1, **options):
        for n, ok in enumerate(succes, debut):
            self.essai(n, methode=methode, reussi=bool(ok), **options)

    def pause_epreuve(self):
        for champ, n in (("tentatives", 2), ("evaluations", 1), ("competences", 1)):
            del self.s[champ][n:]
        self.s["seances"].append(dict(self.s["seances"][0], id="pause", debut="2026-03-01T10:11:00Z",
                                       fin="2026-03-01T10:12:00Z", evaluation_id="validation-predire",
                                       statut="interrompue", statut_evaluation="interrompue",
                                       passage_id="passage-predire", abordees=[]))

    def instantane(self, jour="2026-03-02", n=4):
        s = deepcopy(self.s)
        self.s["arrete_le"] = jour+"T18:00:00Z"
        self.s["tentatives"] = self.s["tentatives"][:n]
        self.s["seances"] = [v for v in self.s["seances"] if v["debut"][:10] <= jour]
        self.s["revisions"] = [r for r in self.s["revisions"] if r["date"] <= jour]
        try:
            return self.dossier()
        finally:
            self.s = s

    def projet(self, nom, portee="python", apprenant="demo", niveau="debutant"):
        for doc in (self.cat, self.s, self.plan, self.reg):
            doc["catalogue_id"] = nom
            if "apprenant_id" in doc:
                doc["apprenant_id"] = apprenant
        co = self.cat["competences"][0]
        co["cible"]["portee"] = portee
        co["difficulte"] = niveau
        self.cat["evaluations"][0]["regle_validation"]["cibles"]["lire"] = deepcopy(co["cible"])
        for i in (0, 1):
            self.ouverture(i)
        self.plan["empreinte_catalogue"] = empreinte_document(self.cat)
        return Pieces(deepcopy(self.plan), deepcopy(self.cat))
