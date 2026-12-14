"""Six reprises synthétiques avec lectures réelles par des interpréteurs distincts."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from bilans import bilan, evolution
    from parcours import proposer
    from profil import charger, exporter, fusionner, migrer, nouveau, preferences, rapprocher, serialiser
    from revisions import calendrier
finally:
    sys.path.pop(0)


def appeler(*args, succes=True):
    proc = subprocess.run([sys.executable, "-B", str(f.ROOT/"scripts/profil.py"), *map(str, args)],
                          capture_output=True, timeout=60, cwd=f.ROOT)
    if succes:
        if proc.returncode:
            raise RuntimeError(proc.stderr.decode(errors="replace")[-500:])
        return json.loads(proc.stdout)
    if not proc.returncode or proc.stdout:
        raise AssertionError("Rejet nécessaire")
    return proc.stderr.decode(errors="replace")


def simuler(rep):
    cas = f.Cas()
    cas.setUp()
    cas.essai(1, estimation=80, aide=True, revision="aidee", soutien="syntaxe")
    cas.essai(2, estimation=45, revision="autonome")
    cas.essai(3, estimation=50, revision="autonome")
    cas.essai(4, estimation=40, revision="autonome")
    cas.essai(5, aide=True, revision="partielle", soutien="methode")
    cas.essai(6, methode="exemple", revision="echec", reussi=False)
    cat, reg = rep/"catalogue.json", rep/"ouvertures.json"
    cat.write_bytes(serialiser(cas.cat))
    reg.write_bytes(serialiser(cas.reg))
    profil = preferences(nouveau("demo"), methode="trace", confiance=True, bilan="detaille")
    avant, relectures = None, []
    for i in range(1, 7):
        if i in (3, 5):
            objectifs = ["creer_application", "soutenance"] if i == 3 else ["soutenance"]
            cas.plan = proposer(cas.cat, "demo", objectifs, revision=i//2+1)
        if i == 4:
            cas.s["seances"][i].update(statut="interrompue")
        if i >= 5:
            cas.s["seances"][4].update(statut="terminee")
        if i == 5:
            profil = preferences(profil, methode=None, confiance=False, questions_facultatives=False)
        if i == 6:
            profil = preferences(profil, bilan="aucun")
        d = cas.instantane(f"2026-03-0{i+2}", 4+i)
        trace = migrer(d.journal.data, cas.cat, cas.reg)
        profil = fusionner(fusionner(profil, d.plan), trace)
        original = deepcopy(profil)
        fichier, suivi = rep/f"profil-{i}.json", rep/f"suivi-{i}.json"
        suivi.write_bytes(serialiser(d.journal.data))
        sceau = exporter(profil, fichier)
        cle = d.vue["empreinte_parcours"]
        relu = appeler("bilan", cat, fichier, "--suivi", suivi, "--ouvertures", reg,
                       "--empreinte-confirmee", cle, "--utiliser-preferences", fichier)
        profil = charger(fichier)
        assert profil == original and sceau["sha256"] == sha256(fichier.read_bytes()).hexdigest()
        assert relu == bilan(d, profil["preferences"])
        assert fusionner(profil, trace) == profil
        assert rapprocher(profil, d.journal.data, cas.cat, cas.reg)["archive_concordante"]
        assert len(profil["archives"]) == i
        groupe = relu.get("observations", {}).get("groupes", [])
        r = next(r for r in calendrier(d)["rappels"] if r["unite"] == "lire")
        relectures.append(dict(seance=i, empreinte_fichier=sceau["sha256"], objectifs=d.plan["objectifs"],
                               revision=d.plan["revision"], mode=relu["mode"], reprise=relu["reprise"],
                               progression=evolution(avant, d), palier=r["palier"], date_cible=r["echeance"],
                               maitrise_sur_pieces=d.vue["global_parcours"]["maitrise"],
                               calibration=groupe[0]["calibration"] if groupe else None,
                               preferences=profil["preferences"], archives=len(profil["archives"]),
                               preuves=len(d.vue["unites"]["lire"]["preuves"])))
        avant = d
    return dict(nature="six_reprises_synthetiques", nouvelles_lectures_python=len(relectures),
                lectures=relectures, fichiers_provisoires=True)


if __name__ == "__main__":
    with TemporaryDirectory() as dossier:
        print(json.dumps(simuler(Path(dossier)), indent=2, sort_keys=True))
