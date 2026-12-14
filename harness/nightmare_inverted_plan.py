"""Plano Nightmare para o castelo invertido (Python 3.13, só stdlib).

Amostra de posições observadas no Ultimate 1.5 e candidatos com animações
disponíveis. A lista inclui apenas as salas consideradas para o plano.
Cada troca muda apenas o id do inimigo de um slot existente: mesma posição,
mesmo tipoLocal, sem combinar bancos. Variante 0 = manter o original.
"""

# area stage sala larguraTelas alturaTelas x y tipoLocal slot param inimigo nome
SURVEY = """\
RARE 42 4 5 1 704 136 22 80 0 386 Minotaur
RARE 42 4 5 1 880 136 22 82 0 386 Minotaur
RARE 42 4 5 1 1056 136 22 84 0 386 Minotaur
RARE 42 6 5 1 192 149 26 80 0 389 Werewolf • inv.
RARE 42 6 5 1 320 149 26 82 0 389 Werewolf • inv.
RARE 42 6 5 1 480 149 26 84 0 389 Werewolf • inv.
RARE 42 6 5 1 544 149 26 86 0 389 Werewolf • inv.
RARE 42 6 5 1 640 149 26 88 0 389 Werewolf • inv.
RARE 42 8 2 1 256 152 22 82 0 386 Minotaur
RARE 42 8 2 1 336 152 22 84 0 386 Minotaur
RARE 42 8 2 1 368 165 26 86 0 389 Werewolf • inv.
RARE 42 8 2 1 269 165 26 88 0 389 Werewolf • inv.
RCAT 35 12 3 1 384 128 34 80 0 217 Frozen Half
RCAT 35 12 3 1 128 189 50 96 0 75 Skeleton
RCAT 35 12 3 1 256 197 50 100 0 75 Skeleton
RCAT 35 12 3 1 384 189 50 104 0 75 Skeleton
RCAT 35 18 3 1 528 112 40 80 0 229 Salome
RCAT 35 18 3 1 416 112 40 84 0 229 Salome
RCAT 35 18 3 1 128 112 40 88 0 229 Salome
RCAT 35 23 3 2 352 272 40 80 0 229 Salome
RCAT 35 23 3 2 416 272 34 96 0 217 Frozen Half
RCHI 37 7 3 1 248 175 34 80 1 157 Thornweed
RCHI 37 7 3 1 304 159 34 85 0 157 Thornweed
RCHI 37 7 3 1 192 159 34 86 0 157 Thornweed
RCHI 37 7 3 1 544 191 34 88 0 157 Thornweed
RCHI 37 7 3 1 592 207 34 89 0 157 Thornweed
RCHI 37 7 3 1 624 207 34 90 0 157 Thornweed
RCHI 37 7 3 1 656 207 34 91 0 157 Thornweed
RCHI 37 8 1 4 180 799 34 80 0 157 Thornweed
RCHI 37 8 1 4 96 687 34 81 0 157 Thornweed
RCHI 37 8 1 4 184 303 34 83 0 157 Thornweed
RCHI 37 8 1 4 112 271 34 84 0 157 Thornweed
RCHI 37 8 1 4 176 559 34 85 0 157 Thornweed
RCHI 37 8 1 4 128 671 34 86 0 157 Thornweed
RCHI 37 8 1 4 136 911 34 87 0 157 Thornweed
RDAI 38 2 5 1 832 152 50 80 0 37 Black Panther
RDAI 38 2 5 1 624 152 50 81 0 37 Black Panther
RDAI 38 2 5 1 496 152 50 82 0 37 Black Panther
RDAI 38 2 5 1 304 152 50 83 0 37 Black Panther
RDAI 38 2 5 1 864 152 51 89 1 285 Balloon Pod
RDAI 38 2 5 1 656 152 51 90 1 285 Balloon Pod
RDAI 38 2 5 1 320 152 51 91 1 285 Balloon Pod
RDAI 38 3 3 1 448 152 50 80 0 37 Black Panther
RDAI 38 3 3 1 176 152 50 81 0 37 Black Panther
RDAI 38 3 3 1 256 152 51 88 1 285 Balloon Pod
RDAI 38 5 3 1 320 152 50 80 0 37 Black Panther
RDAI 38 5 3 1 224 152 51 88 1 285 Balloon Pod
RDAI 38 5 3 1 480 152 51 89 1 285 Balloon Pod
RLIB 34 0 5 4 288 654 31 80 0 264 Tin Man
RLIB 34 0 5 4 533 798 31 84 0 264 Tin Man
RLIB 34 0 5 4 640 942 31 88 0 264 Tin Man
RLIB 34 0 5 4 464 658 28 104 0 262 Lion
RLIB 34 0 5 4 352 640 36 118 0 322 Scarecrow
RLIB 34 0 5 4 544 784 36 123 0 322 Scarecrow
RLIB 34 0 5 4 176 920 36 128 0 322 Scarecrow
RLIB 34 6 2 1 192 144 36 80 0 322 Scarecrow
RLIB 34 6 2 1 128 160 39 100 0 323 Schmoo
RLIB 34 12 3 1 288 178 28 80 0 262 Lion
RLIB 34 12 3 1 576 178 28 82 0 262 Lion
RLIB 34 12 3 1 384 160 39 88 0 323 Schmoo
RLIB 34 12 3 1 576 64 39 89 0 323 Schmoo
RNO0 32 0 6 3 976 684 46 112 0 126 Nova Skeleton
RNO0 32 0 6 3 912 684 46 114 0 126 Nova Skeleton
RNO0 32 0 6 3 784 684 46 116 0 126 Nova Skeleton
RNO0 32 0 6 3 688 684 46 118 0 126 Nova Skeleton
RNO0 32 0 6 3 560 684 46 120 0 126 Nova Skeleton
RNO0 32 0 6 3 496 684 46 122 0 126 Nova Skeleton
RNO0 32 0 6 3 496 684 46 124 0 126 Nova Skeleton
RNO0 32 7 3 1 192 188 43 88 1 116 Jack O'Bones
RNO0 32 7 3 1 384 188 43 89 0 116 Jack O'Bones
RNO0 32 7 3 1 256 140 46 90 0 126 Nova Skeleton
RNO0 32 7 3 1 512 140 46 92 0 126 Nova Skeleton
RNO0 32 10 3 1 256 152 33 80 0 396 Guardian
RNO0 32 10 3 1 512 152 33 84 0 396 Guardian
RNO0 32 10 3 1 384 183 53 96 0 188 Gurkha
RNO1 33 4 3 3 384 316 33 88 0 126 Nova Skeleton
RNO1 33 4 3 3 576 316 33 90 0 126 Nova Skeleton
RNO1 33 4 3 3 368 396 33 92 0 126 Nova Skeleton
RNO1 33 4 3 3 608 396 33 94 0 126 Nova Skeleton
RNO1 33 4 3 3 384 572 33 96 0 126 Nova Skeleton
RNO1 33 9 3 1 192 165 25 80 0 211 Paranthropus
RNO1 33 9 3 1 384 165 25 84 0 211 Paranthropus
RNO1 33 9 3 1 544 165 25 88 0 211 Paranthropus
RNO1 33 13 3 9 656 1516 30 96 1 116 Jack O'Bones
RNO1 33 13 3 9 592 1244 30 98 0 116 Jack O'Bones
RNO1 33 13 3 9 592 1244 30 99 0 116 Jack O'Bones
RNO1 33 13 3 9 576 476 30 101 0 116 Jack O'Bones
RNO2 36 4 4 1 704 168 43 88 0 236 Malachi
RNO2 36 4 4 1 288 168 43 96 1 236 Malachi
RNO2 36 4 4 1 816 179 60 104 0 216 Ghost Dancer
RNO2 36 4 4 1 648 179 60 105 0 216 Ghost Dancer
RNO2 36 4 4 1 256 179 60 107 0 216 Ghost Dancer
RNO2 36 7 6 1 448 147 60 80 0 216 Ghost Dancer
RNO2 36 7 6 1 336 195 60 81 0 216 Ghost Dancer
RNO2 36 7 6 1 912 195 60 82 0 216 Ghost Dancer
RNO2 36 7 6 1 1152 195 60 83 0 216 Ghost Dancer
RNO2 36 15 7 1 320 168 39 80 0 233 Ctulhu
RNO2 36 15 7 1 96 185 53 96 0 15 Flying Zombie
RNO2 36 15 7 1 160 185 53 100 0 15 Flying Zombie
RNO2 36 15 7 1 192 185 53 104 0 15 Flying Zombie
RNO2 36 15 7 1 288 185 53 110 0 15 Flying Zombie
RNO2 36 15 7 1 336 185 53 112 0 15 Flying Zombie
RNO2 36 15 7 1 512 185 53 116 0 15 Flying Zombie
RNO2 36 15 7 1 544 185 53 118 0 15 Flying Zombie
RNO2 36 15 7 1 640 185 53 124 0 15 Flying Zombie
RNO3 39 5 4 1 128 188 36 72 0 116 Jack O'Bones
RNO3 39 5 4 1 256 188 36 73 1 116 Jack O'Bones
RNO3 39 5 4 1 512 188 36 74 0 116 Jack O'Bones
RNO3 39 5 4 1 640 188 36 75 1 116 Jack O'Bones
RNO3 39 5 4 1 288 188 39 76 0 126 Nova Skeleton
RNO3 39 5 4 1 384 188 39 78 0 126 Nova Skeleton
RNO3 39 5 4 1 576 188 39 80 0 126 Nova Skeleton
RNO3 39 5 4 1 704 188 39 84 0 126 Nova Skeleton
RNO3 39 5 4 1 384 207 52 88 0 392 Blue Venus Weed
RNO3 39 5 4 1 640 207 52 112 0 392 Blue Venus Weed
RNO3 39 9 6 1 384 193 78 80 0 104 Dodo Bird
RNO3 39 9 6 1 240 188 36 96 0 116 Jack O'Bones
RNO3 39 9 6 1 336 188 36 97 1 116 Jack O'Bones
RNO3 39 9 6 1 448 188 36 98 0 116 Jack O'Bones
RNO3 39 9 6 1 512 128 48 108 0 144 Dragon Rider
RNO3 39 15 2 3 272 700 36 96 1 116 Jack O'Bones
RNO3 39 15 2 3 384 572 36 97 0 116 Jack O'Bones
RNO3 39 15 2 3 304 316 36 98 0 116 Jack O'Bones
RNO3 39 15 2 3 192 316 39 100 0 126 Nova Skeleton
RNO4 41 9 2 1 190 188 83 88 0 116 Jack O'Bones
RNO4 41 9 2 1 328 188 83 89 0 116 Jack O'Bones
RNO4 41 9 2 1 245 140 86 96 0 126 Nova Skeleton
RNO4 41 11 3 1 120 188 83 88 1 116 Jack O'Bones
RNO4 41 11 3 1 376 188 83 89 1 116 Jack O'Bones
RNO4 41 11 3 1 632 188 83 90 1 116 Jack O'Bones
RNO4 41 11 3 1 255 140 86 96 0 126 Nova Skeleton
RNO4 41 11 3 1 512 140 86 98 0 126 Nova Skeleton
RNO4 41 23 13 2 3161 463 67 80 0 392 Blue Venus Weed
RNO4 41 23 13 2 240 406 64 126 0 153 Cave Troll
RNZ0 44 10 3 1 256 168 27 80 0 233 Ctulhu
RNZ0 44 10 3 1 632 126 27 84 1 233 Ctulhu
RNZ0 44 10 3 1 232 176 35 92 0 23 Lesser Demon
RNZ0 44 10 3 1 568 176 35 96 0 23 Lesser Demon
RNZ0 44 18 3 2 512 168 27 80 0 233 Ctulhu
RNZ0 44 18 3 2 392 176 35 84 0 23 Lesser Demon
RNZ0 44 18 3 2 568 176 35 86 0 23 Lesser Demon
RNZ0 44 18 3 2 544 422 31 92 0 79 Fire Demon
RNZ0 44 18 3 2 440 432 35 104 0 23 Lesser Demon
RNZ0 44 18 3 2 552 432 35 108 0 23 Lesser Demon
RNZ0 44 22 1 7 128 135 50 80 0 284 Imp
RNZ0 44 22 1 7 122 273 50 81 0 284 Imp
RNZ0 44 22 1 7 120 783 50 84 0 284 Imp
RNZ0 44 22 1 7 128 903 50 85 0 284 Imp
RNZ0 44 22 1 7 124 1011 50 86 0 284 Imp
RNZ0 44 22 1 7 119 1520 50 89 0 284 Imp
RNZ0 44 22 1 7 128 1670 50 90 0 284 Imp
RNZ1 45 0 1 1 128 120 46 80 0 273 Darkwing Bat
RNZ1 45 3 7 2 768 219 65 100 0 165 Bomb Knight
RNZ1 45 3 7 2 768 219 71 101 0 165 Bomb Knight
RNZ1 45 4 5 2 640 232 54 80 0 271 Cloaked Knight
RNZ1 45 4 5 2 640 232 55 81 0 271 Cloaked Knight
"""

