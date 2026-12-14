"""Nightmare V5. Each party lists (enemy definition, boss flag) in entrance order.

Source: approved Nightmare-v5.html, original stats. Room numbers are decimal.
"""

UNITS = {
    'Axe Knight • azul': (6, 42, 10),
    'Sword Lord': (9, 61, 12),
    'Skelerang': (11, 18, 12),
    'Bloody Zombie': (13, 24, 10),
    'Flying Zombie': (14, 190, 37),
    'Diplocephalus': (16, 80, 6),
    'Owl Knight': (20, 180, 17),
    'Owl': (22, 26, 20),
    'Lesser Demon': (23, 400, 20),
    'Merman • comum': (27, 10, 13),
    'Merman • fogo': (29, 10, 14),
    'Gorgon': (31, 240, 35),
    'Armor Lord': (34, 84, 18),
    'Black Panther': (37, 35, 45),
    'Dark Octopus': (38, 280, 45),
    'Flea Man': (40, 11, 9),
    'Flea Armor': (41, 18, 17),
    'Bone Ark': (45, 250, 20),
    'Flea Rider': (48, 17, 18),
    'Marionette': (49, 20, 8),
    'Olrox I': (50, 666, 20),
    'Olrox II': (56, 800, 15),
    'Wereskeleton': (61, 33, 20),
    'Bat': (64, 1, 16),
    'Large Slime': (65, 64, 32),
    'Slime': (66, 32, 16),
    'Phantom Skull': (67, 15, 14),
    'Flail Guard': (68, 36, 14),
    'Blood Skeleton': (70, 9, 8),
    'Hellfire Beast': (71, 380, 17),
    'Skeleton': (75, 9, 2),
    'Discus Lord': (77, 450, 29),
    'Fire Demon': (79, 320, 45),
    'Spittle Bone': (81, 18, 7),
    'Skeleton Ape': (83, 10, 10),
    'Stone Rose': (85, 60, 12),
    'Ectoplasm': (88, 18, 6),
    'Spear Guard': (93, 20, 12),
    'Plate Lord': (97, 90, 18),
    'Frozen Shade': (99, 16, 16),
    'Bone Musket': (102, 24, 12),
    'Bone Scimitar': (105, 18, 5),
    'Toad': (106, 10, 14),
    'Frog': (107, 2, 13),
    'Bone Archer': (108, 10, 12),
    'Zombie': (110, 1, 14),
    'Grave Keeper': (111, 123, 20),
    'Blue Raven': (114, 15, 10),
    'Black Crow': (115, 15, 10),
    "Jack O'Bones": (116, 20, 40),
    'Bone Halberd': (118, 30, 12),
    'Blade Master': (122, 65, 20),
    'Blade Soldier': (124, 16, 15),
    'Nova Skeleton': (126, 20, 20),
    'Winged Guard': (128, 15, 12),
    'Spectral Sword • 13': (129, 90, 25),
    'Lossoth': (131, 99, 18),
    'Valhalla Knight': (133, 161, 16),
    'Spectral Sword • 15': (136, 100, 25),
    'Spectral Sword • 36': (138, 540, 55),
    'Dhuron': (146, 32, 7),
    'Fire Warg': (148, 200, 41),
    'Cave Troll': (153, 88, 35),
    'Ghost': (156, 11, 5),
    'Thornweed': (157, 12, 10),
    'Corpseweed': (158, 18, 20),
    'Venus Weed': (161, 100, 20),
    'Bomb Knight': (165, 46, 37),
    'Rock Knight': (167, 160, 50),
    'Drácula I': (169, 600, 4),
    'Drácula II': (172, 1200, 8),
    'Warg': (175, 32, 20),
    'Slinger': (178, 12, 5),
    'Corner Guard': (180, 48, 13),
    'Bone Pillar': (183, 64, 12),
    'Hammer': (186, 250, 20),
    'Gurkha': (188, 420, 24),
    'Blade': (190, 380, 24),
    'Ouija Table': (193, 20, 4),
    'Sniper of Goth': (195, 50, 40),
    'Minotaurus': (203, 300, 20),
    'Werewolf': (206, 260, 20),
    'Paranthropus': (211, 100, 24),
    'Mudman': (214, 15, 20),
    'Frozen Half': (217, 118, 35),
    'Salem Witch': (221, 180, 20),
    'Azaghal': (224, 330, 80),
    'Gremlin': (225, 100, 20),
    'Hunting Girl': (227, 88, 18),
    'Vandal Sword': (228, 120, 30),
    'Salome': (229, 210, 50),
    'Ctulhu': (233, 200, 24),
    'Harpy': (239, 26, 18),
    'Slogra': (243, 200, 6),
    'Axe Knight • leve': (246, 32, 6),
    'Spellbook': (247, 26, 7),
    'Magic Tome': (251, 22, 12),
    'Doppelgänger 10': (253, 120, 7),
    'Gaibon': (254, 200, 7),
    'Skull Lord': (261, 80, 25),
    'Lion': (262, 150, 37),
    'Tin Man': (264, 48, 32),
    'Cloaked Knight': (271, 65, 20),
    'Darkwing Bat': (273, 600, 35),
    'Fishhead': (277, 70, 15),
    'Karasuman': (280, 500, 20),
    'Imp': (284, 43, 10),
    'Scylla': (287, 200, 16),
    'Scylla Wyrm': (294, 130, 14),
    'Granfaloon': (295, 400, 30),
    'Hippogryph': (300, 800, 18),
    'Medusa Head • I': (303, 12, 12),
    'Medusa Head • II': (304, 12, 7),
    'Richter': (307, 400, 25),
    'Scarecrow': (322, 120, 40),
    'Schmoo': (323, 50, 40),
    'Fake Trevor': (328, 1200, 38),
    'Fake Grant': (334, 800, 38),
    'Fake Sypha': (337, 1000, 9),
    'Succubus': (342, 666, 25),
    'Killer Fish': (350, 120, 50),
    'Cerberos': (363, 800, 20),
    'Medusa': (366, 1100, 35),
    'The Creature': (370, 1100, 30),
    'Doppelgänger 40': (372, 777, 35),
    'Minotaur': (386, 320, 45),
    'Werewolf • inv.': (389, 280, 40),
    'Blue Venus Weed': (392, 100, 35),
    'Guardian': (396, 500, 50),
}

