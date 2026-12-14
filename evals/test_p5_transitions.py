"""Projections de version et de transfert. Les textes des projets ne sont pas exécutés."""
from hashlib import sha256
from copy import deepcopy
import sys
import unittest

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from migration import migrer_projet
    from sources import inspecter
    from transfert import profil_global, transferer
finally:
    sys.path.pop(0)


def version(textes, revision, **kw):
    return dict(projet="atelier", version=revision, complet=True,
                modules=textes if isinstance(textes, dict) else {"recette": textes}, **kw)


class Changements(f.Cas):
    def projeter(self, a, b=None, cible="recette.total"):
        return migrer_projet(self.dossier(), version(a, "1"), version(b or a, "2"), autorise=True,
                              liens={"lire": [cible]})

    def exclure(self, a, b=None):
        ligne = self.projeter(a, b)["unites"]["lire"]
        self.assertEqual(len(ligne["preuves_historiques"]), 2)
        self.assertFalse(ligne["preuves_conservees"])
        self.assertIn(ligne["decision"], {"reverifier", "attendre_sources"})

    def test_defaut_capture_a_la_definition(self):
        a = "K=7\ndef total(n=K): return n\nK=9"
        self.exclure(a, "K=7\nK=9\ndef total(n=K): return n")
        self.assertEqual(self.projeter(a, "# commentaire\n" + a)["unites"]["lire"]["decision"], "conserver")

    def test_declassement_des_effets_de_bord(self):
        for source in ["K=7\ndef init():\n global K\n K=2\ndef total():return K",
                       "K=7\ndef init(x=(K:=2)): pass\ndef total():return K",
                       "K=[0]\ndef init():K[0]=2\ndef total():return K[0]",
                       "K=[]\ndef init():K.append(2)\ndef total():return K[0]"]:
            with self.subTest(source=source):
                self.exclure(source, source.replace("2", "3"))

    def test_modification_depuis_un_autre_module(self):
        a = {"recette": "K=0\ndef total():return K",
             "atelier": "import recette\ndef init(): recette.K=2"}
        self.exclure(a, dict(a, atelier=a["atelier"].replace("2", "5")))

    def test_etat_mutable_par_alias_ou_argument(self):
        for milieu in ("def vider(x): x[0]=2\ndef init(z=vider(E)): pass",
                       "def init():\n alias=E\n alias[0]=2",
                       "def init(alias=E): alias[0]=2",
                       "def init(alias=E): alias.append(2)"):
            source = "E=[0]\n" + milieu + "\ndef total():return E[0]"
            with self.subTest(milieu=milieu):
                self.exclure(source, source.replace("2", "3"))

    def test_mutation_par_import_local_ou_alias(self):
        for action in ("from recette import E\nE.append(2)",
                       "def init():\n import recette\n recette.E=[2]",
                       "import recette as r\nalias=r.E\nalias.append(2)",
                       "import recette as r\nsetattr(r,'E',[2])"):
            a = dict(recette="E=[0]\ndef total():return E[0]", atelier=action)
            with self.subTest(action=action):
                self.exclure(a, dict(a, atelier=action.replace("2", "3")))

    def test_import_sans_ecriture_conserve(self):
        a = dict(recette="def total(n):return n+2", atelier="import recette as r\ndef lire(x):return r.total(x)")
        self.assertEqual(self.projeter(a)["unites"]["lire"]["decision"], "conserver")

    def test_appel_externe_verrouille_distinct_dune_mutation(self):
        src = "import taxe as t\ndef total(n):return t.cout(n)"
        a = version(src, "1", dependances={"taxe": "4.1"})
        for dep, attendu in (({}, "reverifier"), ({"taxe": "4.2"}, "reverifier"),
                             ({"taxe": "4.1"}, "conserver")):
            b = version(src, "2", dependances=dep)
            r = migrer_projet(self.dossier(), a, b, autorise=True, liens={"lire": ["recette.total"]})
            self.assertEqual(r["unites"]["lire"]["decision"], attendu)
            self.assertEqual("recette.total" in r["differences"]["incertains"], not dep)
            self.assertEqual(bool(r["unites"]["lire"]["preuves_conservees"]), dep == a["dependances"])
        self.assertEqual(self.projeter(src)["unites"]["lire"]["decision"], "attendre_sources")

    def test_variables_implicites(self):
        self.exclure('"règle"\ndef total():return __doc__', 'def total():return __doc__\n"règle"')
        self.exclure("def total():return __name__")

    def test_noms_masques_ne_sont_pas_des_appels_certains(self):
        debut = "def appliquer(x): return x\n"
        for suite in ("def total(x):\n match x:\n  case {'f': appliquer}: return appliquer(7)",
                      "if actif:\n def appliquer(x):return x+1\ndef total(): return appliquer(7)",
                      "from externe import *\ndef total():return appliquer(7)",
                      "def init(x=(appliquer:=autre)):pass\ndef total():return appliquer(7)",
                      "def total():\n try: return 1\n except Exception as appliquer: return appliquer(7)"):
            with self.subTest(suite=suite):
                x = inspecter({"recette": debut + suite}, "recette.total")
                self.assertFalse(x["dependances_possibles"])
                self.assertTrue(x["non_resolus"])

    def test_identifiants_vides_et_verrou_imprecis(self):
        a = version("def total():return 7", "1")
        for extra in [dict(projet=True), dict(projet=" "), dict(version="  "), dict(dependances={"outil": " "})]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                migrer_projet(self.dossier(), a, dict(a, **extra), autorise=True)

    def test_projet_etranger_meme_fonction(self):
        self.projet("musee", "projet.musee")
        with self.assertRaises(ValueError):
            self.projeter("def total():return 42")

    def test_version_bibliotheque_requise_meme_sans_import(self):
        self.projet("atelier", "bibliotheque.trace")
        d = self.dossier()
        a = version("def total(x):return x.shape[0]", "a", dependances={"trace": "1"})
        for b, attendu in [({"trace": "1"}, "conserver"), ({"trace": "2"}, "reverifier"), ({}, "attendre_sources")]:
            p = migrer_projet(d, a, dict(a, version="b", dependances=b), liens={"lire": ["recette.total"]},
                              autorise=True)
            self.assertEqual(p["unites"]["lire"]["decision"], attendu)

    def carte(self, code, unites):
        def source(n):
            return dict(document="recette.py", ligne=n, methode="statique",
                        revision=sha256(code.encode()).hexdigest())
        carte = dict(type="carte", schema_version="1.0.0", catalogue_id=self.cat["catalogue_id"],
                     catalogue_version=self.cat["catalogue_version"], projet_id="atelier",
                     noeuds=[], ancrages=[], relations=[])
        for n, (nom, capacite) in enumerate(unites, 1):
            carte["noeuds"].append(dict(id=nom, type="fonction", source=source(n)))
            if capacite:
                carte["ancrages"].append(dict(noeud_id=nom, competence_id=capacite, source=source(n)))
        return carte

    def test_dependance_de_donnees_sans_appel_direct(self):
        s = "def emballer(x): return [x]\ndef total(fiche):return fiche[0]\ndef prix(x):return total(emballer(x))"
        a = version(s, "1")
        b = version(s.replace("[x]", "{'euros': x}"), "2")
        carte = self.carte(s, [("emballer", None), ("total", "lire")])
        carte["relations"].append(dict(de="total", vers="emballer", nature="depend_de",
                                      source=dict(carte["noeuds"][0]["source"], ligne=3)))
        r = migrer_projet(self.dossier(), a, b, carte=carte, autorise=True)
        self.assertIn("lire", r["revalidation"])
        self.assertFalse(r["unites"]["lire"]["preuves_conservees"])

    def test_retrait_du_seul_ancrage_direct(self):
        s = "def produire(): return 42\ndef total():return produire()"
        a, b = version(s, "1"), version(s.splitlines()[0], "2")
        carte = self.carte(s, [("produire", None), ("total", "lire")])
        carte["relations"].append(dict(de="total", vers="produire", nature="appelle",
                                      source=carte["noeuds"][1]["source"]))
        r = migrer_projet(self.dossier(), a, b, carte=carte, autorise=True)
        avis = dict(comparaison=r["comparaison"], retraits=["recette.total"])
        p = migrer_projet(self.dossier(), a, b, carte=carte, constats=avis, autorise=True)
        self.assertEqual(p["archives"], ["lire"])
        self.assertNotIn("lire", p["actives"])

    def test_parent_hors_perimetre_reste_determinant(self):
        self.plan["unites"] = {"predire": 1}
        s = "def total(x):return x*2\ndef autre(x):return x>0"
        carte = self.carte(s, [("total", "lire"), ("autre", "predire")])
        p = migrer_projet(self.dossier(), version(s, "a"), version(s.replace("*2", "*3"), "b"),
                          autorise=True, carte=carte)
        self.assertEqual(p["actives"], {"predire": 1})
        self.assertFalse(p["unites"]["predire"]["preuves_conservees"])
        self.assertFalse(p["priorites"])