# candidatos.tsv, grupo encounters: id -> (nome, hp, atk)
ENCOUNTERS = {
    6: ("Axe Knight • azul", 42, 10), 14: ("Flying Zombie", 190, 37),
    23: ("Lesser Demon", 400, 20), 31: ("Gorgon", 240, 35),
    37: ("Black Panther", 35, 45), 38: ("Dark Octopus", 280, 45),
    41: ("Flea Armor", 18, 17), 61: ("Wereskeleton", 33, 20),
    71: ("Hellfire Beast", 380, 17), 77: ("Discus Lord", 450, 29),
    79: ("Fire Demon", 320, 45), 97: ("Plate Lord", 90, 18),
    102: ("Bone Musket", 24, 12), 116: ("Jack O'Bones", 20, 40),
    122: ("Blade Master", 65, 20), 124: ("Blade Soldier", 16, 15),
    126: ("Nova Skeleton", 20, 20), 131: ("Lossoth", 99, 18),
    133: ("Valhalla Knight", 161, 16), 136: ("Spectral Sword • 15", 100, 25),
    138: ("Spectral Sword • 36", 540, 55), 146: ("Dhuron", 32, 7),
    153: ("Cave Troll", 88, 35), 165: ("Bomb Knight", 46, 37),
    167: ("Rock Knight", 160, 50), 183: ("Bone Pillar", 64, 12),
    186: ("Hammer", 250, 20), 188: ("Gurkha", 420, 24), 190: ("Blade", 380, 24),
    195: ("Sniper of Goth", 50, 40), 203: ("Minotaurus", 300, 20),
    206: ("Werewolf", 260, 20), 211: ("Paranthropus", 100, 24),
    217: ("Frozen Half", 118, 35), 221: ("Salem Witch", 180, 20),
    224: ("Azaghal", 330, 80), 225: ("Gremlin", 100, 20),
    227: ("Hunting Girl", 88, 18), 228: ("Vandal Sword", 120, 30),
    229: ("Salome", 210, 50), 233: ("Ctulhu", 200, 24), 239: ("Harpy", 26, 18),
    243: ("Slogra", 200, 6), 254: ("Gaibon", 200, 7), 261: ("Skull Lord", 80, 25),
    262: ("Lion", 150, 37), 264: ("Tin Man", 48, 32), 271: ("Cloaked Knight", 65, 20),
    280: ("Karasuman", 500, 20), 322: ("Scarecrow", 120, 40), 323: ("Schmoo", 50, 40),
    328: ("Fake Trevor", 1200, 38), 337: ("Fake Sypha", 1000, 9),
    350: ("Killer Fish", 120, 50), 366: ("Medusa", 1100, 35),
    370: ("The Creature", 1100, 30), 386: ("Minotaur", 320, 45),
    389: ("Werewolf • inv.", 280, 40), 392: ("Blue Venus Weed", 100, 35),
    396: ("Guardian", 500, 50),
}

