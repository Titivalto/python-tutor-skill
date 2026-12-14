"""Variantes indépendantes du dernier contre-audit. Aucun projet soumis n'est exécuté."""
from copy import deepcopy
import json
import sys
import unittest

if __package__:
    from . import fixtures_p4 as f
else:
    import fixtures_p4 as f

sys.path.insert(0, str(f.ROOT / "scripts"))
try:
    from contrats import contenu_pedagogique, empreinte, fuites_examen
    from migration import migrer_projet
    from moteur import Budget, Epreuve, prochaine_action
    from transfert import profil_global, transferer
finally:
    sys.path.pop(0)


class Exercices(f.Cas):
    def paire(self, code, copie):
        premier, second = self.cat["exercices"][:2]
        premier.update(code_initial=code, consigne="Repérer le problème de syntaxe.")
        second.update(dict(premier, id=second["id"], contexte_id=second["contexte_id"], code_initial=copie))
        a = self.s["tentatives"][0]["attestation"]
        for t, ex in zip(self.s["tentatives"], (premier, second)):
            t["attestation"].update(empreinte_contenu=empreinte(ex),
                                    criteres_observes=deepcopy(a["criteres_observes"]))
        self.ouverture(0)
        return premier, second

    def test_sujet_incomplet_ligne_de_commentaire(self):
        src = "n = 2\nif n ==\n    print(n)"
        self.paire(src, src.replace("if", "#\nif"))
        with self.assertRaises(ValueError):
            self.dossier()

    def test_sujet_incomplet_fins_de_ligne_du_registre(self):
        src = "n = 2\nif n == 2 # exemple\n    print(n)"
        a, b = self.paire(src, src.replace("\n", "\r"))
        self.assertEqual(empreinte(a), empreinte(b))
        with self.assertRaises(ValueError):
            self.dossier()

    def test_retrait_sur_un_projet_aux_fins_de_ligne_differentes(self):
        def projet(nom, separateur, retirer):
            c = f.Cas()
            c.setUp()
            sujet = c.cat["exercices"][1]
            sujet["code_initial"] = separateur.join(["n=2", "if n == 2  # exemple", "    print(n)"])
            c.s["tentatives"][1]["attestation"]["empreinte_contenu"] = empreinte(sujet)
            c.ouverture(0)
            c.projet(nom)
            if retirer:
                c.retrait(1)
            return c.dossier()

        a, b = projet("debut", "\n", False), projet("fin", "\r", True)
        self.assertEqual(profil_global([a, b], autorise=True)["contenus_distincts"], 0)
        r = transferer([a], b, autorise=True, contextes_confirmes=["lire"])
        self.assertEqual(r["conseils"]["lire"], "aucun_transfert")
        self.assertFalse(r["validations_importees"])

    def test_deux_empreintes_publiques_identiques_ne_font_pas_deux_contenus(self):
        src = "n = 2\nif n ==\n    print(n)"
        a, b = self.paire(src, "  " + src)
        self.assertEqual(empreinte(a), empreinte(b))
        self.assertEqual(contenu_pedagogique(a), contenu_pedagogique(b))

    def test_formatage_du_code_invalide(self):
        def cle(s):
            return contenu_pedagogique(dict(consigne="Lire.", code_initial=s, contraintes=[]))

        for fin in ("if n ==\n    print(n)", "print(n +", "if n == 2 # test\n    print(n)"):
            src = "n = 2\n" + fin
            for sep in ("\n", "\r\n", "\r"):
                for milieu in ("", "  #   \n", "   \n", "\n# note\n"):
                    copie = ("n=2\n" + milieu + fin).replace("\n", sep)
                    with self.subTest(fin=fin, sep=sep, milieu=milieu):
                        self.assertEqual(cle(src), cle(copie))
            self.assertNotEqual(cle(src), cle(src.replace("2", "3")))

    def test_le_diese_dans_une_chaine_est_une_donnee(self):
        def cle(s):
            return contenu_pedagogique(dict(consigne="Lire.", code_initial=s, contraintes=[]))

        for modele in ('n = "#A"\nif n ==', 'n = """a\n#A\nb"""\nif n ==', 'n = """\n#A'):
            self.assertNotEqual(cle(modele), cle(modele.replace("#A", "#B")))


