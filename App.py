import math
import random
import sys
import time
import tkinter as tk
from algos import (creer_grille, creer_grille_blocs, bfs, astar, choisir_algorithme, limite_ms, reparer,
                   replanifier_optimal, retrait_utile, ameliorer, benchmark, densite, SEUIL_DENSITE)

#Paramètres 

M = 60                       # dimension de la grille 
PLATEAU = 540                # taille du plateau en pixels
PAD = 14                     # marge autour du plateau
CASE = max(2, PLATEAU // M)  # taille d'une case en pixels
DENSITE = 0.15               # proportion d'obstacles au départ
NB_MESURES = 20              # répétitions pour le temps moyen du premier calcul
DELAI = 60                   # millisecondes entre deux pas du robot
LARG = 270                   # largeur des jauges


FOND, CARTE, PLATEAU_BG, BORD, STAT_BG = "#F3F5F9", "#FFFFFF", "#FAFBFD", "#DDE3EE", "#F1F4F9"
TEXTE, TEXTE2 = "#1B2333", "#6B778C"
ACCENT, CHEMIN, DEST, ROUGE = "#3B6EF5", "#FF8A3D", "#22B573", "#E5484D"
OBSTACLE, TRACE = "#8A96AD", "#A9C0FF"

POLICE = ("Segoe UI", 10)
POLICE_B = ("Segoe UI", 10, "bold")
POLICE_TITRE = ("Segoe UI", 18, "bold")
POLICE_VAL = ("Segoe UI", 16, "bold")
POLICE_PETIT = ("Segoe UI", 8)


grille = W = depart = arrivee = None
pos = None                   # case actuelle du robot
chemin = None                # chemin restant (chemin[i] = position du robot)
parcouru = []                # cases déjà traversées
i = 0
en_cours = False
bloque = False               
minuteur = None
minuteur_exp = None          
algo, nom_algo = astar, "A*"
dernieres = (None, None, None)
dernier_message = "Clique sur la grille pour poser ou retirer un obstacle."


def generer():
       while True:
        g, w, d, a = creer_grille(M, DENSITE)
        if astar(g, w, d, a)[0] is not None:
            return g, w, d, a


grille, W, depart, arrivee = generer()
pos = depart
parcouru = [depart]


def px(colonne):
        return PAD + (colonne - 1) * CASE


def xy(indice):
    l, c = divmod(indice, W)
    return px(c) + CASE / 2, px(l) + CASE / 2


def rect_arrondi(x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


def melanger(c1, c2, t):
 
    rgb = lambda c: [int(c[k:k + 2], 16) for k in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a * t + b * (1 - t)) for a, b in zip(rgb(c1), rgb(c2)))


def rectangle_obstacle(idx):
    l, c = divmod(idx, W)
    x, y = px(c), px(l)
    canvas.create_rectangle(x + 1, y + 1, x + CASE - 1, y + CASE - 1, fill=OBSTACLE, outline="", tags=("obst", f"o{idx}"))


def dessiner_robot():
    canvas.delete("robot")
    x, y = xy(pos)
    r = max(CASE * 1.1, 8)
    rect_arrondi(x - r, y - r * 0.85, x + r, y + r * 0.85, r * 0.45, fill=ACCENT, outline="", tags="robot")
    rect_arrondi(x - r * 0.68, y - r * 0.45, x + r * 0.68, y + r * 0.35, r * 0.25, fill="#FFFFFF", outline="", tags="robot")
    for dx in (-0.3, 0.3):
        canvas.create_oval(x + r * (dx - 0.15), y - r * 0.22, x + r * (dx + 0.15), y + r * 0.08,
                           fill=TEXTE, outline="", tags="robot")


def dessiner_arrivee():
    canvas.delete("arrivee")
    x, y = xy(arrivee)
    r = max(CASE * 1.1, 8)
    canvas.create_oval(x - r, y - r, x + r, y + r, fill=DEST, outline="", tags="arrivee")
    pts = []
    for k in range(10):                             
        a = -math.pi / 2 + k * math.pi / 5
        rr = r * (0.62 if k % 2 == 0 else 0.26)
        pts += [x + rr * math.cos(a), y + rr * math.sin(a)]
    canvas.create_polygon(pts, fill="#FFFFFF", outline="", tags="arrivee")


def dessiner_chemin():
    canvas.delete("chemin")
    canvas.delete("trace")
    epais = max(2, CASE // 3)
    if len(parcouru) > 1:                           
        pts = []
        for case in parcouru:
            pts += list(xy(case))
        canvas.create_line(*pts, fill=TRACE, width=epais, capstyle=tk.ROUND, joinstyle=tk.ROUND, tags="trace")
    if chemin and len(chemin) - i > 1:               
        pts = []
        for case in chemin[i:]:
            pts += list(xy(case))
        canvas.create_line(*pts, fill=CHEMIN, width=epais, capstyle=tk.ROUND, joinstyle=tk.ROUND, tags="chemin")
    ordre()


def ordre():
    for t in ("trace", "chemin", "arrivee", "robot"):
        canvas.tag_raise(t)
    canvas.tag_lower("explore")
    canvas.tag_lower("plateau")


def dessiner():
    canvas.delete("all")
    taille = M * CASE
    rect_arrondi(PAD - 6, PAD - 6, PAD + taille + 6, PAD + taille + 6, 10,
                 fill=PLATEAU_BG, outline=BORD, tags="plateau")
    for l in range(1, M + 1):
        for c in range(1, M + 1):
            if grille[l * W + c] == 1:
                rectangle_obstacle(l * W + c)
    dessiner_arrivee()
    dessiner_robot()
    ordre()



def calculer_vues():
    
    if not exploration.get():
        return None
    vues = []
    algo(grille, W, depart, arrivee, visitees=vues)
    return vues if 0 < len(vues) <= 15000 else None


def jouer_exploration(vues):
   
    pas = max(1, len(vues) // 45)
    debut_c = melanger(DEST, PLATEAU_BG, 0.35)
    fin_c = melanger(CHEMIN, PLATEAU_BG, 0.35)

    def etape(k):
        global minuteur_exp
        minuteur_exp = None
        couleur = melanger(debut_c, fin_c, 1 - k / len(vues))
        for u in vues[k:k + pas]:
            l, c = divmod(u, W)
            canvas.create_rectangle(px(c), px(l), px(c) + CASE, px(l) + CASE,
                                    fill=couleur, outline="", tags="explore")
        ordre()
        if k + pas < len(vues):
            minuteur_exp = fenetre.after(15, etape, k + pas)
        else:
            demarrer_trajet()

    etape(0)


def demarrer_trajet():
    global en_cours
    en_cours = True
    if chemin and any(grille[c] for c in chemin[i:]):    # obstacle posé pendant l'animation
        replanifier()
    else:
        dessiner_chemin()
        message(f"Algorithme choisi : {nom_algo}. Le robot est en route !")
    programmer()



def message(texte):
    global dernier_message
    dernier_message = texte
    etat.config(text=texte)


def maj_stats(temps=None, longueur=None, explorees=None):
    global dernieres
    dernieres = (temps, longueur, explorees)
    limite = limite_ms(M)
    v_temps.config(text="—" if temps is None else f"{temps:.2f} ms")
    v_long.config(text="—" if longueur is None else str(longueur))
    v_expl.config(text="—" if explorees is None else str(explorees))
    if temps is None:
        verdict.config(text=f"Limite autorisée : {limite:.0f} ms", fg=TEXTE2)
    elif temps <= limite:
        verdict.config(text=f"OK · limite {limite:.0f} ms", fg=DEST)
    else:
        verdict.config(text=f"DÉPASSÉ · limite {limite:.0f} ms", fg=ROUGE)
    maj_cerveau()


def maj_cerveau():
   

    d = densite(grille, W)
    c = c_dens
    c.delete("all")
    c.create_rectangle(0, 16, LARG, 26, fill="#FFFFFF", outline=BORD)
    c.create_rectangle(0, 16, min(d / 0.5, 1) * LARG, 26, fill=ACCENT, outline="")
    xs = SEUIL_DENSITE / 0.5 * LARG
    c.create_line(xs, 11, xs, 31, fill=ROUGE, width=2)
    c.create_text(xs, 5, text=f"seuil {SEUIL_DENSITE * 100:.0f} %", fill=ROUGE, font=POLICE_PETIT)
    choix = "BFS" if d > SEUIL_DENSITE else "A*"
    suffixe = "(auto)" if mode.get() == "Auto" else f"(forcé : {mode.get()})"
    c.create_text(0, 40, anchor="w", text=f"Densité {d * 100:.0f} % → {choix} {suffixe}", fill=TEXTE, font=POLICE_B)


    # 2. temps de calcul par rapport à la limite T(m)
    temps, lim = dernieres[0], limite_ms(M)
    c = c_temps
    c.delete("all")
    c.create_rectangle(0, 3, LARG, 13, fill="#FFFFFF", outline=BORD)
    if temps is None:
        texte = f"Budget de temps : {lim:.0f} ms"
    else:
        c.create_rectangle(0, 3, min(max(temps / lim, 0.012), 1) * LARG, 13,
                           fill=DEST if temps <= lim else ROUGE, outline="")
        texte = f"{temps:.2f} ms sur {lim:.0f} ms ({temps / lim * 100:.1f} %)"
    c.create_text(0, 27, anchor="w", text=texte, fill=TEXTE, font=POLICE_B)
    # 3. mémoire : grille aplatie (bytearray) contre liste de listes
    octets = len(grille)
    liste = sys.getsizeof([0] * M) * M + sys.getsizeof([None] * M)
    v_mem.config(text=f"Mémoire : {octets / 1024:.1f} Ko (÷ {liste / octets:.1f} vs liste de listes)".replace(".", ","))



def choisir():
    global algo, nom_algo
    choix = mode.get()
    nom_algo = choisir_algorithme(grille, W) if choix == "Auto" else choix
    algo = bfs if nom_algo == "BFS" else astar


def arreter():
    global en_cours, minuteur, minuteur_exp
    en_cours = False
    if minuteur is not None:
        fenetre.after_cancel(minuteur)
        minuteur = None
    if minuteur_exp is not None:
        fenetre.after_cancel(minuteur_exp)
        minuteur_exp = None


def programmer():
    global minuteur
    minuteur = fenetre.after(DELAI, tick)


def lancer():
    global chemin, i, pos, bloque, parcouru
    arreter()
    pos, i, bloque, parcouru = depart, 0, False, [depart]
    choisir()
    debut = time.perf_counter()
    for _ in range(NB_MESURES):
        trouve, explorees = algo(grille, W, depart, arrivee)
    temps = (time.perf_counter() - debut) / NB_MESURES * 1000
    chemin = trouve
    for etiquette in ("explore", "chemin", "trace"):
        canvas.delete(etiquette)
    dessiner_robot()
    if chemin is None:
        maj_stats(temps, None, explorees)
        message(f"{nom_algo} : aucun chemin possible")
        return
    maj_stats(temps, len(chemin) - 1, explorees)
    vues = calculer_vues()
    if vues:
        message("Exploration en cours...")
        jouer_exploration(vues)
    else:
        demarrer_trajet()


def replanifier():
    global chemin, i, bloque
    restant = chemin[i:] if chemin else [pos]
    debut = time.perf_counter()
    nouveau, genre, expl = replanifier_optimal(grille, W, restant, arrivee, limite_ms(M), algo)
    ms = (time.perf_counter() - debut) * 1000
    canvas.delete("explore")
    if nouveau is None:
        chemin, bloque = None, True
        dessiner_chemin()
        maj_stats(ms, None, expl)
        message("Aucun chemin : retire un obstacle pour débloquer le robot.")
        return
    chemin, i, bloque = nouveau, 0, False
    dessiner_chemin()
    maj_stats(ms, len(chemin) - 1, expl)
    message(f"Obstacle détecté → réparation {genre} en {ms:.2f} ms.")


def ameliorer_chemin():
    
    global chemin, i
    debut = time.perf_counter()
    nouveau, genre, expl = ameliorer(grille, W, chemin[i:], arrivee, limite_ms(M))
    ms = (time.perf_counter() - debut) * 1000
    if genre == "raccourci":
        chemin, i = nouveau, 0
        dessiner_chemin()
        maj_stats(ms, len(chemin) - 1, expl)
        message(f"Un passage s'est ouvert → chemin raccourci en {ms:.2f} ms.")


def basculer(idx):
   
    if idx in (pos, arrivee):
        return
    if grille[idx] == 0:
        grille[idx] = 1
        rectangle_obstacle(idx)
        ordre()
        if en_cours and chemin and idx in chemin[i:]:
            replanifier()                    
    else:
        grille[idx] = 0
        canvas.delete(f"o{idx}")
        if en_cours and chemin is None:
            replanifier()                    
        elif en_cours and retrait_utile(W, pos, idx, arrivee, len(chemin) - 1 - i):
            ameliorer_chemin()              
    maj_cerveau()


def interieur(idx):
    l, c = divmod(idx, W)
    return 1 <= l <= M and 1 <= c <= M


def evenement_aleatoire():
   
    r = random.random()
    if r < 0.12 and chemin and len(chemin) - i > 4:
        idx = random.choice(chemin[i + 2:-1])            
        grille[idx] = 1
        accessible = astar(grille, W, pos, arrivee)[0] is not None
        grille[idx] = 0
        if accessible:
            basculer(idx)
    elif r < 0.24:
        for _ in range(30):
            idx = random.randrange(len(grille))
            if interieur(idx) and grille[idx] == 1:
                basculer(idx)                            
                break


def tick():
    global i, pos, en_cours, minuteur
    minuteur = None
    if not en_cours:
        return
    if aleatoire.get():
        evenement_aleatoire()
    if chemin is not None:
        if i < len(chemin) - 1:
            i += 1
            pos = chemin[i]
            parcouru.append(pos)
            dessiner_robot()
            dessiner_chemin()
        if pos == arrivee:
            en_cours = False
            message("Mission accomplie : le robot est arrivé !")
            return
    programmer()


def clic(event):
    c, l = (event.x - PAD) // CASE + 1, (event.y - PAD) // CASE + 1
    if 1 <= l <= M and 1 <= c <= M:
        basculer(l * W + c)


def nouvelle_grille():
    global grille, W, depart, arrivee, pos, chemin, i, bloque, parcouru
    arreter()
    grille, W, depart, arrivee = generer()
    pos, chemin, i, bloque, parcouru = depart, None, 0, False, [depart]
    dessiner()
    maj_stats()
    message("Nouvelle grille. Clique sur « Lancer le robot ».")


def changer_taille(valeur):
    global M, CASE
    arreter()
    M = int(valeur)
    CASE = max(2, PLATEAU // M)
    canvas.config(width=M * CASE + 2 * PAD, height=M * CASE + 2 * PAD)
    fenetre.title(f"Mission Robot - grille {M} x {M}")
    nouvelle_grille()


def test_performance():
    arreter()
    message("Mesures en cours...")
    fenetre.update()
    lignes = []
    for m, nom, ms, lim, octets in benchmark():
        verdict_txt = "OK" if ms <= lim else "DÉPASSÉ"
        lignes.append(f"{m}×{m} · {nom} · {ms:.1f} ms (limite {lim:.0f}) · {verdict_txt}")
    message("\n".join(lignes))



class Bouton(tk.Label):
    def __init__(self, parent, texte, commande, fond=ACCENT, texte_fond="#FFFFFF"):
        super().__init__(parent, text=texte, bg=fond, fg=texte_fond, font=POLICE_B,padx=12, pady=8, cursor="hand2")

        survol = melanger(fond, "#000000", 0.9)
        self.bind("<Button-1>", lambda e: commande())
        self.bind("<Enter>", lambda e: self.config(bg=survol))
        self.bind("<Leave>", lambda e: self.config(bg=fond))


class Segment(tk.Frame):
    def __init__(self, parent, options, variable, commande=None):
        super().__init__(parent, bg=STAT_BG, padx=2, pady=2)
        self.v, self.cmd, self.items = variable, commande, {}
        for o in options:
            lab = tk.Label(self, text=o, font=POLICE_B, padx=10, pady=5, cursor="hand2")
            lab.pack(side="left", expand=True, fill="x", padx=1)
            lab.bind("<Button-1>", lambda e, o=o: self.choisir(o))
            self.items[o] = lab
        self.rafraichir()

    def choisir(self, o):
        self.v.set(o)
        self.rafraichir()
        if self.cmd:
            self.cmd(o)
        maj_cerveau()

    def rafraichir(self):
        for o, lab in self.items.items():
            actif = self.v.get() == o
            lab.config(bg=ACCENT if actif else STAT_BG, fg="#FFFFFF" if actif else TEXTE2)


class Interrupteur(tk.Frame):
    def __init__(self, parent, texte, variable):
        super().__init__(parent, bg=CARTE)
        self.v = variable
        self.c = tk.Canvas(self, width=38, height=20, bg=CARTE, highlightthickness=0, cursor="hand2")
        self.c.pack(side="left")
        self.lab = tk.Label(self, text=texte, bg=CARTE, fg=TEXTE, font=POLICE, cursor="hand2")
        self.lab.pack(side="left", padx=8)
        for w_ in (self.c, self.lab):
            w_.bind("<Button-1>", lambda e: self.basculer())
        self.rafraichir()

    def basculer(self):
        self.v.set(not self.v.get())
        self.rafraichir()

    def rafraichir(self):
        col = ACCENT if self.v.get() else "#CBD3E1"
        self.c.delete("all")
        self.c.create_oval(1, 1, 19, 19, fill=col, outline=col)
        self.c.create_oval(19, 1, 37, 19, fill=col, outline=col)
        self.c.create_rectangle(10, 1, 28, 20, fill=col, outline=col)
        kx = 28 if self.v.get() else 10
        self.c.create_oval(kx - 7, 3, kx + 7, 17, fill="#FFFFFF", outline="")


def titre_section(parent, texte):
    tk.Label(parent, text=texte.upper(), bg=CARTE, fg=TEXTE2, font=POLICE_PETIT).pack(anchor="w", pady=(7, 2))



fenetre = tk.Tk()
fenetre.title(f"Mission Robot - grille {M} x {M}")
fenetre.config(bg=FOND)
fenetre.resizable(False, False)
mode = tk.StringVar(value="Auto")
taille = tk.StringVar(value=str(M))
aleatoire = tk.BooleanVar(value=False)
exploration = tk.BooleanVar(value=True)

gauche = tk.Frame(fenetre, bg=CARTE, padx=8, pady=8)
gauche.grid(row=0, column=0, padx=(16, 8), pady=16, sticky="n")
canvas = tk.Canvas(gauche, width=M * CASE + 2 * PAD, height=M * CASE + 2 * PAD, bg=CARTE, highlightthickness=0)
canvas.pack()
canvas.bind("<Button-1>", clic)
legende = tk.Frame(gauche, bg=CARTE)
legende.pack(pady=(4, 0))
for couleur, texte in ((ACCENT, "Robot"), (DEST, "Destination"), (OBSTACLE, "Obstacle"), (CHEMIN, "Chemin")):
    tk.Label(legende, text="■", fg=couleur, bg=CARTE, font=POLICE).pack(side="left")
    tk.Label(legende, text=texte, fg=TEXTE2, bg=CARTE, font=POLICE_PETIT).pack(side="left", padx=(2, 12))

droite = tk.Frame(fenetre, bg=CARTE, padx=18, pady=10)
droite.grid(row=0, column=1, padx=(8, 16), pady=16, sticky="ns")
tk.Label(droite, text="Mission Robot", bg=CARTE, fg=TEXTE, font=POLICE_TITRE).pack(anchor="w")

titre_section(droite, "Algorithme")
Segment(droite, ("Auto", "BFS", "A*"), mode).pack(fill="x")
titre_section(droite, "Taille de la grille")
Segment(droite, ("60", "100", "150", "200"), taille, changer_taille).pack(fill="x")
titre_section(droite, "Options")
Interrupteur(droite, "Obstacles aléatoires", aleatoire).pack(anchor="w", pady=2)
Interrupteur(droite, "Voir l'exploration", exploration).pack(anchor="w", pady=2)

boutons = tk.Frame(droite, bg=CARTE)
boutons.pack(fill="x", pady=(10, 2))
Bouton(boutons, "▶  Lancer le robot", lancer).pack(side="left", expand=True, fill="x", padx=(0, 4))
Bouton(boutons, "↻  Nouvelle grille", nouvelle_grille, STAT_BG, TEXTE).pack(side="left", expand=True, fill="x", padx=(4, 0))

titre_section(droite, "Résultats")
stats = tk.Frame(droite, bg=CARTE)
stats.pack(fill="x")
valeurs = []
for k, titre in enumerate(("Temps de calcul", "Déplacements", "Cases explorées")):
    carte = tk.Frame(stats, bg=STAT_BG, padx=10, pady=4)
    tk.Label(carte, text=titre, bg=STAT_BG, fg=TEXTE2, font=POLICE_PETIT).pack(anchor="w")
    valeur = tk.Label(carte, text="—", bg=STAT_BG, fg=TEXTE, font=POLICE_VAL)
    valeur.pack(anchor="w")
    carte.grid(row=0, column=k, padx=(0 if k == 0 else 4, 0), sticky="nsew")
    stats.columnconfigure(k, weight=1)
    valeurs.append(valeur)
v_temps, v_long, v_expl = valeurs
verdict = tk.Label(droite, text="", bg=CARTE, fg=TEXTE2, font=POLICE_B)
verdict.pack(anchor="w", pady=(6, 0))

titre_section(droite, "Cerveau du robot")
cerveau = tk.Frame(droite, bg=STAT_BG, padx=12, pady=6)
cerveau.pack(fill="x")
c_dens = tk.Canvas(cerveau, width=LARG, height=48, bg=STAT_BG, highlightthickness=0)
c_dens.pack(anchor="w")
c_temps = tk.Canvas(cerveau, width=LARG, height=34, bg=STAT_BG, highlightthickness=0)
c_temps.pack(anchor="w")
v_mem = tk.Label(cerveau, text="", bg=STAT_BG, fg=TEXTE, font=POLICE_B)
v_mem.pack(anchor="w")

etat = tk.Label(droite, text=dernier_message, bg=CARTE, fg=TEXTE2, font=POLICE, wraplength=290, justify="left")
etat.pack(anchor="w", pady=(6, 4))
Bouton(droite, "⏱  Test de performance", test_performance, STAT_BG, TEXTE).pack(fill="x", side="bottom")

dessiner()
maj_stats()
if __name__ == "__main__":
    fenetre.mainloop()