# candidatos.tsv, grupo waves: id -> (nome, hp, atk)
WAVES = {
    203: ("Minotaurus", 300, 20), 206: ("Werewolf", 260, 20), 243: ("Slogra", 200, 6),
    253: ("Doppelgänger 10", 120, 7), 254: ("Gaibon", 200, 7),
    273: ("Darkwing Bat", 600, 35), 280: ("Karasuman", 500, 20),
    328: ("Fake Trevor", 1200, 38), 334: ("Fake Grant", 800, 38),
    337: ("Fake Sypha", 1000, 9), 342: ("Succubus", 666, 25),
    372: ("Doppelgänger 40", 777, 35),
}

BOSS_IDS = set(WAVES) | {23, 198, 267, 324, 351, 356, 361, 366, 370, 379}
COMMON_BOSSES = {23, 243, 254, 280}          # comuns neste castelo
AIR = {23, 79, 138, 216, 217, 221, 229, 233, 236, 284}  # voadores/flutuantes
CHILD_RISK = {(45, 3), (45, 4)}             # RNZ1 só tem alvos com filho no mesmo ponto

# (stage, sala): (slot, tipoLocal, inimigo, x, y, (solo, dupla, trio), razão)
SWAPS = {
    (42, 4): (80, 22, 386, 704, 136, (0, 396, 224), "Minotaur de chão; dupla Guardian, trio Azaghal: mesmo porte terrestre, ameaça crescente."),
    (42, 6): (80, 26, 389, 192, 149, (386, 396, 224), "Lobisomem na ponta esquerda vira Minotaur já no solo; escala para Guardian/Azaghal."),
    (42, 8): (88, 26, 389, 269, 165, (0, 386, 396), "Sala curta: solo mantém; dupla/trio trocam por brutos terrestres da própria arena."),
    (35, 12): (96, 50, 75, 128, 189, (61, 122, 97), "Skeleton fraco na entrada vira linha esqueleto: Wereskeleton, Blade Master, Plate Lord."),
    (35, 18): (80, 40, 229, 528, 112, (0, 79, 138), "Salome flutuante; dupla Fire Demon, trio Spectral Sword 36, todos aéreos."),
    (35, 23): (96, 34, 217, 416, 272, (0, 229, 79), "Frozen Half ao lado de Salome; dupla repete Salome, trio Fire Demon."),
    (37, 7): (85, 34, 157, 304, 159, (0, 183, 392), "Thornweed estático; substitutos também fixos (Bone Pillar, Blue Venus Weed)."),
    (37, 8): (80, 34, 157, 180, 799, (183, 392, 392), "Poço vertical: obstáculo fixo continua fixo, sem bloquear a subida."),
    (38, 2): (80, 50, 37, 832, 152, (0, 262, 389), "Black Panther rápida; Lion e Werewolf inv. mantêm a investida terrestre."),
    (38, 3): (80, 50, 37, 448, 152, (322, 262, 389), "Sala pequena: até o solo ganha Scarecrow; escala Lion e Werewolf inv."),
    (38, 5): (80, 50, 37, 320, 152, (0, 133, 262), "Panther entre Balloon Pods; Valhalla Knight e Lion só em equipe."),
    (34, 0): (80, 31, 264, 288, 654, (0, 322, 262), "Tin Man vira Scarecrow/Lion, fauna já presente na sala."),
    (34, 6): (80, 36, 322, 192, 144, (0, 262, 167), "Scarecrow vira Lion na dupla e Rock Knight no trio."),
    (34, 12): (80, 28, 262, 288, 178, (0, 386, 396), "Lion vira Minotaur/Guardian, brutos de chão."),
    (32, 0): (112, 46, 126, 976, 684, (0, 61, 122), "Nova Skeleton isolado (evita o par sobreposto 122/124)."),
    (32, 7): (89, 43, 116, 384, 188, (0, 122, 97), "Jack O'Bones param 0 vira esqueleto armado."),
    (32, 10): (96, 53, 188, 384, 183, (0, 396, 224), "Gurkha entre Guardians; dupla Guardian, trio Azaghal."),
    (33, 4): (88, 33, 126, 384, 316, (0, 61, 133), "Nova Skeleton vira Wereskeleton e Valhalla Knight."),
    (33, 9): (80, 25, 211, 192, 165, (0, 153, 386), "Paranthropus vira Cave Troll e Minotaur, brutos de chão."),
    (33, 13): (101, 30, 116, 576, 476, (0, 122, 97), "Jack isolado (evita o par 98/99 sobreposto)."),
    (36, 4): (88, 43, 236, 704, 168, (221, 229, 79), "Malachi flutuante; bruxas e Fire Demon, todos aéreos."),
    (36, 7): (80, 60, 216, 448, 147, (0, 221, 229), "Ghost Dancer vira Salem Witch/Salome, flutuantes."),
    (36, 15): (80, 39, 233, 320, 168, (0, 23, 79), "Ctulhu vira Lesser Demon e Fire Demon, demônios aéreos."),
    (39, 5): (76, 39, 126, 288, 188, (61, 122, 97), "Nova Skeleton no corredor longo; linha esqueleto completa."),
    (39, 9): (96, 36, 116, 240, 188, (0, 122, 133), "Jack O'Bones vira Blade Master e Valhalla Knight."),
    (39, 15): (100, 39, 126, 192, 316, (0, 61, 131), "Nova Skeleton vira Wereskeleton e Lossoth."),
    (41, 9): (88, 83, 116, 190, 188, (0, 122, 97), "Jack O'Bones vira Blade Master/Plate Lord."),
    (41, 11): (96, 86, 126, 255, 140, (0, 61, 131), "Nova Skeleton vira Wereskeleton/Lossoth."),
    (41, 23): (126, 64, 153, 240, 406, (0, 186, 188), "Cave Troll vira Hammer e Gurkha, soldados de chão."),
    (44, 10): (92, 35, 23, 232, 176, (0, 0, 79), "Lesser Demon já é forte; só o trio ganha Fire Demon."),
    (44, 18): (104, 35, 23, 440, 432, (0, 79, 138), "Lesser Demon inferior; Fire Demon e Spectral Sword 36."),
    (44, 22): (80, 50, 284, 128, 135, (0, 221, 229), "Imp no topo do poço; bruxas flutuantes, passagem livre."),
    (45, 3): (100, 65, 165, 768, 219, (0, 133, 167), "Só há alvo com filho (slot 101): conferir no emulador se o filho some."),
    (45, 4): (80, 54, 271, 640, 232, (0, 133, 167), "Cloaked Knight tem filho (slot 81): conferir no emulador."),
}

