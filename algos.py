import math
import random
import time
from collections import deque


def limite_ms(m):
    return 60 + m * math.log(m / 60)


def creer_grille(m, densite, graine=None):
    w = m + 2
    g = bytearray([1]) * (w * w)
    hasard = random.Random(graine)
    for l in range(m):
        base = (l + 1) * w + 1
        for c in range(m):
            if hasard.random() >= densite:
                g[base + c] = 0
    depart = w + 1
    arrivee = m * w + m
    g[depart] = 0
    g[arrivee] = 0
    return g, w, depart, arrivee


def creer_grille_blocs(m, densite, graine=None):
    w = m + 2
    g = bytearray([1]) * (w * w)
    for l in range(1, m + 1):
        g[l * w + 1:l * w + m + 1] = bytes(m)
    hasard = random.Random(graine)
    cible = int(densite * m * m)
    poses = 0
    while poses < cible:
        forme = hasard.choice(("mur_h", "mur_v", "bloc"))
        if forme == "mur_h":
            h, larg = 1, hasard.randint(3, 9)
        elif forme == "mur_v":
            h, larg = hasard.randint(3, 9), 1
        else:
            h, larg = hasard.randint(2, 4), hasard.randint(2, 4)
        l0 = hasard.randint(1, max(1, m - h + 1))
        c0 = hasard.randint(1, max(1, m - larg + 1))
        for l in range(l0, min(l0 + h, m + 1)):
            for c in range(c0, min(c0 + larg, m + 1)):
                coin_depart = l <= 3 and c <= 3
                coin_arrivee = l >= m - 2 and c >= m - 2
                if not coin_depart and not coin_arrivee and g[l * w + c] == 0:
                    g[l * w + c] = 1
                    poses += 1
    return g, w, w + 1, m * w + m


def _remonter(parent, depart, arrivee):
    chemin = [arrivee]
    while chemin[-1] != depart:
        chemin.append(parent[chemin[-1]])
    chemin.reverse()
    return chemin


#Algorithme 1 : BFS 

def bfs(g, w, depart, arrivee, visitees=None):
    parent = [-1] * len(g)
    parent[depart] = depart
    file = deque([depart])
    explorees = 0
    while file:
        u = file.popleft()
        explorees += 1
        if visitees is not None:
            visitees.append(u)
        if u == arrivee:
            return _remonter(parent, depart, arrivee), explorees
        for v in (u - 1, u + 1, u - w, u + w):
            if g[v] == 0 and parent[v] == -1:
                parent[v] = u
                file.append(v)
    return None, explorees


#Algorithme 2 : A* 

def astar(g, w, depart, arrivee, max_explorees=None, echeance=None, visitees=None):
    n = len(g)
    parent = [-1] * n
    cout = [-1] * n
    ferme = bytearray(n)
    gl, gc = divmod(arrivee, w)
    dl, dc = divmod(depart, w)
    f0 = abs(dl - gl) + abs(dc - gc)
    cout[depart] = 0
    parent[depart] = depart
    seaux = [[depart]]
    explorees = 0
    k = 0
    while k < len(seaux):
        seau = seaux[k]
        while seau:
            u = seau.pop()
            if ferme[u]:
                continue
            ferme[u] = 1
            explorees += 1
            if visitees is not None:
                visitees.append(u)
            if u == arrivee:
                return _remonter(parent, depart, arrivee), explorees
            if max_explorees and explorees > max_explorees:
                return None, explorees
            if echeance is not None and not explorees & 127 and time.perf_counter() > echeance:
                return False, explorees
            gu = cout[u] + 1
            for v in (u - 1, u + 1, u - w, u + w):
                if g[v] == 0 and not ferme[v] and (cout[v] == -1 or gu < cout[v]):
                    cout[v] = gu
                    parent[v] = u
                    l, c = divmod(v, w)
                    f = gu + abs(l - gl) + abs(c - gc) - f0
                    while len(seaux) <= f:
                        seaux.append([])
                    seaux[f].append(v)
        k += 1
    return None, explorees




SEUIL_DENSITE = 0.35


def densite(g, w):
    m = w - 2
    return (g.count(1) - (w * w - m * m)) / (m * m)


def choisir_algorithme(g, w):
    return "BFS" if densite(g, w) > SEUIL_DENSITE else "A*"


# Niveau 2 : réparation locale du chemin

def sans_boucles(chemin):
    derniere = {case: k for k, case in enumerate(chemin)}
    res, k = [], 0
    while k < len(chemin):
        res.append(chemin[k])
        k = derniere[chemin[k]] + 1
    return res


def reparer(g, w, restant, arrivee, algo_complet):

    bloques = [j for j, case in enumerate(restant) if g[case] == 1]
    if bloques:
        j, k = bloques[0], bloques[-1] + 1
        local, expl = astar(g, w, restant[j - 1], restant[k], 500)
        if local:
            return sans_boucles(restant[:j - 1] + local + restant[k + 1:]), "locale", expl
    elif restant[-1] == arrivee:
        return restant, "inchangée", 0
    complet, expl = algo_complet(g, w, restant[0], arrivee)
    if complet:
        return complet, "complète", expl
    return None, "impossible", expl


#  Niveau 3 : plus court chemin sous contrainte de temps
def distance_manhattan(w, a, b):
    la, ca = divmod(a, w)
    lb, cb = divmod(b, w)
    return abs(la - lb) + abs(ca - cb)


def retrait_utile(w, pos, idx, arrivee, nb_pas):

    return distance_manhattan(w, pos, idx) + distance_manhattan(w, idx, arrivee) < nb_pas


def ameliorer(g, w, restant, arrivee, budget_ms):

    echeance = time.perf_counter() + budget_ms / 1000
    opt, expl = astar(g, w, restant[0], arrivee, None, echeance)
    if opt and len(opt) < len(restant):
        return opt, "raccourci", expl
    return restant, "inchangée", expl


def replanifier_optimal(g, w, restant, arrivee, budget_ms, algo_complet):


    debut = time.perf_counter()
    rapide, genre, expl = reparer(g, w, restant, arrivee, algo_complet)
    if genre == "inchangée" or rapide is None:
        return rapide, genre, expl
    if genre == "complète":
        return rapide, "optimale", expl
    if len(rapide) - 1 == distance_manhattan(w, restant[0], arrivee):
        return rapide, "locale (optimale)", expl
    reste = budget_ms - (time.perf_counter() - debut) * 1000
    opt, e2 = astar(g, w, restant[0], arrivee, None, time.perf_counter() + max(reste, 0) / 1000)
    if opt is False or opt is None:
        return rapide, "locale (budget dépassé)", expl + e2
    return opt, "optimale", expl + e2


def benchmark(tailles=(60, 100, 200, 300, 500), taux=0.20, essais=5):

    lignes = []
    for m in tailles:
        for graine in range(100):
            g, w, d, a = creer_grille_blocs(m, taux, graine)
            if astar(g, w, d, a)[0] is not None:
                break
        nom = choisir_algorithme(g, w)
        algo = bfs if nom == "BFS" else astar
        debut = time.perf_counter()
        for _ in range(essais):
            algo(g, w, d, a)
        ms = (time.perf_counter() - debut) / essais * 1000
        lignes.append((m, nom, ms, limite_ms(m), len(g)))
    return lignes
