"""Comparaisons locales de versions inventées. Aucun projet tiers n'est exécuté."""
from copy import deepcopy
from inspect import getsource
import json
import sys

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from migration import migrer_projet
finally:
    sys.path.pop(0)


def total(n):
    return n * 2 if n > 0 else 0


def cout(n):
    return n * 2 if n > 0 else 0


def cout_revise(n):
    return n * 3 if n > 0 else 0


def version(module, nom="v2", **options):
    return dict(projet="atelier", version=nom, complet=True, modules={"tarif": module}, **options)


class Migration(f.Cas):
    def setUp(self):
        super().setUp()
        self.pieces = self.dossier()
        self.a = version(getsource(total), "v1")
        self.b = version(getsource(cout))
        self.rapports = {}

    def calculer(self, **kw):
        kw.setdefault("liens", {"lire": ["tarif.total"]})
        return migrer_projet(self.pieces, self.a, self.b, autorise=True, rapports=self.rapports, **kw)

    def temoins(self):
        cas = [(n, total(n), cout(n)) for n in (-5, 0, 1, 1000)]
        self.assertTrue(all(a == b for _, a, b in cas))
        comparaison = self.calculer()["comparaison"]
        rapport = dict(comparaison=comparaison, avant="tarif.total", apres="tarif.cout",
                       cas=[dict(entree=n, avant=a, apres=b) for n, a, b in cas])
        self.rapports["tarif.total"] = rapport
        return dict(comparaison=comparaison, renommages={"tarif.total": "tarif.cout"},
                    tests_concordants={"tarif.total": f.empreinte_document(rapport)})

    def test_empreinte_sans_rapport_ne_suffit_pas(self):
        c = self.temoins()
        self.rapports.clear()
        self.assertIn("lire", self.calculer(constats=c)["revalidation"])

    def test_piece_modifiee_ou_resultats_divergents(self):
        c = self.temoins()
        r = self.rapports["tarif.total"]
        r["cas"][1]["apres"] = 1
        self.assertIn("lire", self.calculer(constats=c)["revalidation"])
        c["tests_concordants"]["tarif.total"] = f.empreinte_document(r)
        self.assertIn("lire", self.calculer(constats=c)["revalidation"])

    def test_autorisation_obligatoire_avant_lecture(self):
        with self.assertRaises(PermissionError):
            migrer_projet(self.pieces, "non lu", None)

    def test_candidat_sans_validation_concordante(self):
        r = self.calculer()
        self.assertEqual(r["differences"]["candidats"], {"tarif.total": ["tarif.cout"]})
        self.assertIn("lire", r["revalidation"])
        temoins = self.temoins()
        temoins.pop("tests_concordants")
        self.assertEqual(self.calculer(constats=temoins)["unites"]["lire"]["preuves_conservees"], [])

    def test_renommage_corrobore_conserve_les_preuves(self):
        r = self.calculer(constats=self.temoins())
        self.assertEqual(r["unites"]["lire"]["preuves_conservees"], ["essai-reliure", "essai-tarif"])
        self.assertEqual(r["indicateurs"]["maitrise"]["numerateur"], 1)
        self.assertEqual(r["unites"]["lire"]["liens"][0]["apres"], "tarif.cout")

    def test_modification_fonctionnelle_apres_renommage(self):
        self.b = version(getsource(cout_revise).replace("cout_revise", "cout"))
        self.assertNotEqual(cout_revise(10), total(10))
        self.assertEqual(self.calculer()["differences"]["candidats"]["tarif.total"], [])
        self.assertIn("lire", self.calculer()["revalidation"])

    def test_constats_obsoletes_refuses(self):
        temoins = self.temoins()
        self.b["modules"]["tarif"] += "\n# ajout"
        with self.assertRaises(ValueError):
            self.calculer(constats=temoins)

    def test_renommage_equivoque(self):
        self.b["modules"]["tarif"] += getsource(cout).replace("cout", "frais")
        r = self.calculer(constats=self.temoins())
        self.assertIn("lire", r["revalidation"])

    def test_declaration_de_compatibilite_seule_refusee(self):
        temoins = self.temoins()
        temoins["tests_concordants"]["tarif.total"] = True
        with self.assertRaises(ValueError):
            self.calculer(constats=temoins)

    def test_suppression_confirmee_historique_preserve(self):
        self.b = version("def delai(n): return 3")
        avant = deepcopy(self.pieces.vue)
        c = dict(comparaison=self.calculer()["comparaison"], retraits=["tarif.total"])
        r = self.calculer(constats=c)
        self.assertEqual(r["archives"], ["lire"])
        self.assertNotIn("lire", r["actives"])
        self.assertEqual(r["indicateurs"]["couverture"]["denominateur"], 2)
        self.assertEqual(r["unites"]["lire"]["preuves_historiques"], avant["unites"]["lire"]["preuves"])
        self.assertIn("predire", r["revalidation"])
        self.assertEqual(r, self.calculer(constats=c))
        self.assertEqual(self.pieces.vue, avant)

    def test_remplacement_de_version_ne_change_pas_de_projet(self):
        for v in [dict(self.b, projet="autre"), dict(self.b, version="v1")]:
            with self.assertRaises(ValueError):
                migrer_projet(self.pieces, self.a, v, autorise=True)

    def test_plusieurs_liens_retrait_partiel(self):
        self.a["modules"]["tarif"] += "def base(n): return n"
        self.b = version("def base(n): return n")
        c = dict(comparaison=self.calculer()["comparaison"], retraits=["tarif.total"])
        r = self.calculer(liens={"lire": ["tarif.total", "tarif.base"]}, constats=c)
        self.assertIn("lire", r["revalidation"])
        self.assertIn("lire", r["actives"])

    def test_absence_de_sources_aucun_diff_pretendu(self):
        self.b = None
        r = self.calculer()
        self.assertIsNone(r["differences"])
        self.assertEqual(r["analyse"], "indisponible")
        self.assertIn("lire", r["en_attente"])

    def test_inventaire_partiel_pas_de_suppression(self):
        self.b["complet"] = False
        c = dict(comparaison=self.calculer()["comparaison"], retraits=["tarif.total"])
        r = self.calculer(constats=c)
        self.assertFalse(r["archives"])
        self.assertIn("lire", r["en_attente"])

    def test_changement_commentaire_seul(self):
        self.b = version("# 2026\n\n" + getsource(total))
        self.assertNotEqual(*self.calculer()["empreintes"])
        self.assertFalse(self.calculer()["revalidation"])

    def test_appelants_indirects_versions_distinctes(self):
        source = "def base(x): return x+1\ndef relais(x): return base(x)\ndef total(x): return relais(x)"
        self.a, self.b = version(source, "v1"), version(source.replace("+1", "+3"))
        r = self.calculer()
        self.assertEqual(r["differences"]["modifications"], ["tarif.base"])
        self.assertEqual(r["differences"]["dependants"], ["tarif.relais", "tarif.total"])
        self.assertIn("lire", r["revalidation"])

    def test_cycle_technique_termine(self):
        source = "def base(x): return total(x-1) if x else 1\ndef total(x): return base(x)"
        self.a, self.b = version(source, "v1"), version(source.replace("else 1", "else 2"))
        self.assertEqual(self.calculer()["differences"]["dependants"], ["tarif.total"])

    def test_dependance_externe_verrouillee_puis_modifiee(self):
        source = "from couts import remise\ndef total(x): return remise(x)"
        self.a = version(source, "v1", dependances={"couts": "2.2"})
        self.b = version(source, dependances={"couts": "2.2"})
        self.assertFalse(self.calculer()["revalidation"])
        self.b["dependances"]["couts"] = "2.3"
        self.assertIn("lire", self.calculer()["revalidation"])
        self.b["dependances"] = {}
        self.assertIn("tarif.total", self.calculer()["differences"]["incertains"])

    def test_variable_globale_modifiee(self):
        source = "COEF=2\ndef total(n):return COEF*n"
        self.a, self.b = version(source, "v1"), version(source.replace("=2", "=9"))
        self.assertIn("lire", self.calculer()["revalidation"])

    def test_sources_douteuses_jamais_executees(self):
        for texte in ("raise RuntimeError('interdit')\ndef total(x):return x",
                      "def total(x):return x.evaluer()", "def total(x):return inconnu(x)",
                      "from .objets import *\ndef total(x):return x", "def total(f):return f(1)"):
            self.a, self.b = version(texte, "v1"), version(texte)
            with self.subTest(texte=texte):
                self.assertIn("lire", self.calculer()["en_attente"])

    def test_lien_etranger_refuse(self):
        with self.assertRaises(ValueError):
            self.calculer(liens={"hors": ["tarif.cout"]})

    def test_carte_attachee_aux_empreintes_exactes(self):
        p = f.ROOT / "evals/benchmark/projet"
        carte = json.loads((f.ROOT / "assets/templates/capacites/carte.exemple.json").read_text("utf8"))
        a = dict(projet="reservation", version="a", complet=True,
                 modules={x.stem: x.read_text("utf8") for x in p.glob("*.py")})
        b = deepcopy(a)
        b["version"] = "b"
        b["modules"]["places"] = b["modules"]["places"].replace("<=", "<")
        r = migrer_projet(self.pieces, a, b, autorise=True, carte=carte)
        self.assertEqual(r["differences"]["dependants"], ["service.message_reservation"])
        self.assertIn("predire", r["revalidation"])
        self.assertIn("expliquer", r["en_attente"])
        carte["ancrages"][0]["source"]["revision"] = "1" * 64
        r = migrer_projet(self.pieces, a, b, autorise=True, carte=carte)
        self.assertIn("lire", r["en_attente"])

    def test_ajout_isole_ne_reinitialise_pas(self):
        self.b = version(getsource(total) + getsource(cout))
        r = self.calculer()
        self.assertEqual(r["differences"]["ajouts"], ["tarif.cout"])
        self.assertEqual(r["unites"]["lire"]["etat_actuel"], "maitrise")

    def test_un_renommage_ne_cache_pas_un_callee_modifie(self):
        self.a = version("def u(x):return x+1\ndef total(x):return u(x)", "v1")
        self.b = version("def u(x):return x+2\ndef cout(x):return u(x)")
        c = self.temoins()
        self.assertIn("lire", self.calculer(constats=c)["revalidation"])

    def test_constante_importee_indirectement_reste_incertaine(self):
        code = "from taux import CONSTANTE\nprix = CONSTANTE\ndef total(n):return prix*n"
        self.a, self.b = version(code, "v1"), version(code)
        self.a["modules"]["taux"] = "CONSTANTE = 2"
        self.b["modules"]["taux"] = "CONSTANTE = 3"
        self.assertIn("lire", self.calculer()["en_attente"])