# nome: (chefeExtra2, chefeExtra3, como escalonar)
BATTLES = {
    "The Creature": (206, 203, "Werewolf (2P) e Minotaurus (3P) entram pelas bordas após a intro; porta depende só da morte de The Creature; extras somem com ela."),
    "Darkwing Bat": (254, 280, "Gaibon e Karasuman voam no alto da arena; não ocupam a saída; despawn quando o morcego cai."),
    "Akmodan II": (243, 206, "Slogra e Werewolf entram atrás do jogador, longe da porta; vitória pelo flag da múmia."),
    "Medusa": (342, 254, "Succubus e Gaibon só aéreos para não bloquear o chão estreito; despawn ao morrer Medusa."),
    "Death": (243, 254, "Slogra e Gaibon só na 1ª forma; removidos ao transformar para não quebrar a fase 2."),
    "Doppelgänger40": (342, 206, "Succubus e Werewolf entram após a 1ª troca de equipamento; saída pelo flag do Doppelgänger."),
    "Fake Trio": (253, 342, "Doppelgänger 10 e Succubus surgem depois que o primeiro falso morre; porta pelo flag do trio."),
    "Beelzebub": (273, 280, "Darkwing Bat e Karasuman no ar, fora do alcance dos ganchos; extras saem quando Beelzebub cai."),
    "Galamoth": (203, 372, "Minotaurus e Doppelgänger 40 do lado oposto ao raio; despawn ao morrer Galamoth."),
    "Shaft": (328, 337, "Fake Trevor e Fake Sypha só na fase das esferas; removidos ao Shaft ficar vulnerável."),
    "Dracula": (372, 334, "Doppelgänger 40 e Fake Grant só na 1ª forma; somem na transição para não travar a 2ª."),
}
BATTLE_NATIVE = {"Darkwing Bat": {273}, "Doppelgänger40": {253, 372}, "Fake Trio": {328, 334, 337}}


