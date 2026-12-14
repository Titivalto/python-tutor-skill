"""Vérifie les supports de la bêta sur les ressources de développement de confiance."""
import ast
from itertools import product
from pathlib import Path
import re
import unittest

RACINE = Path(__file__).resolve().parents[1]


def exemple():
    texte = (RACINE / "docs/changements.md").read_text(encoding="utf-8")
    [source] = re.findall(r"```python\n(def relever\(.*?\n)```", texte, re.S)
    return source


def relever(source, valeurs):
    # Uniquement l'exemple fourni par les sources du dépôt, jamais une remise.
    espace = {"__builtins__": {}}
    exec(compile(source, "exemple-de-la-beta", "exec"), espace)
    return espace["relever"](valeurs)


class Boucles(unittest.TestCase):
    def test_trace_avec_separateurs_consecutifs(self):
        source = exemple()
        for longueur in range(6):
            for seq in product((None, -1, 0, 3), repeat=longueur):
                # Oracle indépendant par somme depuis le dernier séparateur.
                debut = 0
                attendu = []
                for i, v in enumerate(seq):
                    if v is None:
                        debut = i + 1
                    else:
                        attendu.append(sum(seq[debut:i+1]))
                self.assertEqual(relever(source, seq), attendu, seq)

    def test_saut_ne_reinitialise_pas(self):
        arbre = ast.parse(exemple())
        [branche] = [n for n in ast.walk(arbre) if isinstance(n, ast.If)]
        branche.body = [n for n in branche.body if not isinstance(n, ast.Assign)]
        self.assertEqual(relever(arbre, [2, None, 3]), [2, 5])

    def test_affectation_ne_fait_pas_sauter(self):
        arbre = ast.parse(exemple())
        [branche] = [n for n in ast.walk(arbre) if isinstance(n, ast.If)]
        branche.body = [n for n in branche.body if not isinstance(n, ast.Continue)]
        with self.assertRaises(TypeError):
            relever(arbre, [2, None, 3])


class Navigation(unittest.TestCase):
    def test_toutes_les_fiches_sont_accessibles_depuis_le_guide(self):
        attente = [RACINE / "SKILL.md"]
        vus = set()
        while attente:
            f = attente.pop()
            if f in vus:
                continue
            vus.add(f)
            contenu = f.read_text(encoding="utf-8")
            for lien in re.findall(r"\]\(([^)]+)\)", contenu):
                chemin = lien.split("#", 1)[0]
                if not chemin or chemin.startswith(("https://", "http://")):
                    continue
                cible = (f.parent / chemin).resolve()
                self.assertTrue(cible.is_relative_to(RACINE) and cible.exists(), (f, lien))
                if cible.suffix == ".md":
                    attente.append(cible)
        self.assertFalse(set((RACINE / "references").glob("*.md")) - vus)

    def test_tous_les_modules_locaux_de_conseil_sont_presents(self):
        # Fermer le graphe des imports locaux sans dépendre d'un répertoire de tests.
        import sys
        dossier = RACINE / "scripts"
        modules = {p.stem for p in dossier.glob("*.py")}
        directs = set()
        for p in dossier.glob("*.py"):
            for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
                if isinstance(n, ast.ImportFrom):
                    directs.add((n.module or "").split(".")[0])
                if isinstance(n, ast.Import):
                    directs.update(a.name.split(".")[0] for a in n.names)
        self.assertFalse(directs - sys.stdlib_module_names - modules - {"jsonschema", "rfc3339_validator", "tzdata"})
