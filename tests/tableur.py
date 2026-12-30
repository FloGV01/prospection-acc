"""Un petit calculateur de formules Excel, pour les tests : il relit chaque formule du fichier et la refait, sans rien savoir de l'app."""
import datetime
import math
import re

import openpyxl
from openpyxl.utils import column_index_from_string, get_column_letter

JETON = re.compile(r"""\s*(?:(?P<nb>\d+\.?\d*(?:[eE][+-]?\d+)?)|(?P<txt>"(?:[^"]|"")*")|(?P<ref>(?:'[^']+'!)?\$?[A-Z]{1,3}\$?\d+)|(?P<fn>[A-Z]+)\(|(?P<op><=|>=|<>|[-+*/^=<>(),:]))""")
EPOQUE = datetime.datetime(1899, 12, 30)


class Erreur(Exception):
    """#N/A, #NUM! ou #DIV/0! : IFERROR l'attrape."""


def plat(v):
    return [x for l in v for x in l] if isinstance(v, list) else [v]


def nombres(args):
    return [x for a in args for x in plat(a) if isinstance(x, (int, float)) and not isinstance(x, bool)]


def nombre(v):
    if v is None or v == "":
        if v == "":
            raise Erreur("texte vide dans un calcul")
        return 0
    if isinstance(v, str):
        raise Erreur(f"texte : {v}")
    return v


def deux(a, b, f):
    if isinstance(a, list) or isinstance(b, list):
        forme = a if isinstance(a, list) else b
        return [[f(a[i][j] if isinstance(a, list) else a, b[i][j] if isinstance(b, list) else b) for j in range(len(forme[0]))] for i in range(len(forme))]
    return f(a, b)


def tri(flux):
    van = lambda r: sum(f / (1 + r) ** t for t, f in enumerate(flux))
    if not (min(flux) < 0 < max(flux)):
        raise Erreur("NUM")
    a, b = 0 if sum(flux) > 0 else -.99, 1000
    if van(a) < 0 or van(b) > 0:
        raise Erreur("NUM")
    for _ in range(200):
        m = (a + b) / 2
        a, b = (m, b) if van(m) > 0 else (a, m)
    return (a + b) / 2


class Classeur:
    def __init__(self, fichier):
        self.w, self.vu, self.fait = openpyxl.load_workbook(fichier), {}, {}

    def valeur(self, feuille, col, lig):
        cle = (feuille, col, lig)
        if cle not in self.vu:
            v = self.w[feuille].cell(lig, col).value
            if isinstance(v, datetime.datetime):
                v = (v - EPOQUE).days
            if isinstance(v, str) and v.startswith("="):
                self.vu[cle] = Erreur("boucle")
                try:
                    v = Lecteur(self, feuille, v[1:]).tout()
                except (Erreur, ZeroDivisionError) as e:
                    v = e
            self.vu[cle] = v
        if isinstance(self.vu[cle], Exception):
            raise Erreur(f"{cle} : {self.vu[cle]}")
        return self.vu[cle]


