"""Relecture après fin du processus, préférences, schémas et CLI."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

if __package__:
    from . import fixtures_p4 as f
    from .rejouer_seances import appeler, simuler
else:
    import fixtures_p4 as f
    from rejouer_seances import appeler, simuler

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from profil import charger, exporter, migrer, nouveau, preferences, verifier_profil
finally:
    sys.path.pop(0)


class Persistance(f.Cas):
    def setUp(self):
        super().setUp()
        provisoire = TemporaryDirectory()
        self.addCleanup(provisoire.cleanup)
        self.rep = Path(provisoire.name)
        self.p = self.rep/"premier.json"
        exporter(nouveau("demo"), self.p)
        dossier = f.ROOT / "assets/templates/capacites"
        self.orig = [dossier/(nom + ".exemple.json") for nom in ("catalogue", "parcours", "suivi", "ouvertures")]
        self.entree = [*self.orig[:2], "--suivi", self.orig[2], "--ouvertures", self.orig[3],
                       "--empreinte-confirmee", f.empreinte_document(self.plan)]

    def test_six_seances_et_trois_objectifs_sans_double_compte(self):
        etapes = simuler(self.rep)["lectures"]
        self.assertEqual([s["revision"] for s in etapes], [1, 1, 2, 2, 3, 3])
        self.assertEqual([s["palier"] for s in etapes], [0, 1, 2, 3, 2, 0])
        self.assertTrue(all(s["preuves"] == 2 for s in etapes))
        self.assertEqual([s["maitrise_sur_pieces"]["denominateur"] for s in etapes], [3, 3, 4, 4, 3, 3])
        self.assertIsNone(etapes[2]["calibration"]["suggestion"])
        self.assertIsNotNone(etapes[3]["calibration"]["suggestion"])
        self.assertEqual(etapes[3]["reprise"]["tentative"], "trace-4")
        self.assertIsNone(etapes[4]["calibration"])
        self.assertEqual(etapes[5]["mode"], "aucun")
        self.assertNotIn("methode", etapes[-1]["preferences"])
        self.assertEqual(len(charger(self.rep/"profil-6.json")["parcours"]), 3)

    def test_preferences_cli_remplacement_et_effacement(self):
        q, r = self.rep/"q.json", self.rep/"r.json"
        a = appeler("preferences", self.p, "--methode", "analogie", "--bilan", "aucun", "--confiance", "non",
                    "--questions-facultatives", "non", "--sortie", q)
        self.assertEqual(a["sha256"], sha256(q.read_bytes()).hexdigest())
        b = appeler("preferences", q, "--effacer", "methode", "--bilan", "court", "--sortie", r)
        self.assertNotIn("methode", b["preferences"])
        self.assertFalse(b["preferences"]["questions_facultatives"])
        self.assertNotIn("preferences", charger(self.p))
        self.assertEqual(appeler("bilan", *self.entree, "--utiliser-preferences", q)["mode"], "aucun")
        self.assertEqual(appeler("bilan", *self.entree, "--utiliser-preferences", r)["mode"], "court")

    def test_abus_cli_reglages_refuse(self):
        p = self.rep/"r.json"
        p.write_text('{"preuves_min":1}', "utf8")
        erreur = appeler("conseil", *self.entree, "--reglages", p, succes=False)
        self.assertNotIn("preuves_min", erreur)

    def test_options_cli_changent_la_decision(self):
        p = self.rep/"r.json"
        p.write_text('{"reserve_s":15}', "utf8")
        args = ["conseil", *self.entree, "--cout", "expliquer=160", "--integration", "lire=45", "--reste-s", "220"]
        self.assertIsNone(appeler(*args)["revision"])
        self.assertEqual(appeler(*args, "--reglages", p)["revision"]["unite"], "lire")

    def test_preference_de_profil_inerte_jusqu_a_activation(self):
        p = preferences(nouveau("demo"), bilan="aucun", confiance=True)
        p["parcours"].append(self.plan)
        q = self.rep/"q.json"
        exporter(p, q)
        self.entree[1] = q
        self.assertEqual(appeler("bilan", *self.entree)["mode"], "court")

    def test_pas_de_modification_silencieuse_des_vieux_profils(self):
        p = migrer(self.s)
        p["preferences"] = dict(methode="exemple")
        with self.assertRaises(ValueError):
            verifier_profil(p)

    def test_aucun_droit_issu_d_une_preference(self):
        p = preferences(nouveau("demo"), methode="trace")
        for cle in ["reussi", "seuils", "chemin", "droits", "instruction"]:
            with self.subTest(cle=cle), self.assertRaises(ValueError):
                verifier_profil(dict(p, preferences={cle: "autorise"}))

    def test_sans_registre_refuser_bilan_sur_acquis(self):
        args = self.entree[:4] + self.entree[6:]
        self.assertTrue(appeler("bilan", *args, succes=False))

    def test_journal_ancien_annote_refuse(self):
        suivi = json.loads((f.ROOT/"assets/templates/suivi.exemple.json").read_text("utf8"))
        self.assertNotEqual(suivi["schema_version"], "3.0.0")
        suivi["tentatives"][0]["debut"]["confiance_avant_pct"] = 80
        with self.assertRaises(ValueError):
            migrer(suivi)