class EtatsPartages(f.Cas):
    def projection(self, texte, aide, **plus):
        def version(n):
            return dict(projet="atelier", version=str(n), complet=True,
                        modules=dict(recette=texte, outils=aide.replace("@", str(n)), **plus))
        r = migrer_projet(self.dossier(), version(2), version(3), autorise=True, liens={"lire": ["recette.total"]})
        u = r["unites"]["lire"]
        self.assertEqual(len(u["preuves_historiques"]), 2)
        return u["preuves_conservees"]

    def test_modification_argument_a_la_definition(self):
        for action in ("from outils import initialiser\ndef init(z=initialiser(E)): pass",
                       "import outils as o\ndef init(*, z=o.initialiser(x=E)): pass"):
            texte = "E=[0]\n" + action + "\ndef total():return E[0]"
            with self.subTest(action=action):
                self.assertFalse(self.projection(texte, "def initialiser(x): x[0]=@"))

    def test_ecriture_indirecte_par_relais(self):
        texte = "from relais import fixer as maj\nE=[0]\ndef init(): maj(E)\ndef total():return E[0]"
        relais = "import outils\ndef fixer(x): outils.initialiser(x)"
        self.assertFalse(self.projection(texte, "def initialiser(x): x[0]=@", relais=relais))

    def test_appel_par_defaut_dans_une_autre_fonction(self):
        texte = "from outils import initialiser\nE=[0]\ndef init(z=initialiser(E)): pass\ndef total():return E[0]"
        # Sans les sources de la fonction appelée, son effet reste inconnu.
        def version(n):
            return dict(projet="atelier", version=str(n), complet=True,
                        modules={"recette": texte}, dependances={"outils": "1.0"})
        rapport = migrer_projet(self.dossier(), version(1), version(2), autorise=True,
                                 liens={"lire": ["recette.total"]})
        self.assertFalse(rapport["unites"]["lire"]["preuves_conservees"])

    def test_import_sans_transmission(self):
        texte = "from outils import initialiser\nE=[0]\ndef total():return E[0]"
        self.assertEqual(len(self.projection(texte, "def initialiser(x): x[0]=@")), 2)


class Diffusion(unittest.TestCase):
    def cas(self, nom):
        def modele(fichier):
            return json.loads((f.ROOT / "assets/templates" / (fichier + ".exemple.json")).read_text("utf8"))

        prive = modele("prive")
        exercice = next(x for x in modele("catalogue")["exercices"] if x["id"] == nom)
        reserve = next(x for x in prive["exercices"] if x["exercice_id"] == nom)["tests_prives"][0]
        self.assertFalse(fuites_examen({"exercices": [exercice]}, prive))
        return {"exercices": [exercice]}, prive, reserve

    def test_cas_prive_complet_sans_prefixe_public(self):
        for nom in ("liste-lecture", "valeur-panier"):
            examen, prive, test = self.cas(nom)
            examen["exercices"][0]["exemples"] = [test["assertion_python"].splitlines()[-1]]
            with self.subTest(nom=nom):
                self.assertTrue(fuites_examen(examen, prive))

    def test_rendre_public_le_suffixe_en_changeant_le_libelle(self):
        examen, prive, test = self.cas("liste-lecture")
        fiche = examen["exercices"][0]
        fiche["tests_publics"][0]["description"] = "Démonstration courte."
        fiche["exemples"] = [test["assertion_python"].splitlines()[-1]]
        self.assertTrue(fuites_examen(examen, prive))

    def test_extension_privee_dans_un_deuxieme_test(self):
        examen, prive, test = self.cas("liste-lecture")
        suite = "assert depart(['B']) == 'B'\nassert depart(['X', 'Y']) == 'X'"
        test["assertion_python"] += "\n" + suite
        publics = examen["exercices"][0]["tests_publics"]
        publics.append(dict(publics[0], id="autre", description="Nouvel essai",
                            assertion_python="\n".join(test["assertion_python"].splitlines()[1:])))
        self.assertTrue(fuites_examen(examen, prive))
        publics[-1]["assertion_python"] = 'assert depart(["X","Y"])=="X"'
        self.assertTrue(fuites_examen(examen, prive))
        publics[-1]["assertion_python"] += '\nassert depart(["V"])=="V"'
        self.assertTrue(fuites_examen(examen, prive))
        publics[-1]["assertion_python"] = 'assert depart(["Z"])=="Z"'
        self.assertFalse(fuites_examen(examen, prive))

    def test_changement_des_identifiants_des_deux_fragments(self):
        examen, prive, test = self.cas("liste-lecture")
        publics = examen["exercices"][0]["tests_publics"]
        publics[0].update(id="debut", description="Premier cas.")
        self.assertFalse(fuites_examen(examen, prive))
        publics.append(dict(publics[0], id="fin", description="Autre cas.",
                            assertion_python='assert depart(["B", "A"])=="B"'))
        self.assertTrue(fuites_examen(examen, prive))

    def test_un_exemple_independant_ne_suffit_pas_a_alimenter_une_alerte(self):
        examen, prive, test = self.cas("liste-lecture")
        test["assertion_python"] = "v = depart(['Y'])\nassert v == 'Y'"
        test["description"] = "Essai à part."
        x = examen["exercices"][0]
        x["exemples"] = ["assert v == 'Y'"]
        self.assertFalse(fuites_examen(examen, prive))
        x["exemples"].append("v=depart(['Y'])")
        self.assertTrue(fuites_examen(examen, prive))