# Category, location, encounter, parties for one to three players, choreography.
ENCOUNTERS = (
    ('Rota', 'NO3 · 02 · último lobo', 'Warg', [[[175, 0]], [[111, 0]], [[148, 0]]], ['', 'O lutador do Coliseu pune quem ataca junto. Deixe o primeiro lobo ensinar a esquiva.', 'O fogo obriga a saltar. Mantenha o primeiro Warg para comparar e deixe o corredor de fuga livre.']),
    ('Rota', 'NO3 · Manter', 'Zombie', [[[110, 0]], [[110, 0]], [[110, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO3 · Manter', 'Merman • comum', [[[27, 0]], [[27, 0]], [[27, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO3 · Manter', 'Merman • fogo', [[[29, 0]], [[29, 0]], [[29, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO3 · 07 · margem seca', 'Bat', [[[64, 0]], [[239, 0]], [[284, 0]]], ['', 'Uma Harpy sobre a margem seca força um a cobrir o alto enquanto o outro avança.', 'Substitua só um morcego. O Imp deve soltar a vítima rápido e não pode empurrá-la para a água.']),
    ('Rota', 'NO3 · 15 · chão plano', 'Bone Scimitar', [[[105, 0]], [[118, 0]], [[116, 0]]], ['', 'A alabarda aumenta o alcance sem antecipar o arremesso do Invertido.', 'Um arremesso em arco ensina o grupo a alternar a linha de frente. Não use logo após a cena da Morte.']),
    ('Rota', 'NZ0 · 20 · patamar', 'Axe Knight • leve', [[[246, 0]], [[6, 0]], [[165, 0]]], ['', 'O cavaleiro da Muralha resiste mais. O segundo jogador pode contornar o escudo.', 'A bomba pune o grupo parado. Não a combine com o feixe na mesma tela.']),
    ('Rota', 'NZ0 · Manter', 'Blood Skeleton', [[[70, 0]], [[70, 0]], [[70, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ0 · Manter', 'Bloody Zombie', [[[13, 0]], [[13, 0]], [[13, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ0 · 19 · piso contínuo', 'Bone Scimitar', [[[105, 0]], [[146, 0]], [[264, 0]]], ['', 'O espadachim da Biblioteca muda o alcance do duelo sem ocupar a passagem inteira.', 'O corpo metálico cria uma frente que segura o grupo. Deixe uma rota por cima e reduza a defesa inicial.']),
    ('Rota', 'NZ0 · 10 · corredor', 'Skeleton', [[[75, 0]], [[102, 0]], [[126, 0]]], ['', 'O mosquete obriga a dupla a alternar avanço e cobertura. Um tiro por vez.', 'Troque um esqueleto ao fundo. O feixe deve ser visível antes de disparar e acabar antes da travessia.']),
    ('Rota', 'NZ0 · Manter', 'Spittle Bone', [[[81, 0]], [[81, 0]], [[81, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · Manter', 'Axe Knight • leve', [[[246, 0]], [[246, 0]], [[246, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · Manter', 'Ctulhu', [[[233, 0]], [[233, 0]], [[233, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · 08 · último exemplar', 'Diplocephalus', [[[16, 0]], [[211, 0]], [[31, 0]]], ['', 'Um salto longo ocupa o corredor. Deixe espaço atrás do gigante para o segundo jogador.', 'O Gorgon ocupa o chão como o original. Reserve espaço para o grupo passar por cima.']),
    ('Rota', 'NO0 · Manter', 'Flea Man', [[[40, 0]], [[40, 0]], [[40, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · Manter', 'Ghost', [[[156, 0]], [[156, 0]], [[156, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · 02 · trecho amplo', 'Marionette', [[[49, 0]], [[124, 0]], [[322, 0]]], ['', 'A aproximação rápida do soldado surpreende a dupla. Use apenas no patamar largo.', 'A silhueta continua estranha, mas muda o alcance. Use só um por tela.']),
    ('Rota', 'NO0 · Manter', 'Ouija Table', [[[193, 0]], [[193, 0]], [[193, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · Manter', 'Plate Lord', [[[97, 0]], [[97, 0]], [[97, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · Manter', 'Skelerang', [[[11, 0]], [[11, 0]], [[11, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · Manter', 'Skeleton', [[[75, 0]], [[75, 0]], [[75, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO0 · 07 · fundo do corredor', 'Slinger', [[[178, 0]], [[11, 0]], [[116, 0]]], ['', 'O bumerangue ameaça a retaguarda na volta. Preserve um espaço para abaixar.', 'O arco do osso alcança a retaguarda. Deixe o Skeleton da frente como alvo simples.']),
    ('Rota', 'NO0 · Manter', 'Stone Rose', [[[85, 0]], [[85, 0]], [[85, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO1 · 04 · desvio opcional', 'Armor Lord', [[[34, 0]], [[133, 0]], [[386, 0]]], ['', 'A investida pede que os dois se afastem. Desativar a troca se houver petrificação simultânea.', 'Um antigo chefe vira guarda. Só em área plana e sem cabeças de Medusa simultâneas.']),
    ('Rota', 'NO1 · 09 · base da torre', 'Axe Knight • azul', [[[6, 0]], [[97, 0]], [[167, 0]]], ['', 'O disco cobre uma distância maior. Permitir que o segundo jogador se aproxime por trás.', 'A pedra exige recuar ou saltar. Se o teto for baixo, manter o cavaleiro azul.']),
    ('Rota', 'NO1 · 13 · piso com recuo', 'Bone Archer', [[[108, 0]], [[102, 0]], [[195, 0]]], ['', 'O tiro horizontal troca o arco por uma linha de fogo. Exigir um patamar de recuo.', 'O disparo vem da altura do arqueiro. Nunca apontar para o elevador.']),
    ('Rota', 'NO1 · Manter', 'Bone Musket', [[[102, 0]], [[102, 0]], [[102, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO1 · Manter', 'Medusa Head • I', [[[303, 0]], [[303, 0]], [[303, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO1 · Manter', 'Medusa Head • II', [[[304, 0]], [[304, 0]], [[304, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO1 · Manter', 'Skeleton', [[[75, 0]], [[75, 0]], [[75, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO1 · Manter', 'Skeleton Ape', [[[83, 0]], [[83, 0]], [[83, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO1 · Manter', 'Spear Guard', [[[93, 0]], [[93, 0]], [[93, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO1 · Manter', 'Sword Lord', [[[9, 0]], [[9, 0]], [[9, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'LIB · Manter', 'Corpseweed', [[[158, 0]], [[158, 0]], [[158, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'LIB · 03 · na ida', 'Dhuron', [[[146, 0]], [[122, 0]], [[264, 0]]], ['', 'Na ida, o duelista pune ataques frontais seguidos. Deixe a outra armadura como está.', 'Um Tin Man no lugar de um espadachim. Aumente a pressão frontal sem dobrar a defesa.']),
    ('Rota', 'LIB · Manter', 'Ectoplasm', [[[88, 0]], [[88, 0]], [[88, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'LIB · 03 · na volta', 'Flea Armor', [[[41, 0]], [[227, 0]], [[262, 0]]], ['', 'Na volta, a espada invisível exige que a dupla observe o ataque. Restaurar o Dhuron da ida.', 'Um Lion ocupa o lugar de uma armadura isolada. Use apenas onde houver chão para sua passada. Na volta, o Dhuron original fica no lugar do Tin Man.']),
    ('Rota', 'LIB · Manter', 'Flea Man', [[[40, 0]], [[40, 0]], [[40, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'LIB · 09 · na volta', 'Magic Tome', [[[251, 0]], [[225, 0]], [[323, 0]]], ['', 'O voo evita que os dois acertem sempre na mesma altura. Manter a rota da loja livre.', 'Uma investida móvel substitui um livro. Remova a chance de obter Crissaegrim tão cedo.']),
    ('Rota', 'LIB · Manter', 'Mudman', [[[214, 0]], [[214, 0]], [[214, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'LIB · Manter', 'Spellbook', [[[247, 0]], [[247, 0]], [[247, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'LIB · Manter', 'Thornweed', [[[157, 0]], [[157, 0]], [[157, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'DAI · Manter', 'Bat', [[[64, 0]], [[64, 0]], [[64, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'DAI · 14 · varanda', 'Black Crow', [[[115, 0]], [[128, 0]], [[284, 0]]], ['', 'Trocar só um corvo por um guarda alado independente. Sem gerador adicional.', 'Troque só um corvo. O Imp incomoda quem fica atrás sem exigir dano alto.']),
    ('Rota', 'DAI · Manter', 'Bone Halberd', [[[118, 0]], [[118, 0]], [[118, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'DAI · Manter', 'Bone Pillar', [[[183, 0]], [[183, 0]], [[183, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'DAI · Manter', 'Blue Raven', [[[114, 0]], [[114, 0]], [[114, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'DAI · 11 · extremidade', 'Corner Guard', [[[180, 0]], [[261, 0]], [[195, 0]]], ['', 'Um crânio flutuante cobre o patamar. Evitar tiros vindos de fora da tela.', 'O atirador guarda o patamar. O jogador deve conseguir ver a origem do disparo antes de saltar.']),
    ('Rota', 'DAI · Manter', 'Hunting Girl', [[[227, 0]], [[227, 0]], [[227, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'DAI · Manter', 'Skelerang', [[[11, 0]], [[11, 0]], [[11, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'DAI · 09 · sala da espada', 'Spectral Sword • 15', [[[136, 0]], [[228, 0]], [[138, 0]]], ['', 'A espada da Torre persegue a dupla. Só usar se puder surgir sem o cavaleiro de origem.', 'Antecipe a versão da Anti-Chapel. Limite as armas orbitais e deixe uma abertura entre os giros.']),
    ('Rota', 'DAI · Manter', 'Winged Guard', [[[128, 0]], [[128, 0]], [[128, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · 07 · área larga', 'Armor Lord', [[[34, 0]], [[186, 0]], [[386, 0]]], ['', 'O martelo obriga a sair da frente. O outro jogador pode atacar durante a recuperação.', 'O Minotaur ocupa a linha de frente. Remova o atirador mais próximo e não duplique o Owl Knight.']),
    ('Rota', 'ARE · Manter', 'Axe Knight • azul', [[[6, 0]], [[6, 0]], [[6, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · 02 · segundo duelo', 'Blade Master', [[[122, 0]], [[111, 0]], [[389, 0]]], ['', 'Um lutador no lugar do espadachim pune quem tenta repetir o mesmo golpe.', 'O Werewolf do Invertido vira um duelista. Dê uma pausa após o salto para permitir contra-ataque.']),
    ('Rota', 'ARE · Manter', 'Blade Soldier', [[[124, 0]], [[124, 0]], [[124, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · Manter', 'Bone Musket', [[[102, 0]], [[102, 0]], [[102, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · Manter', 'Bone Scimitar', [[[105, 0]], [[105, 0]], [[105, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · Manter', 'Grave Keeper', [[[111, 0]], [[111, 0]], [[111, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · Manter', 'Hunting Girl', [[[227, 0]], [[227, 0]], [[227, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · Manter', 'Owl', [[[22, 0]], [[22, 0]], [[22, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · Manter', 'Owl Knight', [[[20, 0]], [[20, 0]], [[20, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · 11 · baú lateral', 'Paranthropus', [[[211, 0]], [[190, 0]], [[224, 0]]], ['', 'As duas lâminas ameaçam os dois lados. Usar apenas em trecho plano com altura para saltar.', 'A espada flutuante protege um prêmio opcional. Corte o ATQ de 80 e mantenha o Paranthropus em outro ponto.']),
    ('Rota', 'ARE · Manter', 'Plate Lord', [[[97, 0]], [[97, 0]], [[97, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'ARE · Manter', 'Valhalla Knight', [[[133, 0]], [[133, 0]], [[133, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO4 · Manter', 'Bat', [[[64, 0]], [[64, 0]], [[64, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO4 · Manter', 'Bone Archer', [[[108, 0]], [[108, 0]], [[108, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO4 · Manter', 'Fishhead', [[[277, 0]], [[277, 0]], [[277, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO4 · Manter', 'Toad', [[[106, 0]], [[106, 0]], [[106, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO4 · 02 · margem', 'Frozen Shade', [[[99, 0]], [[221, 0]], [[217, 0]]], ['', 'Uma bruxa cobre o alto enquanto a dupla cruza a margem. Impedir maldição na saída.', 'Uma Frozen Half por tela. Evite congelar a saída de um mergulho.']),
    ('Rota', 'NO4 · 25 · água funda', 'Killer Fish', [[[350, 0]], [[350, 0]], [[38, 0]]], ['', 'Exceção aquática. Conservar o peixe com mais vida e uma segunda investida, sem aumentar o dano.', 'O polvo guarda uma recompensa após o jogador poder explorar a água. Preserve a rota do barqueiro.']),
    ('Rota', 'NO4 · Manter', 'Scylla Wyrm', [[[294, 1]], [[294, 1]], [[294, 1]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO4 · Manter', 'Skeleton Ape', [[[83, 0]], [[83, 0]], [[83, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO4 · 03 · margem seca', 'Spear Guard', [[[93, 0]], [[61, 0]], [[153, 0]]], ['', 'O salto ameaça o jogador de trás. Mover a troca para uma margem larga se faltar altura.', 'O salto do Cave Troll ameaça os dois lados. Não combine com um arqueiro fora de visão.']),
    ('Rota', 'NO4 · Manter', 'Frog', [[[107, 0]], [[107, 0]], [[107, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CHI · Manter', 'Corpseweed', [[[158, 0]], [[158, 0]], [[158, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CHI · 11 · fundo da mina', 'Gremlin', [[[225, 0]], [[233, 0]], [[79, 0]]], ['', 'Um demônio do castelo normal alterna fogo e gelo. Só entrar na tela após os dois alcançarem o piso.', 'Um Fire Demon troca o assédio leve por fogo concentrado. O corredor deve ter uma faixa segura.']),
    ('Rota', 'CHI · 03 · salão', 'Salem Witch', [[[221, 0]], [[136, 0]], [[229, 0]]], ['', 'A espada da Capela ocupa o ar. Limitar a órbita para deixar a escada livre.', 'Troque uma bruxa por Salome. Mantenha seus ataques fora da escada que desaba.']),
    ('Rota', 'CHI · Manter', 'Thornweed', [[[157, 0]], [[157, 0]], [[157, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CHI · 04 · canteiro', 'Venus Weed', [[[161, 0]], [[131, 0]], [[392, 0]]], ['', 'O fogo cobre o chão como as raízes. Usar no trecho seco sem bloquear a saída do canteiro.', 'A variante azul mantém o tema. Somente uma planta grande e nenhuma raiz no ponto de chegada.']),
    ('Rota', 'CAT · Manter', 'Blood Skeleton', [[[70, 0]], [[70, 0]], [[70, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · Manter', 'Bone Ark', [[[45, 0]], [[45, 0]], [[45, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · Manter', 'Corpseweed', [[[158, 0]], [[158, 0]], [[158, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · Manter', 'Discus Lord', [[[77, 0]], [[77, 0]], [[77, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · 16 · duelo', 'Grave Keeper', [[[111, 0]], [[186, 0]], [[389, 0]]], ['', 'Um golpe lento, com abertura para o parceiro. Não combinar com o Hellfire Beast.', 'O lobisomem ocupa a função de lutador rápido. Não ativar junto do Hellfire Beast.']),
    ('Rota', 'CAT · 21 · sala seca', 'Gremlin', [[[225, 0]], [[23, 1]], [[23, 1]]], ['', 'Manter o chefe normal já escolhido como patrulha. No máximo um ajudante.', 'O Lesser Demon vira elite opcional. Limite a uma invocação por vez e retire a recompensa de chefe.']),
    ('Rota', 'CAT · Manter', 'Hellfire Beast', [[[71, 0]], [[71, 0]], [[71, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · Manter', 'Large Slime', [[[65, 0]], [[65, 0]], [[65, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · Manter', 'Lossoth', [[[131, 0]], [[131, 0]], [[131, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · Manter', 'Slime', [[[66, 0]], [[66, 0]], [[66, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · Manter', 'Thornweed', [[[157, 0]], [[157, 0]], [[157, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'CAT · 18 · margem do salão', 'Wereskeleton', [[[61, 0]], [[122, 0]], [[116, 0]]], ['', 'O duelo rápido substitui o salto. O chefe da sala vizinha não deve entrar na luta.', 'O arremesso obriga o grupo a quebrar formação. Preserve o Bone Ark e altere só um esqueleto.']),
    ('Rota', 'NO2 · Manter', 'Blade', [[[190, 0]], [[190, 0]], [[190, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO2 · 07 · janela alta', 'Bloody Zombie', [[[13, 0]], [[239, 0]], [[14, 0]]], ['', 'A Harpy vem pelo alto depois de o primeiro jogador avançar. Deixar quem chega depois vê-la.', 'Um Flying Zombie muda o eixo do combate. Não substituir o grupo inteiro.']),
    ('Rota', 'NO2 · Manter', 'Hammer', [[[186, 0]], [[186, 0]], [[186, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO2 · 00 · galeria', 'Skelerang', [[[11, 0]], [[41, 0]], [[126, 0]]], ['', 'A armadura ocupa o patamar e libera o Flea Man. Evitar um segundo salto simultâneo.', 'Um feixe entre as colunas. Se não houver cobertura, preserve o bumerangue.']),
    ('Rota', 'NO2 · Manter', 'Spectral Sword • 13', [[[129, 0]], [[129, 0]], [[129, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NO2 · 08 · duelo opcional', 'Valhalla Knight', [[[133, 0]], [[71, 0]], [[372, 1]]], ['', 'A fera protege o desvio com fogo. Precisa de espaço para passar e não pode fechar a sala.', 'O Doppelgänger 40 vira uma patrulha única. Sem portas, teleporte obrigatório ou bandeira de vitória.']),
    ('Rota', 'NZ1 · 04 · piso largo', 'Cloaked Knight', [[[271, 0]], [[77, 0]], [[224, 0]]], ['', 'A corrente separa a dupla. Manter uma faixa de recuo fora do alcance do disco.', 'Um Azaghal como duelo opcional. Não usar se a própria espada ocupar toda a passagem.']),
    ('Rota', 'NZ1 · 10 · antes da ponte', 'Flail Guard', [[[68, 0]], [[183, 0]], [[165, 0]]], ['', 'Uma coluna de fogo exige alternar os saltos. Posicionar longe da queda da ponte.', 'Uma bomba só em chão firme. Pare o ataque enquanto a ponte desaba.']),
    ('Rota', 'NZ1 · Manter', 'Flea Armor', [[[41, 0]], [[41, 0]], [[41, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ1 · Manter', 'Flea Man', [[[40, 0]], [[40, 0]], [[40, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ1 · 06 · patamar', 'Harpy', [[[239, 0]], [[225, 0]], [[195, 0]]], ['', 'O voo curto substitui a Harpy. Suspender as cabeças petrificantes durante esse ataque.', 'A flecha substitui a pressão da Harpy. Não permitir cabeças petrificantes durante a mira.']),
    ('Rota', 'NZ1 · Manter', 'Medusa Head • I', [[[303, 0]], [[303, 0]], [[303, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ1 · Manter', 'Medusa Head • II', [[[304, 0]], [[304, 0]], [[304, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ1 · Manter', 'Phantom Skull', [[[67, 0]], [[67, 0]], [[67, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ1 · Manter', 'Skull Lord', [[[261, 0]], [[261, 0]], [[261, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ1 · Manter', 'Sword Lord', [[[9, 0]], [[9, 0]], [[9, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NZ1 · Manter', 'Vandal Sword', [[[228, 0]], [[228, 0]], [[228, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'TOP · 02 · no retorno', 'Axe Knight • azul', [[[6, 0]], [[188, 0]], [[396, 0]]], ['', 'Um gigante guarda a subida final. Deixar espaço acima dele para evitar a luta.', 'Um Guardian guarda a aproximação. Reserve altura para passar e não permita obter equipamentos finais.']),
    ('Rota', 'TOP · Alternativa ao Guardian', 'Axe Knight • azul', [[[6, 0]], [[280, 1]], [[280, 1]]], ['', 'Alternativa ao Gurkha. O chefe normal vira sentinela livre sem evento de vitória.', 'Karasuman como sentinela livre em trecho aberto. Escolha uma das duas versões, nunca as duas.']),
    ('Rota', 'TOP · 02 · no retorno', 'Flea Rider', [[[48, 0]], [[227, 0]], [[37, 0]]], ['', 'A espada revela a aproximação. Use em piso contínuo, distante do salto para a relíquia.', 'A pantera exige reação rápida no chão. Não use nas plataformas da relíquia.']),
    ('Rota', 'NP3 · Manter', 'Owl Knight', [[[20, 0]], [[20, 0]], [[20, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NP3 · Manter', 'Owl', [[[22, 0]], [[22, 0]], [[22, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NP3 · Manter', 'Zombie', [[[110, 0]], [[110, 0]], [[110, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NP3 · 02 · no alto', 'Bloody Zombie', [[[13, 0]], [[271, 0]], [[14, 0]]], ['', 'Um cavaleiro rompe a fileira de zumbis. Evitar gerar outro durante a transformação.', 'Um morto-vivo sai da formação e vem pelo ar. Não transforme o gerador inteiro.']),
    ('Rota', 'NP3 · 05 · em vez de Blade', 'Blade', [[[190, 0]], [[77, 0]], [[386, 0]]], ['', 'O disco ameaça a retaguarda. O Gurkha só avança quando a corrente estiver voltando.', 'O Minotaur faz dupla com Gurkha. Se não houver espaço para passar, alterne as entradas.']),
    ('Rota', 'NP3 · Manter', 'Gurkha', [[[188, 0]], [[188, 0]], [[188, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NP3 · Manter', 'Merman • comum', [[[27, 0]], [[27, 0]], [[27, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NP3 · Manter', 'Merman • fogo', [[[29, 0]], [[29, 0]], [[29, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NP3 · Manter', 'Bat', [[[64, 0]], [[64, 0]], [[64, 0]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NP3 · Manter', 'Slogra', [[[243, 1]], [[243, 1]], [[243, 1]]], ['', 'Preservar', 'Preservar']),
    ('Rota', 'NP3 · 11 · encontro eventual', 'Gaibon', [[[254, 1]], [[280, 1]], [[280, 1]]], ['', 'Na revisita, Karasuman acompanha Slogra. Se o teto for baixo, aumentar a vida de Gaibon.', 'Karasuman só entra se houver largura para o mergulho e a retirada ainda funcionar. Se faltar espaço, Gaibon mantém os mesmos HP propostos para o parceiro.']),
    ('Arena', 'Arena', 'Slogra + Gaibon', [[[243, 1], [254, 1]], [[243, 1], [254, 1], [253, 1]], [[243, 1], [254, 1], [253, 1], [206, 1]]], ['A dupla abre a luta. O clone entra na primeira baixa. No trio, o lobo ocupa a próxima vaga e salta após o fim da estocada. Preservar a abertura combinada e liberar a passagem só uma vez.', '', '']),
    ('Arena', 'Arena', 'Doppelgänger 10', [[[253, 1]], [[253, 1], [254, 1]], [[253, 1], [254, 1], [243, 1]]], ['Gaibon aparece aos 75% do clone. No trio, Slogra entra na primeira baixa. Alternar o mergulho e a investida para deixar espaço de esquiva. O clone continua sendo o titular da arena.', '', '']),
    ('Arena', 'Arena', 'Lesser Demon', [[[23, 1]], [[23, 1], [253, 1]], [[23, 1], [253, 1], [280, 1]]], ['O clone entra aos 70% do demônio. No trio, Karasuman assume a primeira vaga. Desativar a convocação de monstros comuns durante toda a luta. Preservar a saída da relíquia mesmo se o demônio cair antes.', '', '']),
    ('Arena', 'Arena', 'Hippogryph', [[[300, 1]], [[300, 1], [254, 1]], [[300, 1], [254, 1], [273, 1]]], ['Gaibon chega no primeiro pouso. No trio, o morcego entra depois de uma baixa. Apenas um chefe pode mergulhar por vez. Se não sobrar chão livre, separar as entradas em ondas.', '', '']),
    ('Arena', 'Arena', 'Minotaurus + Werewolf', [[[203, 1], [206, 1]], [[203, 1], [206, 1], [243, 1]], [[203, 1], [206, 1], [243, 1], [334, 1]]], ['A dupla original inicia. Slogra entra na primeira baixa. No trio, Grant entra na segunda e ataca pelo alto quando o chão está livre. São três chefes na dupla e quatro no trio. Preservar o acesso à névoa.', '', '']),
    ('Arena', 'Arena', 'Scylla Wyrm → Scylla', [[[294, 1], [287, 1]], [[294, 1], [287, 1], [280, 1]], [[294, 1], [287, 1], [280, 1], [254, 1]]], ['A serpente inicia a sequência. Karasuman só entra depois que a água estabiliza na luta de Scylla. Gaibon entra no trio após a primeira baixa dessa fase. Não iniciar reforços durante a fuga nem repetir a subida da água.', '', '']),
    ('Arena', 'Arena', 'Succubus', [[[342, 1]], [[342, 1], [337, 1]], [[342, 1], [337, 1], [372, 1]]], ['Sypha entra após a primeira ilusão. O clone entra na primeira baixa do trio. Os feitiços respeitam o intervalo entre ilusões. Garantir um único retorno do sonho e um único anel de ouro.', '', '']),
    ('Arena', 'Arena', 'Cerberos', [[[363, 1]], [[363, 1], [206, 1]], [[363, 1], [206, 1], [203, 1]]], ['O lobo chega aos 65% de Cerberos. No trio, o touro assume quando um dos dois cair. Só iniciar uma corrida depois do fim do fogo. Se o piso não comportar duas criaturas, usar ondas consecutivas.', '', '']),
    ('Arena', 'Arena', 'Granfaloon', [[[295, 1]], [[295, 1], [254, 1]], [[295, 1], [254, 1], [280, 1]]], ['Gaibon aparece na abertura do núcleo. Karasuman assume a próxima vaga no trio. Não adicionar Gremlins nem ondas de inimigos comuns. HP por reserva independente a confirmar. Nunca multiplicar por membro do corpo.', '', '']),
    ('Arena', 'Arena', 'Olrox', [[[50, 1], [56, 1]], [[50, 1], [56, 1], [342, 1]], [[50, 1], [56, 1], [342, 1], [273, 1]]], ['Succubus entra na forma humana, sem a cena do sonho. No trio, o morcego entra na segunda forma assim que houver uma vaga. Uma transformação. O morcego não interrompe a troca de forma.', '', '']),
    ('Arena', 'Arena', 'Karasuman', [[[280, 1]], [[280, 1], [273, 1]], [[280, 1], [273, 1], [253, 1]]], ['O morcego surge aos 60%. O clone entra no trio depois da primeira baixa e ocupa o chão. Os dois voadores nunca mergulham juntos. Se faltar espaço acima das plataformas, fazer o morcego entrar em uma onda separada.', '', '']),
    ('Arena', 'Arena', 'Richter + esfera', [[[307, 1]], [[307, 1], [328, 1]], [[307, 1], [328, 1], [372, 1]]], ['Trevor guarda a entrada da arena. No trio, o clone se junta a ele. Derrotar os convidados antes de ativar Richter e a esfera. Multiplicar apenas o HP de Richter. Preservar a esfera, os óculos e as duas condições de final.', '', '']),
    ('Surpresa', 'NZ0 03', 'Bloody Zombie → Slogra', [[[243, 1]], [[243, 1]], [[243, 1]]], ['Na volta, depois de vencer a dupla. O último zumbi dá lugar a Slogra sem Gaibon. A lança fica no chão até o grupo ver o chefe. Não repetir se o grupo acabou de sair da arena.', '', '']),
    ('Surpresa', 'NO0 08', 'Diplocephalus → Werewolf', [[[206, 1]], [[206, 1]], [[206, 1]]], ['Surge na metade do corredor após a primeira passagem. Persegue por duas telas e recua. Escolher entre ele e o Gorgon da ficha. Conservar uma criatura original antes do trecho.', '', '']),
    ('Surpresa', 'LIB 12', 'Dhuron → Doppelgänger 10', [[[253, 1]], [[253, 1]], [[253, 1]]], ['Na primeira volta após obter o morcego, o espadachim dá lugar ao clone. Ele imita a primeira aproximação e deixa o jogador saltar por cima. Sem portas. Não ativar na mesma visita que o clone do Lesser Demon.', '', '']),
    ('Surpresa', 'ARE 09', 'Grave Keeper → Fake Trevor', [[[328, 1]], [[328, 1]], [[328, 1]]], ['Duelo curto na revisita. Limitar o chicote à metade da tela. Se o alcance não puder ser reduzido, manter o Grave Keeper. Sem a equipe falsa. Nunca fechar as saídas.', '', '']),
    ('Surpresa', 'DAI 17', 'Black Crow → Gaibon', [[[254, 1]], [[254, 1]], [[254, 1]]], ['Ele sai de trás do sino quando o jogador alcança o patamar. Cancelar o próximo Winged Guard durante o mergulho. Não ativar se o Hippogryph já tiver Gaibon nesta visita.', '', '']),
    ('Surpresa', 'NO4 15', 'Frog → Medusa', [[[366, 1]], [[366, 1]], [[366, 1]]], ['No retorno, a figura surge da margem. Usar uma versão terrestre sem petrificação, com pausa visível depois do ataque. Só em piso seco e contínuo. Se a habilidade for inseparável, cancelar a troca.', '', '']),
    ('Surpresa', 'CAT 21', 'Gremlin → Lesser Demon', [[[23, 1]], [[23, 1]], [[23, 1]]], ['No lugar de um Gremlin, o demônio pode invocar apenas um ajudante. Aparece na primeira ida pela sala seca. É a troca da ficha CAT, sem um segundo demônio.', '', '']),
    ('Surpresa', 'NO2 08', 'Valhalla Knight → Doppelgänger 40', [[[372, 1]], [[372, 1]], [[372, 1]]], ['O clone desce para o piso maior. Para de perseguir na escada. Manter como opção experimental até resolver o travamento anterior. É a troca da ficha NO2. Sem eventos de chefe.', '', '']),
    ('Surpresa', 'TOP 02', 'Axe Knight azul → Karasuman', [[[280, 1]], [[280, 1]], [[280, 1]]], ['Só na volta com os Holy Glasses. Um pouso avisa o grupo antes do primeiro ataque. Escolher entre ele e o Guardian. É a alternativa da ficha TOP. Nunca no acesso ao salto duplo.', '', '']),
    ('Surpresa', 'NP3 09', 'The Creature + gerador de zumbis', [[[370, 1]], [[370, 1]], [[370, 1]]], ['Na volta, o monstro atravessa o corredor enquanto o gerador pausa por uma onda. A saída segue acessível por cima. Se o gerador continuar ativo, fazer a troca em NP3 02 no lugar de um Bloody Zombie.', '', '']),
    ('Surpresa', 'ARE 06', 'Minotaurus + Blade Soldier', [[[203, 1]], [[203, 1]], [[203, 1]]], ['Após vencer a dupla, um touro avança quando só restar um soldado na tela. Nunca combinar com a emboscada de Trevor na mesma visita. Se o grupo entrar pelos dois lados, desistir do acréscimo e substituir o último soldado.', '', '']),
    ('Surpresa', 'NZ1 04', 'Fake Sypha + Cloaked Knight', [[[337, 1]], [[337, 1]], [[337, 1]]], ['Na segunda travessia, a feiticeira entra por cima apenas depois que o cavaleiro perder a capa. Um feitiço de cada vez. Sem Azaghal nesta variante. Se os dois ocuparem a passagem, trocar o cavaleiro por Sypha.', '', '']),
    ('Revisita', 'NP3 11', 'Slogra + Gaibon na volta', [[[243, 1], [254, 1]], [[243, 1], [280, 1]], [[243, 1], [280, 1]]], ['A dupla pode fugir. Os dois chefes originais aparecem sob condições específicas. Não contar essa aparição como importação. Se o evento exigir a dupla, mantê-la.', '', '']),
    ('Prólogo opcional', 'ST0', 'Drácula', [[[169, 1], [172, 1]], [[169, 1], [172, 1], [254, 1]], [[169, 1], [172, 1], [254, 1], [243, 1]]], ['Gaibon na primeira forma. Slogra só no trio, na segunda. Preservar a intervenção de Maria e a passagem para Alucard.', '', '']),
)

# Observed on Ultimate 1.5. V5 card -> stage, room byte offset, entity slot,
# stage-local entity type, enemy definition, test arrival (x, y). Require all
# identifiers, since an entity slot can be reused after a kill.
TARGETS = {
    0: (65, 16, 128, 74, 175, 1363, 154),  # NO3 02 · Warg
    4: (65, 56, 97, 72, 64, 99, 48),  # NO3 07 · Bat
    5: (65, 120, 98, 70, 105, 131, 386),  # NO3 15 · Bone Scimitar
    6: (12, 160, 104, 41, 246, 40, 634),  # NZ0 20 · Axe Knight • leve
    9: (12, 152, 98, 39, 105, 115, 638),  # NZ0 19 · Bone Scimitar
    10: (12, 80, 90, 46, 75, 40, 138),  # NZ0 10 · Skeleton
    14: (0, 64, 118, 33, 16, 1657, 150),  # NO0 08 · Diplocephalus
    17: (0, 16, 80, 57, 49, 40, 1110),  # NO0 02 · Marionette
    22: (0, 56, 92, 58, 178, 387, 158),  # NO0 07 · Slinger
    24: (1, 32, 96, 74, 34, 91, 108),  # NO1 04 · Armor Lord
    25: (1, 72, 96, 32, 6, 467, 146),  # NO1 09 · Axe Knight • azul
    26: (1, 104, 74, 68, 108, 40, 1170),  # NO1 13 · Bone Archer
    35: (2, 24, 100, 51, 146, 83, 162),  # LIB 03 · Dhuron
    37: (2, 24, 94, 74, 41, 83, 162),  # LIB 03 · Flea Armor
    39: (2, 72, 106, 50, 251, 1663, 83),  # LIB 09 · Magic Tome
    44: (6, 112, 81, 56, 115, 384, 572),  # DAI 14 · Black Crow
    48: (6, 88, 104, 39, 180, 1789, 498),  # DAI 11 · Corner Guard
    51: (6, 72, 80, 63, 136, 211, 370),  # DAI 09 · Spectral Sword • 15
    53: (10, 56, 112, 54, 34, 299, 138),  # ARE 07 · Armor Lord
    55: (10, 16, 84, 34, 122, 419, 170),  # ARE 02 · Blade Master
    63: (10, 88, 80, 60, 211, 434, 414),  # ARE 11 · Paranthropus
    70: (9, 16, 96, 69, 99, 83, 118),  # NO4 02 · Frozen Shade
    71: (9, 200, 112, 85, 350, 83, 162),  # NO4 25 · Killer Fish
    74: (9, 24, 84, 74, 93, 40, 578),  # NO4 03 · Spear Guard
    77: (5, 88, 88, 30, 225, 83, 114),  # CHI 11 · Gremlin
    78: (5, 24, 100, 33, 221, 83, 626),  # CHI 03 · Salem Witch
    80: (5, 32, 96, 41, 161, 595, 114),  # CHI 04 · Venus Weed
    85: (3, 128, 100, 68, 111, 147, 139),  # CAT 16 · Grave Keeper
    86: (3, 168, 80, 71, 225, 211, 370),  # CAT 21 · Gremlin
    92: (3, 144, 98, 78, 61, 175, 168),  # CAT 18 · Wereskeleton
    94: (4, 56, 82, 45, 13, 1059, 150),  # NO2 07 · Bloody Zombie
    96: (4, 0, 84, 22, 11, 40, 394),  # NO2 00 · Skelerang
    98: (4, 64, 96, 52, 133, 1011, 906),  # NO2 08 · Valhalla Knight
    99: (13, 32, 80, 59, 271, 595, 114),  # NZ1 04 · Cloaked Knight
    100: (13, 80, 96, 70, 68, 851, 882),  # NZ1 10 · Flail Guard
    103: (13, 48, 90, 54, 239, 83, 370),  # NZ1 06 · Harpy
    110: (11, 16, 130, 40, 6, 1571, 1922),  # TOP 02 · Axe Knight • azul
    112: (11, 16, 117, 33, 48, 340, 1705),  # TOP 02 · Flea Rider
    116: (7, 16, 86, 72, 13, 1107, 166),  # NP3 02 · Bloody Zombie
    117: (7, 40, 96, 90, 190, 467, 185),  # NP3 05 · Blade
    123: (7, 88, 88, 81, 254, 83, 434),  # NP3 11 · Gaibon
    136: (12, 24, 102, 43, 13, 755, 122),  # NZ0 03 · Bloody Zombie → Slogra
    137: (0, 64, 118, 33, 16, 1657, 150),  # NO0 08 · Diplocephalus → Werewolf
    138: (2, 96, 82, 51, 146, 467, 154),  # LIB 12 · Dhuron → Doppelgänger 10
    139: (10, 72, 80, 75, 111, 123, 171),  # ARE 09 · Grave Keeper → Fake Trevor
    140: (6, 136, 80, 56, 115, 384, 572),  # DAI 17 · Black Crow → Gaibon
    141: (9, 120, 84, 61, 107, 467, 138),  # NO4 15 · Frog → Medusa
    142: (3, 168, 80, 71, 225, 211, 370),  # CAT 21 · Gremlin → Lesser Demon
    143: (4, 64, 96, 52, 133, 1011, 906),  # NO2 08 · Valhalla Knight → Doppelgänger 40
    144: (11, 16, 130, 40, 6, 1571, 1922),  # TOP 02 · Axe Knight azul → Karasuman
    145: (7, 72, 161, 66, 110, 1387, 186),  # NP3 09 · The Creature + gerador de zumbis
    146: (10, 48, 80, 38, 124, 535, 158),  # ARE 06 · Minotaurus + Blade Soldier
    147: (13, 32, 80, 59, 271, 595, 114),  # NZ1 04 · Fake Sypha + Cloaked Knight
    148: (7, 88, 88, 81, 254, 83, 434),  # NP3 11 · Slogra + Gaibon na volta
}
TARGETS[111] = TARGETS[144]  # Alternate encounter at the same return point.
