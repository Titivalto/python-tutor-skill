"""Un historique peut signaler une interruption, jamais autoriser le corrigé."""
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f


class Archives(f.Cas):
    def setUp(self):
        super().setUp()
        sys.path.insert(0, str(f.ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(f.ROOT / "scripts"))
        import profil
        self.api = profil
        self.complet = deepcopy(self.s)
        self.pause_epreuve()
        self.archive = profil.fusionner(profil.migrer(self.s, self.cat, self.reg), self.plan)
        self.source = self.archive["archives"][0]
        self.pause = next(v for v in self.source["seances"] if v["id"] == "pause")

    def lancer(self, action, suivi=None, registre=None, *, pref=False, reste=600):
        fichiers = dict(cat=self.cat, plan=self.plan if pref else self.archive,
                        suivi=suivi, registre=registre, prefs=self.archive)
        args = [action, "cat", "plan", "--empreinte-confirmee", f.empreinte_document(self.plan)]
        if suivi:
            args += ["--suivi", "suivi"]
        if registre:
            args += ["--ouvertures", "registre"]
        if pref:
            args += ["--utiliser-preferences", "prefs"]
        if action == "conseil":
            args += ["--reste-s", str(reste)]
            for unite in self.plan["unites"]:
                args.extend(["--cout", unite + "=120"])
        with patch.object(self.api, "charger", side_effect=lambda p: deepcopy(fichiers[str(Path(p))])):
            return self.api.commande(args)

    def proteger(self, *pieces, pref=False):
        for commande in ("bilan", "conseil", "progression"):
            if pref and commande == "progression":
                continue
            with self.subTest(commande=commande):
                garde = dict(action="verifier_passage_sans_retour")
                attendu = garde if commande == "conseil" else dict(mode="protege", reprise=garde)
                self.assertEqual(self.lancer(commande, *pieces, pref=pref), attendu)

    def test_profil_seul(self):
        self.proteger()

    def test_journal_avant_pause(self):
        self.s["seances"].pop()
        self.reg["passages"].pop()
        self.proteger(self.s, self.reg)

    def test_preferences_explicites_aussi(self):
        self.archive = self.api.preferences(self.archive, bilan="detaille")
        self.proteger(pref=True)

    def test_identifiant_absent(self):
        del self.pause["passage_id"]
        self.proteger(self.complet, self.reg)

    def test_meme_cle_autre_epreuve(self):
        self.pause["evaluation_id"] = "validation-expliquer"
        self.proteger(self.complet, self.reg)

    def test_interruption_plus_recente(self):
        self.pause.update(debut="2026-03-03T10:11:00Z", fin="2026-03-03T10:12:00Z")
        self.proteger(self.complet, self.reg)

    def test_brouillon_sans_seance(self):
        self.source["seances"].remove(self.pause)
        t = dict(self.source["traces"][0], id="brouillon", evaluation_id="validation-predire",
                 passage_id="passage-predire", resultat="en_cours", remise="brouillon",
                 date="2026-03-01T10:12:00Z", ordre=34, autonome=False)
        t.pop("score_declare", None)
        self.source["traces"].append(t)
        self.proteger()

    def test_pause_apres_soumission_avant_note(self):
        for date in ("2026-03-01T10:18:00Z", "2026-03-01T10:18:00.000000001Z", "2026-03-01T11:18:30+01:00"):
            with self.subTest(fin=date):
                self.pause["fin"] = date
                self.proteger(self.complet, self.reg)

    def test_sans_fin_a_l_arrete(self):
        self.pause.update(statut_evaluation="en_cours", statut="en_cours")
        self.pause.pop("fin")
        self.source["seances"] = [self.pause]
        self.source["arrete_le"] = "2026-03-01T10:18:01Z"
        self.proteger(self.complet, self.reg)

    def test_juste_avant_soumission(self):
        self.pause["fin"] = "2026-03-01T10:17:59.999999999Z"
        self.assertNotEqual(self.lancer("bilan", self.complet, self.reg)["mode"], "protege")

    def test_pause_avant_ouverture_incompatible(self):
        self.pause.update(debut="2026-03-01T10:09:10Z", fin="2026-03-01T10:10:00Z")
        self.proteger(self.complet, self.reg)

    def test_note_incomplete_isolee(self):
        self.source["seances"].remove(self.pause)
        self.source["notes"].append(dict(id="passage-predire", evaluation_id="validation-predire",
                                         date="2026-03-01T10:16:00Z", ordre=15, tentatives=[],
                                         statut_preuve="insuffisante"))
        self.proteger()

    def test_autre_catalogue_isole(self):
        self.source["catalogue_id"] = "autre"
        self.assertNotIn("sans_retour", self.lancer("conseil")["action"])

    def test_cloture_independante_ulterieure(self):
        self.assertNotEqual(self.lancer("bilan", self.complet, self.reg)["mode"], "protege")

    def test_abandon_atteste(self):
        self.s["seances"][-1].update(statut="terminee", statut_evaluation="abandonnee")
        self.assertNotEqual(self.lancer("bilan", self.s, self.reg)["mode"], "protege")

    def test_reprise_controlee_prioritaire(self):
        self.assertEqual(self.lancer("conseil", self.s, self.reg)["action"], "reprendre_sans_retour")

    def test_arret_sans_relance(self):
        self.assertEqual(self.lancer("conseil", reste=0), dict(action="suspendre_sans_retour"))