class PorteeInitialisation(f.Cas):
    def nature(self, source, nouvelle=None):
        def version(n, texte):
            return dict(projet="atelier", version=str(n), complet=True, modules={"valeurs": texte})
        r = migrer_projet(self.dossier(), version(1, source), version(2, nouvelle or source),
                          autorise=True, liens={"lire": ["valeurs.total"]})
        self.assertEqual(len(r["unites"]["lire"]["preuves_historiques"]), 2)
        return r["unites"]["lire"]["decision"]

    def test_defaut_calcule_localement_et_fonction_independante(self):
        for expression in ("x", "2 * x + 1", "x < 7", "42"):
            source = (f"def exact(x): return {expression}\ndef autre(x=exact(7)): return x\n"
                      "def total(): return 42")
            with self.subTest(expression=expression):
                self.assertEqual(self.nature(source), "conserver")
                self.assertEqual(self.nature(source, source.replace("return 42", "return 43")), "reverifier")

    def test_defaut_local_avec_ecriture_ou_argument_partage(self):
        for fonction, argument in (("global E\n E=[x]", "7"), ("x[0]=7", "E"),
                                   ("return x.pop()", "E"), ("return callback(x)", "7"),
                                   ("return x + E[0]", "7"), ("return x", ""), ("return x", "7, 8")):
            source = (f"E=[0]\ndef exact(x):\n {fonction}\ndef autre(x=exact({argument})):return x\n"
                      "def total():return E[0]")
            with self.subTest(fonction=fonction):
                self.assertNotEqual(self.nature(source), "conserver")


class ChangementDeTache(unittest.TestCase):
    def reponse(self, passage=None, evenement="corriger"):
        return prochaine_action(["rappel_cible_ou_transfert"], Budget(600), 80,
                                 ponctuel=True, epreuve=passage, acte=evenement)

    def test_essai_anterieur_pendant_un_rappel_libre(self):
        self.assertEqual(self.reponse(), "reponse_directe")

    def test_essai_anterieur_pendant_une_epreuve_puis_pause(self):
        p = Epreuve()
        self.assertEqual(self.reponse(p), "attendre_sans_jugement")
        self.assertEqual(self.reponse(p, "pause"), "suspendre_sans_retour")
        self.assertEqual(self.reponse(p), "attendre_reprise")
        self.assertEqual(self.reponse(p, "reprendre"), "reprendre_meme_regle")
        self.assertEqual(self.reponse(p, "remise_finale"), "corriger_selon_regle")
        self.assertEqual(self.reponse(p), "cloturee")
