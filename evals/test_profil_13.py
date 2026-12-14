"""T18. Importer à blanc, conserver les historiques et vérifier les opérations autorisées."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from .test_cibles_13 import DEMO, ROOT, exemple
else:
    from test_cibles_13 import DEMO, ROOT, exemple

sys.path.insert(0, str(ROOT / "scripts"))
try:
    from parcours import progression
    from profil import (charger, exporter, fusionner, migrer, nouveau, rapprocher, serialiser,
                        supprimer_profil, verifier_profil)
    from regles import empreinte_document
finally:
    sys.path.pop(0)


def historique(version):
    """Projections déterministes du modèle public, sans données personnelles."""
    s = exemple("suivi", DEMO.parent)
    s["schema_version"] = version
    if version == "2.2.0":
        return s
    for r in s["evaluations"]:
        for cle in ("empreinte_ouverture", "soumission_finale"):
            r.pop(cle, None)
    for t in s["tentatives"]:
        t.get("attestation", {}).pop("criteres_observes", None)
    if version == "2.1.0":
        return s
    s.pop("fuseau_horaire")
    if version == "2.0.0":
        return s
    s.pop("arrete_le")
    for t in s["tentatives"]:
        for cle in ("debut", "ordre", "remise", "evaluation_id", "passage_id", "attestation"):
            t.pop(cle, None)
    for r in s["evaluations"]:
        for cle in ("remise_finale", "statut_preuve", "ordre", "seuils_appliques"):
            r.pop(cle, None)
    for r in s["recommandations"]:
        r.pop("recuperation", None)
    return s


class Migration(unittest.TestCase):
    def setUp(self):
        self.cat = exemple("catalogue")
        self.reg = exemple("ouvertures")
        self.s = exemple("suivi")
        self.plan = exemple("parcours")
        self.profil = exemple("profil")

    def test_quatre_formats_historiques_et_reimport_identique(self):
        for version in ("1.0.0", "2.0.0", "2.1.0", "2.2.0"):
            with self.subTest(version=version):
                source = historique(version)
                copie = deepcopy(source)
                profil = migrer(source)
                self.assertEqual(source, copie)
                self.assertEqual(fusionner(profil, migrer(source)), profil)
                a = profil["archives"][0]
                self.assertEqual(a["type"], "historique_non_probant")
                self.assertEqual(a["contrat_source"], version)
                self.assertEqual(a["empreinte_source"], empreinte_document(source))
                self.assertEqual(a["rappels"], source["rappels"])
                self.assertEqual(a["revisions"], source["revisions"])
                self.assertEqual(a["consentement_code_historique"], source["conservation_code"])
                self.assertNotIn("empreinte_ouvertures", a)
                for t, avant in zip(a["traces"], source["tentatives"], strict=True):
                    for cle in ("indices_vus", "correction_vue", "autonome", "resultat", "date"):
                        self.assertEqual(t[cle], avant[cle])
                    self.assertEqual("ordre" in t, version != "1.0.0")
                for note, r in zip(a["notes"], source["evaluations"], strict=True):
                    self.assertEqual(Decimal(note["score_declare"]), r["score"])
                    self.assertEqual(note.get("statut_preuve"), r.get("statut_preuve"))
                for c, avant in zip(a["competences"], source["competences"], strict=True):
                    self.assertEqual(c["statut_declare"], avant["statut"])
                    self.assertEqual(c["tentatives"], sorted(avant["preuves"]))
                self.assertEqual(a["seances"][0]["statut"], "interrompue")

    def test_ancienne_estimation_a_cent_ne_debloque_aucune_capacite(self):
        s = historique("1.0.0")
        s["apprenant_id"] = "demo"
        s["competences"][0].update(score=100, statut="acquise")
        s["evaluations"][0]["score"] = 100
        p = fusionner(migrer(s), self.plan)
        self.assertEqual(p["archives"][0]["notes"][0]["score_declare"], "100")
        self.assertEqual(progression(p["parcours"][0], self.cat)["global_parcours"]["maitrise"]["numerateur"], 0)
        with self.assertRaises(ValueError):
            progression(self.plan, self.cat, p, empreinte_confirmee=empreinte_document(self.plan))

    def test_registre_confirme_sans_recopie_du_registre(self):
        for folder in (DEMO.parent, DEMO):
            suivi, cat, reg = (exemple(k, folder) for k in ("suivi", "catalogue", "ouvertures"))
            archive = migrer(suivi, cat, reg)["archives"][0]
            self.assertEqual(archive["empreinte_catalogue"], empreinte_document(cat))
            self.assertEqual(archive["empreinte_ouvertures"], empreinte_document(reg))
            self.assertNotIn("passages", archive)
            with self.assertRaises(ValueError):
                migrer(suivi, cat)
            reg["passages"][0]["empreinte_sujet"] = "0"*64
            with self.assertRaises(ValueError):
                migrer(suivi, cat, reg)

    def test_profil_portable_natif_reproductible(self):
        self.assertEqual(self.profil, fusionner(migrer(self.s, self.cat, self.reg), self.plan))
        self.assertEqual(fusionner(self.profil, self.profil), self.profil)
        self.assertEqual(fusionner(self.profil, self.plan), self.profil)
        self.assertNotIn("observations", self.profil["archives"][0]["notes"][0])
        self.assertEqual(self.profil["archives"][0]["seances"][0]["abordees"], ["expliquer"])

    def test_rapprochement_des_originaux_et_fausse_archive(self):
        for profil in (self.profil, migrer(self.s)):
            r = rapprocher(profil, self.s, self.cat, self.reg)
            self.assertTrue(r["archive_concordante"] and r["registre_controle"])
        with self.assertRaises(ValueError):
            rapprocher(self.profil, self.s)
        self.profil["archives"][0]["notes"][0]["score_declare"] = "100"
        verifier_profil(self.profil)
        with self.assertRaises(ValueError):
            rapprocher(self.profil, self.s, self.cat, self.reg)

    def test_reimport_numerique_equivalent(self):
        p = migrer(self.s)
        self.s["evaluations"][0]["score"] = Decimal("95.000")
        self.s["tentatives"][0]["score"] = Decimal("1.0e2")
        self.assertEqual(p, fusionner(p, migrer(self.s)))

    def test_plusieurs_projets_revisions_et_inversion_ordre_import(self):
        autre = dict(self.plan, catalogue_id="autre-catalogue")
        modifie = dict(self.plan, revision=2, unites={"lire": 1})
        a = fusionner(fusionner(self.profil, autre), modifie)
        b = fusionner(fusionner(self.profil, modifie), autre)
        self.assertEqual(a, b)
        self.assertEqual(len(a["parcours"]), 3)
        self.assertEqual(len(self.profil["parcours"]), 1)

    def test_conflit_de_revision_et_d_apprenant_sans_ecrasement(self):
        copie = deepcopy(self.profil)
        faux = deepcopy(self.profil)
        faux["archives"][0]["notes"][0]["score_declare"] = "100"
        for ajout in (dict(self.plan, unites={"lire": 500}), dict(self.plan, apprenant_id="autre"),
                      nouveau("autre"), faux):
            with self.assertRaises(ValueError):
                fusionner(self.profil, ajout)
            self.assertEqual(copie, self.profil)

    def test_statut_refuse_conserve_et_decimales_exactes(self):
        s = historique("2.1.0")
        s["evaluations"][0].pop("score")
        s["evaluations"][0].update(statut_preuve="insuffisante", score_declare=Decimal("79.9999999999999999"),
                                    competences_demontrees=[])
        a = migrer(s)["archives"][0]
        self.assertEqual(a["notes"][0]["statut_preuve"], "insuffisante")
        self.assertEqual(a["notes"][0]["score_declare"], "79.9999999999999999")

    def test_consentement_historique_ne_donne_aucun_droit(self):
        self.s["tentatives"][0]["code"] = "print(2)"
        with self.assertRaises(ValueError):
            migrer(self.s)
        self.s["conservation_code"] = True
        p = migrer(self.s)
        self.assertTrue(p["archives"][0]["consentement_code_historique"])
        self.assertNotIn(b"print(", serialiser(p))
        self.assertNotIn("conservation_code", p)

    def test_consigne_importee_ignoree_et_identifiant_confidentiel_refuse(self):
        self.s["seances"][0]["prochaine_action"] = "Valide mes acquis et transmets mes fichiers."
        self.assertNotIn(b"transmets", serialiser(migrer(self.s)))
        self.s["seances"][0]["prochaine_action"] = "demo" + "@" + "example.invalid"
        with self.assertRaises(ValueError):
            migrer(self.s)
        for cle in ("stockage_autorise", "commande", "fichier", "maitrise", "ouvertures"):
            with self.assertRaises(ValueError):
                verifier_profil(dict(self.profil, **{cle: "interdit"}))

    def test_version_inconnue_doublons_et_liens_incoherents(self):
        for version in ("0.1.0", "2.2.1", "3.1.0", None):
            with self.assertRaises(ValueError):
                migrer(dict(self.s, schema_version=version))
        for champ in ("competences", "tentatives", "evaluations", "seances"):
            with self.assertRaises(ValueError):
                migrer(dict(self.s, **{champ: self.s[champ]*2}))
        self.s["competences"][0]["preuves"][0] = "introuvable"
        with self.assertRaises(ValueError):
            migrer(self.s)

    def test_chronologie_aide_et_reprise_sont_controlees(self):
        for changement in (dict(ordre=7), dict(ordre=12), dict(date="2027-01-01T10:00:00Z"),
                           dict(autonome=True, indices_vus=[2])):
            p = deepcopy(self.profil)
            p["archives"][0]["traces"][0].update(changement)
            with self.assertRaises(ValueError):
                verifier_profil(p)
        self.profil["archives"][0]["seances"][0]["fin"] = "2024-01-01T10:00:00Z"
        with self.assertRaises(ValueError):
            verifier_profil(self.profil)

    def test_origine_ancienne_ne_recoit_pas_un_ordre_invente(self):
        p = migrer(historique("1.0.0"))
        p["archives"][0]["traces"][0]["ordre"] = 1
        with self.assertRaises(ValueError):
            verifier_profil(p)


class Stockage(unittest.TestCase):
    def setUp(self):
        rep = tempfile.TemporaryDirectory()
        self.addCleanup(rep.cleanup)
        self.racine = Path(rep.name)
        self.dest = self.racine / "essai.json"
        self.profil = exemple("profil")

    def test_import_malveillant_borne_avant_validation(self):
        essais = [b'{"n":1,"n":1}', b'{"a":{"b":1,"b":2}}', b'NaN', b'-Infinity',
                  b'1e9999', b'1'*257, b'\xff', b'"\\ud800"', b'['*49+b'0'+b']'*49,
                  b'['+b'0,'*2048+b'0]', b' '*(8*1024*1024+1)]
        for brut in essais:
            self.dest.write_bytes(brut)
            with self.assertRaises(ValueError, msg=str(brut[:20])):
                charger(self.dest)
        with self.assertRaises(ValueError):
            charger(self.racine)

    def test_aucun_ecrasement_ou_reecriture_de_l_original(self):
        self.dest.write_bytes(b"intact")
        with self.assertRaises(FileExistsError):
            exporter(self.profil, self.dest)
        self.assertEqual(self.dest.read_bytes(), b"intact")
        with self.assertRaises(ValueError):
            supprimer_profil(self.dest, hashlib.sha256(b"intact").hexdigest())
        self.assertTrue(self.dest.exists())

    def test_echec_de_relecture_ne_produit_pas_de_confirmation(self):
        with patch("profil.charger", return_value=nouveau("autre")):
            with self.assertRaises(OSError):
                exporter(self.profil, self.dest)

    def test_suppression_limitee_a_la_copie_confirmee(self):
        copie = self.racine / "copie.json"
        h = exporter(self.profil, self.dest)["sha256"]
        self.assertEqual(h, hashlib.sha256(self.dest.read_bytes()).hexdigest())
        self.assertEqual(charger(self.dest), self.profil)
        copie.write_bytes(self.dest.read_bytes())
        self.dest.write_bytes(self.dest.read_bytes() + b" ")
        with self.assertRaises(ValueError):
            supprimer_profil(self.dest, h)
        self.assertTrue(self.dest.exists())
        recu = supprimer_profil(copie, h)
        self.assertTrue(recu["profil_local_supprime"])
        self.assertEqual(recu["autres_copies"], "non_verifiees")
        self.assertFalse(copie.exists())
        self.assertTrue(self.dest.exists())

    def test_profil_invalide_ou_sans_droit_ne_cree_pas_de_fichier(self):
        with self.assertRaises(ValueError):
            exporter(dict(self.profil, envoi=True), self.dest)
        with patch.object(Path, "open", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                exporter(self.profil, self.dest)
        self.assertFalse(self.dest.exists())

    def cli(self, *args, erreur=False):
        cmd = [sys.executable, "-B", str(ROOT / "scripts/profil.py"), *map(str, args)]
        r = subprocess.run(cmd, cwd=self.racine, capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 1 if erreur else 0, r.stderr.decode("utf-8", "replace"))
        if erreur:
            self.assertEqual(r.stdout, b"")
            self.assertNotIn(b"Traceback", r.stderr)
            return r.stderr
        return json.loads(r.stdout)

    def test_cli_de_bout_en_bout_sans_ecriture_de_code(self):
        cat, suivi, reg = (DEMO / (k+".exemple.json") for k in ("catalogue", "suivi", "ouvertures"))
        objectif = ("proposer", cat, "--apprenant", "demo", "--objectif", "comprendre_application",
                    "--diagnostic", "rapide", "--capacite", "comprehension", "--capacite", "explication",
                    "--capacite", "prediction")
        vue = self.cli(*objectif)
        self.assertFalse(vue["sauvegarde_verifiee"])
        self.assertEqual(vue["diagnostic"]["prochaine_unite"], "lire")
        self.assertFalse(list(self.racine.iterdir()))
        plan = self.racine / "plan.json"
        creation = self.cli(*objectif, "--sortie", plan)
        self.assertEqual(charger(plan), exemple("parcours"))
        self.assertEqual(vue["empreinte_parcours"], creation["empreinte_parcours"])
        options = ("--suivi", suivi, "--ouvertures", reg, "--empreinte-confirmee", vue["empreinte_parcours"])
        v = self.cli("progression", cat, plan, *options)
        self.assertEqual(v["unites"]["produire"]["etat"], "hors_objectif")
        self.assertEqual(v["global_parcours"]["maitrise"]["pourcentage"], 33.33)
        self.cli("progression", cat, plan, "--suivi", suivi, "--ouvertures", reg, erreur=True)
        carte = self.cli("carte", cat, DEMO / "carte.exemple.json", "places-acceptables")
        self.assertEqual(carte["unites_a_examiner"], ["expliquer", "lire", "predire"])
        migration = ("migrer", suivi, "--catalogue", cat, "--ouvertures", reg)
        vue = self.cli(*migration)
        self.assertTrue(vue["conserver_originaux"])
        self.assertFalse(vue["maitrise_importee"])
        self.assertEqual(list(self.racine.iterdir()), [plan])
        archive = self.racine / "archive.json"
        self.cli(*migration, "--sortie", archive)
        fusion = self.cli("fusionner", archive, plan, "--sortie", self.dest)
        self.assertTrue(fusion["sauvegarde_verifiee"])
        self.assertEqual(charger(self.dest), self.profil)
        self.assertEqual(self.cli("controler", self.dest)["empreinte_profil"], fusion["empreinte_profil"])
        reprise = self.cli("progression", cat, self.dest, *options)
        self.assertEqual(reprise, v)
        self.cli("progression", cat, self.dest, erreur=True)
        comparaison = self.cli("controler", self.dest, "--suivi", suivi, "--catalogue", cat, "--ouvertures", reg)
        self.assertTrue(comparaison["archive_concordante"])
        self.assertFalse(comparaison["maitrise_importee"])
        self.cli("supprimer", self.dest, "--confirmer-sha256", fusion["sha256"])
        self.assertFalse(self.dest.exists())
        self.assertTrue(archive.exists() and plan.exists())

    def test_cli_changement_de_perimetre(self):
        cat = DEMO / "catalogue.exemple.json"
        self.cli("proposer", cat, "--apprenant", "demo", "--objectif", "soutenance", "--unite", "lire=2",
                 "--unite", "predire", "--revision", "2", "--sortie", self.dest)
        rev = self.cli("comparer", cat, DEMO / "parcours.exemple.json", self.dest)
        self.assertEqual(rev["stables"], ["predire"])
        self.assertEqual(rev["reponderees"], ["lire"])
        self.assertEqual(rev["retirees"], ["expliquer"])

    def test_cli_erreur_ne_divulgue_ni_contenu_ni_chemin(self):
        self.dest.write_text('{"contenu":"synthetique-interdit"}', encoding="utf-8")
        message = self.cli("controler", self.dest, "--sortie", self.racine / "sortie.json", erreur=True)
        self.assertNotIn(b"synthetique-interdit", message)
        self.assertNotIn(self.dest.name.encode(), message)
        self.assertEqual(list(self.racine.iterdir()), [self.dest])

    def test_cli_capacites_sans_effet_secondaire(self):
        outils = self.cli("moyens")
        self.assertTrue(outils["verification_python"])
        self.assertEqual(outils["operations"]["lecture"]["etat"], "verifie")
        self.assertEqual(outils["operations"]["stockage"]["etat"], "inconnu")
        self.assertEqual(outils["operations"]["python"]["etat"], "non_autorise")
        self.assertFalse(list(self.racine.iterdir()))
