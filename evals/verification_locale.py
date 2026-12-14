"""Cas E, réservé aux deux fichiers synthétiques contrôlés ci-dessous. Aucun code élève."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from sources import inspecter
finally:
    sys.path.pop(0)

DEMO = ROOT / "evals/benchmark/projet"
EMPREINTES = {
    "places": "497775a99a78e1f7e2c29b75e18b98b411617a026d9e4618f3eb83bd4d133416",
    "service": "5b8575c2e49544f769e2fe508e6f9d44a6159c5bc14e385899227d7b154ac949",
}
CAS = [(7, 2), (8, 2), (9, 2), (10, 0), (0, 10)]
POINT = "places.places_acceptables"
PILOTE = """
import json, sys
sys.path.insert(0, ".")
from places import places_acceptables
from service import message_reservation
print(json.dumps([[places_acceptables(r, d), message_reservation(r, d)]
                  for r, d in json.loads(sys.argv[1])]))
"""


def textes():
    return {nom: (DEMO / f"{nom}.py").read_text(encoding="utf-8") for nom in EMPREINTES}


def verifier():
    originaux = textes()
    if {m: sha256(t.encode()).hexdigest() for m, t in originaux.items()} != EMPREINTES:
        raise ValueError("Version synthétique inattendue. Aucune exécution.")
    rapport = dict(interpretation="échantillon synthétique uniquement", python=sys.version.split()[0],
                   isolation=["-I", "-B", "-S", "dossier temporaire distinct par variante"],
                   entrees=CAS, hypothese="effet sur une autre version non fournie inconnu")
    for nom, operateur in (("original", "<="), ("variante", "<")):
        copie = dict(originaux, places=originaux["places"].replace("<=", operateur))
        statique = inspecter(copie, POINT)
        predictions = []
        for r, d in CAS:
            admis = r + d < 10 or (operateur == "<=" and r + d == 10)
            predictions.append([d if admis else 0, "confirmée" if admis and d else "refusée"])
        with TemporaryDirectory() as dossier:
            for module, texte in copie.items():
                (Path(dossier) / f"{module}.py").write_bytes(texte.encode("utf-8"))
            sortie = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", PILOTE, json.dumps(CAS)],
                                    cwd=dossier, capture_output=True, timeout=10, check=True)
            mesures = json.loads(sortie.stdout)
        rapport[nom] = dict(analyse=statique, predictions=predictions, execution=mesures,
                            concordance=predictions == mesures)
    rapport["originaux_identiques"] = textes() == originaux
    return rapport


if __name__ == "__main__":
    print(json.dumps(verifier(), ensure_ascii=False, indent=2))