class Lecteur:
    """Les branches d'un IF ne sont calculées que si elles servent : paresseux = True lit sans calculer."""

    def __init__(self, classeur, feuille, texte):
        self.c, self.f, self.texte, self.i, self.sec = classeur, feuille, texte, 0, 0

    def voir(self):
        if self.i >= len(self.texte.rstrip()):
            return None, None
        m = JETON.match(self.texte, self.i)
        assert m, f"formule illisible : {self.texte[self.i:]}"
        self.suite = m.end()
        return m.lastgroup, m.group(m.lastgroup)

    def prendre(self, attendu=None):
        g, t = self.voir()
        assert attendu is None or t == attendu, f"{attendu} attendu dans {self.texte}"
        self.i = self.suite
        return g, t

    def tout(self):
        v = self.comparer()
        assert self.voir()[1] is None, self.texte
        return 0 if v is None else v

    def comparer(self):
        a = self.somme()
        while self.voir()[1] in ("=", "<", ">", "<=", ">=", "<>"):
            op = self.prendre()[1]
            b = self.somme()
            vide = lambda x, y: ("" if isinstance(y, str) else 0) if x is None else x
            regle = {"=": lambda x, y: x == y, "<>": lambda x, y: x != y, "<": lambda x, y: x < y, ">": lambda x, y: x > y, "<=": lambda x, y: x <= y, ">=": lambda x, y: x >= y}[op]
            a = None if self.sec else deux(a, b, lambda x, y: regle(vide(x, y), vide(y, x)))
        return a

    def chaine(self, suivant, regles):
        a = suivant()
        while self.voir()[1] in regles:
            f = regles[self.prendre()[1]]
            b = suivant()
            a = None if self.sec else deux(a, b, lambda x, y: f(nombre(x), nombre(y)))
        return a

    def somme(self):
        return self.chaine(self.produit, {"+": lambda x, y: x + y, "-": lambda x, y: x - y})

    def produit(self):
        return self.chaine(self.puissance, {"*": lambda x, y: x * y, "/": lambda x, y: x / y})

    def puissance(self):
        return self.chaine(self.signe, {"^": lambda x, y: x ** y})

    def signe(self):
        if self.voir()[1] == "-":
            self.prendre()
            v = self.signe()
            return None if self.sec else -nombre(v)
        return self.atome()

    def coin(self, ref):
        feuille, _, case = ref.rpartition("!")
        m = re.fullmatch(r"\$?([A-Z]+)\$?(\d+)", case)
        return (feuille.strip("'") or self.f, column_index_from_string(m[1]), int(m[2]))

    def atome(self):
        g, t = self.prendre()
        if g == "nb":
            return float(t) if "." in t or "e" in t.lower() else int(t)
        if g == "txt":
            return t[1:-1].replace('""', '"')
        if t == "(":
            v = self.comparer()
            self.prendre(")")
            return v
        if g == "ref":
            a = self.coin(t)
            if self.voir()[1] == ":":
                self.prendre()
                b = self.coin(self.prendre()[1])
                return None if self.sec else self.plage(a, b)
            return None if self.sec else self.c.valeur(*a)
        assert g == "fn", (t, self.texte)
        return self.fonction(t)

    def plage(self, a, b):
        return [[self.c.valeur(a[0], c, l) for c in range(a[1], b[1] + 1)] for l in range(a[2], b[2] + 1)]

    def arguments(self, lire=None):
        """lire(rang, déjà lus) dit si cet argument doit être calculé."""
        l = []
        while True:
            sec = self.sec or (lire and not lire(len(l), l))
            self.sec, avant = sec, self.sec
            depart = self.i
            try:
                l.append(self.comparer())
            except (Erreur, ZeroDivisionError) as e:
                if self.sec or lire is None:
                    raise
                l.append(e)
                self.i, self.sec = depart, 1
                self.comparer()
            self.sec = avant
            if self.prendre()[1] == ")":
                return l

    def fonction(self, nom):
        if nom == "IF":
            v = self.arguments(lambda i, l: i == 0 or (not isinstance(l[0], Exception) and bool(l[0]) == (i == 1)))
            if self.sec:
                return None
            r = v[0] if isinstance(v[0], Exception) else v[1] if v[0] else v[2]
        elif nom == "IFERROR":
            v = self.arguments(lambda i, l: i == 0 or isinstance(l[0], Exception))
            r = v[1] if isinstance(v[0], Exception) else v[0]
        else:
            a = self.arguments()
            if self.sec:
                return None
            r = {"SUM": lambda: sum(nombres(a)), "MIN": lambda: min(nombres(a), default=0), "MAX": lambda: max(nombres(a), default=0), "AND": lambda: all(a), "OR": lambda: any(a), "INT": lambda: math.floor(a[0]), "N": lambda: a[0] if isinstance(a[0], (int, float)) else 0,
                 "CHOOSE": lambda: a[int(a[0])], "DATE": lambda: (datetime.datetime(int(a[0]), int(a[1]), int(a[2])) - EPOQUE).days, "NPV": lambda: sum(f / (1 + a[0]) ** (t + 1) for t, f in enumerate(nombres(a[1:]))),
                 "IRR": lambda: tri(nombres(a[:1])), "ISNUMBER": lambda: [[isinstance(x, (int, float)) for x in l] for l in a[0]], "INDEX": lambda: plat(a[0])[int(a[1]) - 1], "MATCH": lambda: self.rang(a),
                 "SUMPRODUCT": lambda: self.croiser(a)}[nom]()
        if isinstance(r, Exception):
            raise Erreur(str(r))
        return r

    @staticmethod
    def rang(a):
        l = plat(a[1])
        if a[0] not in l:
            raise Erreur("N/A")
        return l.index(a[0]) + 1

    @staticmethod
    def croiser(a):
        """Une case vide ou un texte compte pour zéro."""
        total = 0
        for l in zip(*(plat(x) for x in a), strict=True):
            p = 1
            for x in l:
                p *= x if isinstance(x, (int, float)) else 0
            total += p
        return total


def recalculer(fichier):
    """{ (feuille, « B4 ») : valeur } pour chaque formule du classeur."""
    c, r = Classeur(fichier), {}
    for f in c.w:
        for ligne in f.iter_rows():
            for x in ligne:
                if isinstance(x.value, str) and x.value.startswith("="):
                    r[(f.title, f"{get_column_letter(x.column)}{x.row}")] = c.valeur(f.title, x.column, x.row)
    return r