class Recoupements(f.Cas):
    def test_retrait_dans_destination(self):
        source = self.dossier()
        self.projet("autre")
        self.retrait(1)
        destination = self.dossier()
        r = transferer([source], destination, autorise=True, contextes_confirmes=["lire"])
        self.assertEqual(r["conseils"]["lire"], "aucun_transfert")
        self.assertEqual((r["validations_importees"], r["preuves_ajoutees"]), (0, 0))

    def test_retrait_disparu_bloque_les_dependants(self):
        recent = self.dossier()
        self.retrait(1)
        ancien = self.instantane("2026-03-03")
        for dossiers in ([ancien, recent], [recent, ancien]):
            with self.assertRaises(ValueError):
                profil_global(dossiers, autorise=True)

    def test_changement_de_titre_nefface_pas_un_retrait(self):
        self.retrait(1)
        ancien = self.instantane("2026-03-03")
        self.reg.pop("rectificatifs")
        self.plan["revision"] = 2
        self.cat["competences"][0]["titre"] = "Lire un calcul"
        recent = self.dossier()
        with self.assertRaises(ValueError):
            profil_global([ancien, recent], autorise=True)

    def test_un_troisieme_arrete_ne_cache_pas_une_collision(self):
        dernier = self.dossier()
        avant = self.instantane("2026-03-04")
        self.retrait()
        autre = self.instantane("2026-03-04")
        with self.assertRaises(ValueError):
            profil_global([dernier, avant, autre], autorise=True)

    def test_perimetres_differents_meme_revision(self):
        a = self.dossier()
        self.plan["unites"].pop("lire")
        with self.assertRaises(ValueError):
            profil_global([a, self.dossier()], autorise=True)
        self.plan["revision"] += 1
        self.assertEqual(profil_global([a, self.dossier()], autorise=True)["contenus_distincts"], 2)

    def test_verrou_blanc_n_autorise_pas_le_raccourci(self):
        portee = "bibliotheque.trace"
        self.projet("atelier", portee)
        source = self.dossier()
        cible = self.projet("studio", portee)
        r = transferer([source], cible, autorise=True, contextes_confirmes=["lire"],
                       versions_sources={"atelier": {portee: " "}}, versions_cibles={portee: " "})
        self.assertEqual(r["conseils"]["lire"], "verifier_version_et_usage")

    def test_accord_de_contexte_non_implicite(self):
        with self.assertRaises(ValueError):
            transferer([self.dossier()], self.projet("studio"), autorise=True, contextes_confirmes={"lire": False})