def survey_rows():
    """Linhas do levantamento: (area, stage, sala, w, h, x, y, tipo, slot, param, id, nome)."""
    rows = []
    for line in SURVEY.splitlines():
        p = line.split(" ", 11)
        rows.append((p[0], *map(int, p[1:11]), p[11]))
    return rows


def rooms():
    """(stage, sala) -> (area, largura, altura, [linhas])."""
    out = {}
    for r in survey_rows():
        out.setdefault((r[1], r[2]), (r[0], r[3], r[4], []))[3].append(r)
    return out


def native_boss_rooms():
    return {k for k, v in rooms().items()
            if any(r[10] in BOSS_IDS - COMMON_BOSSES for r in v[3])}


def scale(hp, atk, players, boss=False):
    """HP comum 1/2/3, chefe 1/3/6; ATK 1/1.5/2 arredondado para cima."""
    hp_mult = (1, 3, 6) if boss else (1, 2, 3)
    return hp * hp_mult[players - 1], (atk * (players + 1) + 1) // 2


def threat(enemy):
    s = ENCOUNTERS.get(enemy)
    return s[1] * s[2] if s else None


def enemy_for(room, players):
    slot, tipo, orig, x, y, variants, _ = SWAPS[room]
    return variants[players - 1] or orig


def battle_extras(name, players):
    """Extras escalados como chefe para o tamanho da equipe."""
    ids = BATTLES[name][:players - 1]
    return [(i, *scale(WAVES[i][1], WAVES[i][2], players, boss=True)) for i in ids]
