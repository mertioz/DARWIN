"""Generate the French scientific report from frozen measurements only."""
from layout import *
from datetime import datetime,timezone,timedelta
from statistics import mean
import json,csv,gzip,hashlib
R=ROOT/'results/v2'
D=R/'physical/cut'
def read(p): return json.loads(p.read_bytes())
def stamp(s):return datetime.fromtimestamp(s,timezone(timedelta(hours=1))).strftime('%H h %M min %S s')
def span(ms):
    t=int(ms/1000)
    return f'{t//3600} h {t//60%60:02} min {t%60:02} s'
A=read(R/'analysis.json');S=read(R/'stress.json');E=read(R/'effects.json')
U=read(D/'status.json');HW=U['status'];P=read(D/'evidence.json')
F=read(R/'legacy.json');V=read(R/'deployment.json')
T=A['transfer'];L=A['history'];G=A['final']['gen'];Q=A['progress'];C=A['cycles']
with gzip.open(D/'records.ndjson.gz') as f:raw=[json.loads(line) for line in f]
NAMES=['Logique','Rappel à deux adresses','Prédiction','Adaptation','Choix différé','Analogie','Défi variable']
path=ROOT/'output/pdf/DARWIN-V2-Rapport-scientifique.pdf'
path.parent.mkdir(parents=True,exist_ok=True)
b=Paper(path,stamp(U['now']))
p=b.p;h=b.h;note=b.note;new=b.new;table=b.table;small=b.small
def comparison(q):return [fmt(q['a'],2),fmt(q['b'],2),delta(q['diff']),ci(q)]
def cover():
    b.n=1;b.title='DARWIN V2';b.c.bookmarkPage('p1');b.c.addOutlineEntry(b.title,'p1')
    b.rect(0,0,W,H,INK)
    b.t(M,57,'LABORATOIRE EMBARQUÉ      /      RAPPORT SCIENTIFIQUE ET TECHNIQUE',8.4,'Mono',JADE)
    b.line(M,73,W-M,73,'#47655C')
    b.t(M-4,178,'DARWIN',79,'Strong',WHITE)
    b.t(W-M,174,'V2',53,'Title',JADE,'right')
    b.t(M,226,'Une mémoire pour l’évolution',26,'Title',WHITE)
    b.para(M,249,B-15,'Quelles règles survivent à un changement de tâche, et que permettent-elles de résoudre ensuite ?',13.4,20,MINT)
    # The cover is the actual distribution of exact specialist rules, not a decorative curve.
    y=373
    b.t(M,y-29,'RÈGLES EXACTES PAR RÉPERTOIRE',9.1,'Mono',JADE)
    b.t(W-M,y-29,'8 GRAINES   /   32 CYCLES SUR PC',8.4,'Mono',MINT,'right')
    colors=['#344A47','#37514E','#456561','#5A8378','#81A493','#6FCAA8','#BEF9C6']
    for k,data in enumerate(E['exactloss']):
        top=y+k*133
        b.t(M,top+9,'V2' if k==0 else 'V1',11,'Strong',WHITE)
        for i,row in enumerate(data['paths']):
            for j,n in enumerate(row):
                b.rect(M+40+j*14.45,top+i*12.7,12.4,10.7,colors[n])
    for j in (0,7,15,23,31):b.t(M+46+j*14.45,y+253,str(j),8.6,'Mono',MINT,'center')
    b.t(M,y+253,'Cycle',8.4,'Mono',MINT)
    for k in range(1,7):
        x=M+(k-1)*86
        b.rect(x,y+278,10,10,colors[k]);b.t(x+17,y+287,str(k)+' sur 6',8.6,'Mono',WHITE)
    b.t(M,698,'Chaque ligne suit une graine. Les cases claires indiquent davantage de règles vérifiées.',9.4,'Body',MINT)
    b.line(M,753,W-M,753,'#47655C')
    b.t(M,778,'Raspberry Pi Pico 2 W   /   RP2350',11,'Title',WHITE)
    b.t(W-M,778,'17 DÉCEMBRE 2026',9.3,'Mono',JADE,'right')
    b.t(M,801,'Firmware 2.0.0     +     Témoin héritant 1.4.0',8.6,'Mono',MINT)
cover()
new('Ce que DARWIN a conservé','01    Synthèse','Au huitième cycle, les spécialistes V2 exécutent en moyenne 5,46 des six règles récurrentes sans erreur vérifiable, contre 3,67 pour la V1. La progression se concentre au début de la recherche.')
b.stats([('transfert V2 à 128 générations',pc(T['a'])),('apport de l’historique',delta(L['diff'])+' pts'),('pertes de spécialistes V2','0 / 131')])
h('La preuve la plus directe')
p('Le Pico a assemblé un spécialiste de mémoire et six autres programmes en un seul circuit. Le spécialiste n’obtient que 59,11 % en moyenne sur les sept tâches. Sur le rappel, ses deux registres conservent exactement les valeurs des deux adresses. L’exploration de tous les états accessibles confirme la règle.')
p('Sur 24 graines distinctes lancées sur PC, retirer la mémoire des structures déjà rencontrées fait passer le transfert de 92,19 % à 83,16 %. La majorité de l’écart face à la V1 provient donc des autres changements de méthode, dont une forte hypothèse de simplicité.')
h('La frontière observée')
p('Le répertoire conserve mieux ses acquis que le programme généraliste. Des régressions subsistent lors de l’assemblage. Le transfert tombe à 50,00 % sur la famille réversible la plus profonde. Une recherche laissée en marche ne garantit aucune progression supplémentaire.')
note('Le firmware 2.0.0 fonctionne sur la carte. La V1 a été suspendue, sauvegardée et redémarrée avec succès avant la migration. Les deux expériences ont des bases et des zones de reprise distinctes.')
h('Parcours de lecture')
table(['Pages','Objet'],[['03 à 06','Question, architecture, induction et protocole'],['07 à 11','Transfert, conservation, évolution et comparaison à la V1'],['12 à 16','Circuits découverts, combinaison, adaptation et ablations'],['17 à 20','Résultats physiques, ressources, sauvegarde et limites'],['21 à 23','Reproduction, provenance, tâches et références']],[20,80],size=9.4,pad=4)
new('Les limites de la première expérience','02    Question scientifique','L’expérience V1 a montré que conserver des circuits aide sur les tâches récurrentes. Elle laissait ouverte la question du bénéfice face à un problème inédit.')
h('Deux observations qui ont guidé la conception')
p('Dans la première étude du 16 décembre, le spécialiste héritant obtenait 51,90 % au pas 128 contre 53,16 % pour le témoin réinitialisé, sur 79 premières rencontres. L’audit du 17 au matin mesurait un écart de +1,65 point sur les 439 rencontres supplémentaires. Ces comparaisons historiques opposaient deux variantes de la V1.')
p('Le spécialiste de rappel n° 440363463, trouvé dans la branche périodiquement réinitialisée, illustrait une autre difficulté. Une solution utile pouvait disparaître au changement de cycle. Les alertes reposaient sur les seuls généralistes examinés en fin de cycle.')
h('Quatre critères pour l’intelligence cumulative')
table(['Critère','Expérience qui pourrait le réfuter'],[
['Acquérir','Un programme échoue sur un état accessible, malgré une bonne moyenne sur les épisodes tirés au hasard.'],
['Conserver','Une règle atteinte à un cycle est perdue lors d’un relevé final ultérieur.'],
['Combiner','Le circuit assemblé devient insensible à l’un des deux mécanismes requis.'],
['Transférer','Une version privée de son historique fait aussi bien sur les nouveaux problèmes ou gagne lors d’un changement de famille.']],[24,76],size=10,pad=6)
h('Le nouveau témoin')
p('Les deux cœurs partent de zéro avec les mêmes fondateurs. B reprend la politique héritante A de la V1.4.0. Ses identifiants sont décalés de 64 afin de distinguer les branches. A exécute la V2. Aucun programme archivé de la V1 ne sert à amorcer la V2.')
note('EAI désigne ici l’objectif d’intelligence algorithmique évolutive formulé pour DARWIN. Les quatre critères ci-dessus permettent de le tester dans un domaine fini. Ils ne constituent pas une mesure universelle de l’intelligence.')
small('Sources historiques locales   /   docs/rapport.md, data/physical et Audit-DARWIN-2026-12-17.pdf, pages 6, 12, 14 et 24.')
new('Une bibliothèque dans le microcontrôleur','03    Architecture','Toutes les décisions de sélection, de réutilisation et de sauvegarde sont prises sur le Pico. Le Pi 3 A+ observe la recherche par USB et conserve les preuves.')
h('Trois durées de mémoire')
table(['Échelle','État conservé','Limite'],[
['Dans l’épisode','Quatre registres binaires. Une porte peut décider si la valeur doit être écrite ou maintenue.','Remise à zéro entre épisodes.'],
['Entre cycles','Un circuit protégé par compétence, 48 classes de structure et 32 prédictions récentes du défi.','Le défi courant change. Les fréquences vieillissent.'],
['Après redémarrage','Populations, états aléatoires, ascendance, réserve et 12 relevés complets.','Retour à la dernière image validée.']],[22,47,31],size=9.7)
h('Du candidat au circuit réutilisable')
p('Le moteur conserve les 96 niches de la V1 par branche. Un spécialiste V2 peut être évalué seulement sur sa tâche. Les quatre champions temporels sont contrôlés toutes les 32 générations et à la fin de chaque fenêtre de 1 024, si leur identité a changé. Deux jeux fixes indépendants de la sélection courante servent de référence.')
p('Le remplaçant doit gagner sur cette référence ou être plus économique à score égal. La réserve échappe aux relances. Elle peut fournir un parent, un donneur de sous-graphe ou une entrée du compilateur. La qualité obtenue sur ces exemples fixes est une mesure de sélection, susceptible de surapprentissage.')
h('Complexification progressive')
p('Un opérateur propose des écritures conditionnelles. Il ouvre un registre au départ, puis un de plus toutes les 1 024 générations, jusqu’à quatre. Les signaux de commande, les données, le sélecteur d’adresse et la lecture varient. Les mutations ordinaires gardent accès aux quatre registres dès le départ.')
note('La borne d’expression commune reste de 28 portes et quatre bits. Le coût affiché additionne les portes actives et les registres utilisés. La bibliothèque fournit une mémoire évolutive extérieure au circuit évalué.')
small('Implémentation   /   core/evolution.c, v2/library.h, v2/search.inc, v2/compose.inc. Références [1] à [3] en p. 23.')
new('Apprendre la structure des fonctions','04    Induction','Un défi est une fonction booléenne de cinq bits. Les réponses connues portent sur 24 entrées parmi 32. Le système doit proposer les huit réponses manquantes.')
h('1    Consommer le même budget de propositions')
p('La fonction est équilibrée et le partage des exemples est stratifié. Il reste quatre réponses positives à placer sur huit entrées. Le moteur propose les 70 possibilités, une par génération de spécialiste. Chaque hypothèse est compilée en un circuit et comptée comme une naissance. Le générateur des fonctions cibles reste inaccessible à cet opérateur.')
h('2    Décrire chaque hypothèse sans connaître le test')
p('Pour chacune des 31 parités non constantes des cinq entrées, la procédure calcule la valeur absolue de 16 moins le nombre de désaccords sur la table proposée. Cette quantité est proportionnelle au module du coefficient de Walsh correspondant [4].')
p('Le classement initial minimise 32 fois la somme de ces modules réduits, puis le nombre de termes non nuls, par addition de ce dernier au coût. À égalité, la première complétion rencontrée reste en tête. Le compilateur extrait des parités ou des sous-fonctions simples et peut se rabattre sur un arbre de décisions.')
h('3    Transmettre une régularité entre les cycles')
p('Un histogramme par degré et amplitude fournit une signature de 32 bits. Les permutations et inversions d’entrées préservent cette description. La V2 préfère les signatures souvent observées, puis la solution la plus simple. Une prédiction identique à l’une des 32 récentes bénéficie de la priorité maximale.')
p('Seule la solution obtenue sans historique alimente le compteur de sa classe. Les fréquences sont divisées par deux, avec arrondi supérieur, tous les 256 cycles. Au-delà de 48 classes, la moins fréquente peut être remplacée. Une collision de signature ou une coïncidence trompeuse restent possibles.')
note('La recherche exploite une connaissance explicite du format du problème. La préférence pour les spectres simples a été programmée. L’identité et la fréquence des structures utiles proviennent des trajectoires.')
small('Contrôle   /   14 000 complétions soumises à une inversion des étiquettes masquées et 50 000 vérifications du compilateur. Les 70 candidats distincts de chaque table restituent les 24 étiquettes visibles.')
new('Comparer à ressources contrôlées','05    Protocole','Le critère principal mesure la réponse du spécialiste du défi variable après 128 générations. Les audits ne déterminent aucun choix de parent, d’opérateur ou de remplacement.')
table(['Élément','Procédure'],[
['Pico physique','Une trajectoire de la graine 0x6d31ac47. Les quatre premiers cycles ont été examinés pendant le développement. Les quatre suivants sont décrits à part.'],
['Répétitions PC','24 graines distinctes, 8 cycles par graine. Même moteur C que le Pico. Les cycles 2 à 7 fournissent les premières rencontres admissibles.'],
['Budget','32 fondateurs et 8 naissances par génération dans chaque branche. Au pas 128, 1 024 propositions après les fondateurs. À 8 cycles, 2 097 408 naissances par branche.'],
['Sélection','Deux lots de 32 épisodes de 12 pas par fenêtre. Pour le choix différé, le deuxième lot V2 peut durer trois pas par décision. Un lot de consolidation utilise six pas.'],
['Audit','Huit lots de 32 épisodes de 12 pas, puis autant de 32 pas sous changement de régime. Les tâches statiques sont testées sur huit entrées réservées.'],
['Mesure','Une voix par tâche dans la moyenne du généraliste. La moyenne des spécialistes mobilise des circuits différents. Seuil de 99 % sur les tâches fixes, sauf 70 % sur l’adaptation.']],[23,77],size=9.7,pad=5.5)
h('Quelle est l’unité de réplication ?')
p('Les six défis admissibles sont moyennés par graine. Les intervalles descriptifs à 95 % rééchantillonnent les 24 différences appariées, avec remise, 10 000 fois. La graine du bootstrap est 20261217. Les mesures sur le Pico restent une seule expérience, même quand les audits sont nombreux.')
p('Les comparaisons secondaires et l’extension à 32 cycles sont exploratoires. Les intervalles ne sont pas corrigés pour comparaisons multiples. La première note de protocole est locale. La graine historique et la grammaire des tâches étaient déjà connues pendant la conception.')
small('Référentiel   /   v2/protocole.md. Le cycle 0 est le premier. Un cycle compte 32 768 générations. Les audits intermédiaires se font aux pas 1, 128, 1 024 et 8 192.')
new('Ce que l’historique apporte au transfert','06    Résultat principal sur PC','Sur 144 premières rencontres, la V2 donne les huit bonnes réponses dans 124 cas. La V1 héritante y parvient une fois et la V2 sans historique spectral 101 fois.')
b.bars([('V2 complète',T['a'],GREEN),('V2 sans historique',L['b'],GREY),('V1 héritante',T['b'],ORANGE)],'Exactitude sur les huit entrées masquées au pas 128')
table(['Écart apparié','Moyenne','Médiane','Intervalle à 95 %','G / N / P'],[
['V2 moins V1',delta(T['diff']),delta(T['median']),ci(T),'24 / 0 / 0'],
['V2 moins V2 sans historique',delta(L['diff']),delta(L['median']),ci(L),'17 / 7 / 0']],[30,15,14,25,16],(1,2,3,4),9.2,emph=(1,))
small('Les écarts sont exprimés en points. G, N et P indiquent les graines où la V2 gagne, fait jeu égal ou perd. Les 144 défis peuvent partager des structures entre graines.')
h('Deux contributions distinctes')
p('Le passage de 52,78 % à 83,16 % apparaît déjà avec le nouvel inducteur et la recherche modifiée. La bibliothèque apporte 9,03 points supplémentaires. Cette seconde différence mesure la contribution du passé à méthode d’induction identique.')
p('Pour la contrôler, le moteur conserve en parallèle la meilleure prédiction obtenue sans historique. Une seconde campagne complète avec la préférence historique désactivée reproduit ses 192 prédictions sur 192, y compris les deux premiers cycles de chaque graine.')
h('Une comparaison qui reste spécialisée')
p('Le score concerne la grammaire de référence et des entrées binaires de dimension cinq. Un énumérateur de la V1 doté de la grammaire exacte avait déjà obtenu 100 % sur ses 64 contrôles spécialisés. Le progrès mesuré ici porte sur la recherche évolutive embarquée et son transfert.')
small('Données   /   transfer.csv, analysis.json, effects.json, replicates/0-*.ndjson.gz et 1-*.ndjson.gz. Contrôle historique dans data/controls/conventional.csv.')
new('Quand la famille de problèmes change','07    Généralisation sur PC','Une fois les huit cycles terminés, on copie les deux populations avant chaque épreuve. Ces expériences indépendantes de la suite de la recherche révèlent où le transfert cesse d’aider.')
names=['Référence','Réversible, 8 opérations','Réversible, 36 opérations','Table équilibrée aléatoire']
table(['Famille','V2','V1','Sans passé','Effet du passé'],[[names[i],pc(q['baseline']['a']),pc(q['baseline']['b']),pc(q['history']['b']),delta(q['history']['diff'])] for i,q in enumerate(S['shift'])],[35,14,14,17,20],(1,2,3,4),9.4,emph=(0,))
small('Chaque ligne regroupe 32 défis par graine sur 24 graines, soit 768 essais. Les écarts de la dernière colonne sont des points de pourcentage. Les fonctions doivent rester équilibrées.')
h('Un nouveau masque pour contrôler le partage des données')
p('Le test retire quatre réponses positives et quatre négatives avec un générateur de nombres aléatoires indépendant au lieu du découpage déterministe utilisé en ligne. Les étiquettes cachées sont mises à zéro dans les espaces de sélection des deux branches. Chaque copie reçoit 128 générations puis est abandonnée.')
p('Sur la famille initiale, l’écart de la V2 sur la V1 atteint 42,32 points et celui sur son inducteur sans passé 10,19 points. Le résultat subsiste donc lorsque le masque change.')
h('Un cas mesuré de transfert négatif')
p('À huit opérations réversibles, l’historique coûte 0,62 point en moyenne. L’intervalle par graine va de -1,04 à -0,26 point. La V2 complète conserve un avantage sur la V1 grâce aux autres changements. À 36 opérations, la V2 tombe à 50,00 % et l’avantage face à la V1 devient indiscernable du bruit.')
note('Sur les tables aléatoires, l’écart à 50 % est faible. Le gain apparent de 1,51 point face à la V1 sur ce lot ne fournit pas de règle prédictive généralisable. Les comparaisons sont exploratoires.')
small('Les niveaux réversibles sont ceux du générateur de la V1.4.0. L’essai les avance sur PC sans attendre 1 024 ou 65 536 cycles physiques. Fichiers v2/stress.c et stress.json.')
new('Une règle vérifiée vaut plus qu’un record','08    Compétences acquises','Le contrôle exhaustif distingue un exemple réussi d’une règle valable pour tous les états accessibles du modèle. La différence la plus nette porte sur le rappel à deux adresses.')
def tracks(data,field):return [[v[field] for v in group] for group in data]
def graph(data,field,title,low,high,ticks,typ='',height=128):
    a,d=tracks(data,field)
    b.plot([(a,GREEN),(d,ORANGE)],['V2 cumulative','V1 héritante'],ticks,title,low,high,height,typ)
graph(C,'exact','Nombre moyen de règles vérifiées sur six, par cycle',2,6,list(range(8)))
table(['Spécialiste','V2 exacte','V1 exacte','V2, test','V1, test'],[
    [NAMES[j],f"{a} / 24",f"{v} / 24",pc(C[0][7]['s'+str(j)]),pc(C[1][7]['s'+str(j)])] for j,(a,v) in enumerate(A['certified'])],[36,16,16,16,16],(1,2,3,4),9.2,5,(1,4))
small('Fin du huitième cycle, 24 graines. Pour le choix différé, le contrôle fixe un intervalle de quatre pas. Pour l’adaptation, il vérifie la règle optimale de prévision, dont les réponses restent exposées aux inversions aléatoires.')
h('Comment établir l’exactitude')
p('Pour les tâches statiques, les 32 entrées sont testées. Pour chaque tâche temporelle, une exploration en largeur part des registres à zéro, suit chaque observation autorisée et mémorise le couple formé par les registres et l’état du problème. Elle s’arrête quand elle ne trouve plus de nouvel état.')
note('La V2 gagne en moyenne 0,96 règle vérifiée entre les cycles 0 et 7, avec un intervalle de +0,71 à +1,25. Cette mesure porte sur les six spécialistes fixes, indépendamment du défi renouvelé.')
new('Une réserve qui résiste à l’oubli','09    Conservation','Une compétence est considérée comme acquise quand le programme franchit le seuil au test de fin de cycle. Elle devient observable pour l’oubli s’il reste au moins un cycle après cette acquisition.')
table(['Population','Acquises','Suivies','Avec perte','Encore acquises'],[
['Spécialistes V2','131','131','0','131'],
['Spécialistes V1','92','92','11','88'],
['Généralistes V2','130','130','24','121'],
['Généralistes V1','86','85','21','78']],[28,14,13,20,25],(1,2,3,4),9.3,6,(0,))
small('Chaque couple graine et compétence compte une seule fois. La dernière colonne concerne les compétences suivies. Certaines sont retrouvées après une perte. Les seuils de 99 % et 70 % sont évalués sur les lots de test.')
h('La vérification exhaustive donne un deuxième regard')
p('Parmi les spécialistes V2, les 131 règles vérifiées assez tôt pour être suivies sont restées exactes à chaque fin de cycle ultérieure. Pour la V1, 12 pertes de règles vérifiées surviennent sur 92 cas suivis. Une perte de règle exacte peut laisser une moyenne empirique supérieure au seuil retenu.')
table(['Règle vérifiée puis perdue','V2','V1'],[[NAMES[j],f"{A['losses_by_task'][0][j][1]} / {A['losses_by_task'][0][j][0]}",f"{A['losses_by_task'][1][j][1]} / {A['losses_by_task'][1][j][0]}" if A['losses_by_task'][1][j][0] else 'Aucun cas'] for j in range(6)],[53,20,27],(1,2),9.1,4.2)
note('La protection porte sur la réserve. Le généraliste peut abandonner un comportement pour respecter sa limite de portes. Le résultat de 0 perte observée reste limité à ces graines et à ces relevés. Une garantie absolue exigerait un vérificateur de remplacement intégré au Pico.')
small('Méthode   /   analyse.py, fonctions losses et exact. Une acquisition entre deux relevés puis une perte avant le suivant peuvent passer inaperçues.')
new('Les progrès finissent par ralentir','10    Extension à 32 cycles','Les huit premières graines ont été prolongées jusqu’à 1 048 576 générations chacune. Les huit premiers cycles de chaque prolongation sont identiques aux trajectoires déjà analysées.')
graph(E['curves'],'exact','Spécialistes dont la règle est vérifiée, moyenne sur huit graines',2,6,[str(i) if i in (0,7,15,23,31) else '' for i in range(32)],height=134)
table(['Cycles','Règles V2','Règles V1','Spéc. V2','Gén. V2','Gén. V1'],[
[f'{8*i} à {8*i+7}',fmt(x['exact'],2),fmt(y['exact'],2),pc(x['spec']),pc(x['gen']),pc(y['gen'])] for i,(x,y) in enumerate(zip(*E['extended']))],[17,16,16,17,17,17],(1,2,3,4,5),9.1,5)
small('Moyennes par tranche de huit cycles. Le score des spécialistes porte sur les six épreuves fixes. Le généraliste répond sur les sept. Il s’agit des mêmes graines et non de huit confirmations supplémentaires.')
h('Cinq trajectoires sur huit atteignent six règles')
p('La première acquisition des six règles intervient aux cycles 0, 1, 3, 5 ou 9 selon la graine. Aucune de ces cinq trajectoires ne repasse sous six aux relevés finaux suivants. Les trois autres restent incomplètes au terme de la fenêtre. La V1 n’atteint jamais les six vérifications sur ces huit trajectoires.')
p('Sur la série principale de 24 graines, le score des spécialistes fixes gagne 2,79 points entre le premier et le huitième cycle. L’écart du généraliste sur ses sept tâches est de +0,08 point, dans un intervalle de -2,12 à +2,24. Une augmentation continue de sa moyenne n’est donc pas établie.')
note('L’acquisition d’une règle devient rare une fois les six problèmes couverts. Le répertoire est borné. Les derniers cycles ne démontrent aucune complexification indéfinie.')
new('Le prix de l’assemblage','11    Généraliste unique','Un seul génome doit résoudre les sept problèmes. Le compilateur remplace les identifiants de tâche par des constantes dans chaque fragment, partage les sous-expressions identiques et organise l’accès aux registres.')
table(['Fin du cycle 7','V2','V1','Écart','Intervalle à 95 %'],[[label,*comparison(A['final'][k])] for label,k in [
('Généraliste, sept tâches','gen'),('Généraliste, six fixes','six'),('Spécialistes, six fixes','spec'),('Règles du généraliste sur six','conserved'),('Coût actif','cost'),('Registres actifs','bits')]],
[36,12,12,13,27],(1,2,3,4),9.3,5.5,(0,))
small('24 graines appariées. Les trois premières lignes donnent des pourcentages et des écarts en points. Les trois dernières comptent des règles, des unités de coût ou des bits.')
h('Des arbitrages visibles')
p('Un arbre de multiplexeurs exploite les trois bits connus d’identité de tâche. Des tâches mutuellement exclusives peuvent partager un registre physique. Le compilateur tente de réutiliser les mêmes données d’écriture. Si la construction dépasse 28 portes, il peut omettre un ou deux modules puis laisser l’évolution ajuster le résultat.')
p('Sur 192 généralistes V2 de fin de cycle, 110 sont issus directement de l’assemblage et 93 portent les sept sources. Les autres peuvent avoir des modules dans leur ascendance. Ces nombres décrivent le mode de construction. Ils ne mesurent pas la nécessité de chaque connexion.')
h('Le gain reste-t-il visible hors entraînement ?')
p('Au dernier cycle, le généraliste V2 passe de 95,40 % sur les données régulières d’entraînement à 90,82 % au test. La V1 passe de 88,16 % à 73,78 %. Le test combine toutefois entrées réservées et changement de distribution temporelle. La différence ne mesure pas uniquement le surapprentissage.')
note('Le coût d’un généraliste augmente de 5,25 unités actives en moyenne. La capacité maximale et le nombre de propositions restent identiques. La comparaison de temps sur le Pico figure en page 18.')
new('Deux adresses, deux valeurs préservées','12    Étude de cas sur le Pico','Au cycle 1, le spécialiste n° 7 325 063 résout le rappel. Son graphe contient cinq portes actives et deux registres. Le généraliste n° 7 329 800 l’intègre avec six autres circuits.')
h('Le mécanisme exécuté')
p('X0 porte la donnée, X1 choisit l’adresse d’écriture, X2 autorise l’écriture et X3 choisit la lecture. Chaque registre conserve sa valeur si son adresse n’est pas sélectionnée. La sortie lit le registre demandé. Les lectures seules sont notées.')
b.code('R0 suivant = si (X2 ET NON X1) alors X0 sinon R0\nR1 suivant = si (X2 ET X1) alors X0 sinon R1\nSortie     = si X3 alors R1 sinon R0')
h('Le contre-exemple historique')
table(['X0 à X4','Opération','R0 après','R1 après','Réponse V2'],[
['00100','Écrire 0 à l’adresse 0','0','0','Non notée'],
['11100','Écrire 1 à l’adresse 1','0','1','Non notée'],
['00000','Lire l’adresse 0','0','1','0']],[16,34,14,14,22],(2,3,4),9.4,6,(2,))
p('Le premier généraliste exporté par la V1, n° 113162754, répondait 1 à cette dernière lecture. Le spécialiste V2 répond 0. Le contrôle exhaustif explore onze états combinés et 280 transitions, dont 128 lectures notées, toutes correctes. Son prédécesseur du cycle 0 échouait sur 48 des 256 lectures accessibles.')
h('Ce qui vient de l’évolution')
p('Le générateur d’écriture conditionnelle fournit déjà une opération de maintien et une possibilité d’adressage complémentaire. Cette architecture donne une forte avance à la recherche. Le tirage des entrées utiles, le nombre de cellules et la fonction de lecture sont sélectionnés sur les exemples. Le programme n’est pas né d’un langage dépourvu de biais.')
note('Sur les sept tâches, ce spécialiste n’obtient que 59,11 % au test du cycle 1. Le généraliste assemblé atteint 94,90 % avec 27 portes et quatre registres. Les identifiants des sept sources sont fournis dans le relevé 11.')
new('Deux compétences à la fois','13    Composition hors entraînement','Un problème supplémentaire exige simultanément un rappel à deux adresses et une prédiction de polarité. La réponse vaut 1 lorsque les deux résultats diffèrent. Aucune génération supplémentaire ne sert à optimiser ce nouveau circuit.')
h('Un essai sans changement de programme')
p('Après huit cycles, la branche fournit ses spécialistes de rappel et d’adaptation. L’expérience réachemine l’étiquette précédente vers le cinquième signal et impose une porte XOR entre les deux sorties. Les registres sont disjoints. Un assemblage qui dépasse le plafond du langage est déclaré impossible.')
b.bars([('Circuit réuni',S['duet'][0]['scores'][0],GREEN),('Registres à zéro',S['duet'][0]['scores'][1],ORANGE),('Rappel seul',S['duet'][0]['scores'][2],GREY),('Adaptation seule',S['duet'][0]['scores'][3],GREY)],'Exactitude sur la nouvelle relation, PC, 24 graines')
p('Les 24 paires V2 tiennent dans le budget de 28 portes et quatre bits. Le coût actif moyen est de 10,5 unités. Sur les 2 286 184 lectures notées, l’essai confirme à chaque pas que le circuit fusionné reproduit le XOR des deux circuits séparés. Les scores du graphique donnent le même poids à chaque graine.')
p('Seules 3 des 24 paires V1 tiennent dans le budget, avec 64,15 % de réponses justes sur ce sous-ensemble. Les 21 échecs de compilation sont signalés séparément. La moyenne conditionnelle sur trois paires n’est pas une comparaison appariée avec les 24 paires V2.')
note('La combinaison simultanée est un diagnostic sur PC. La relation XOR et le câblage externe sont imposés par l’expérimentateur. Le Pico compose spontanément des candidats pour les sept tâches au moyen du compilateur fourni.')
small('Générateur   /   v2/stress.c, fonction interaction. Par graine, 64 lots de 32 épisodes de 64 pas. Les inversions de polarité ont une probabilité de 1/8 par pas.')
new('S’adapter grâce au retour précédent','14    Mémoire et apprentissage','Le spécialiste de polarité reçoit le symbole courant et l’étiquette correcte de l’instant précédent. Il doit répondre avant de connaître le prochain changement de régime.')
h('Une règle séquentielle identifiable')
p('Sur le Pico, le programme n° 30 465 conserve le symbole précédent dans un registre. Une porte de parité combine ce registre, le symbole courant et la dernière étiquette. Le premier pas initialise la mémoire. L’audit exhaustif retrouve la prévision attendue sur les 128 transitions notées du programme.')
b.code('polarité estimée = symbole précédent XOR étiquette précédente\nréponse          = symbole courant XOR polarité estimée')
h('Changer la cause du succès')
table(['Épreuve','V2','V1','Interprétation'],[
['Polarité, audit standard','75,04 %','75,04 %','Inversion indépendante de probabilité 1/4.'],
['Polarité, flux inédit','87,47 %','87,47 %','La fréquence des inversions tombe à 1/8.'],
['Retour remplacé au hasard','49,99 %','49,99 %','Les mêmes programmes perdent le signal utile.'],
['Généraliste privé de mémoire','-20,62 pts','-11,31 pts','Perte moyenne au cycle 7 sur les sept tâches.']],[30,16,16,38],(1,2),9.2,6)
p('Chaque branche apprend la même règle de prévision optimale sur les 24 graines. Si l’inversion suivante est indépendante et moins probable que son absence, conserver la dernière polarité est optimal en espérance. La règle peut être parfaite tout en produisant des réponses erronées lors des inversions.')
note('Le circuit actualise son état en fonction d’un retour réel. Le comportement est une forme bornée d’adaptation en ligne. L’expérience ne montre ni modification des portes pendant l’épisode, ni découverte d’une méthode générale pour apprendre de nouvelles tâches.')
small('Les deux conditions de retour utilisent les flux du test de composition sur PC. Le score individuel de polarité compte tous les pas après initialisation, y compris les écritures de la tâche de rappel.')
new('Quels changements ont compté ?','15    Ablations et stagnation','Chaque contrôle retire une composante de la V2 et recommence la recherche. L’assemblage apporte le gain le plus visible au généraliste. Les autres effets sont plus variables.')
table(['Composante retirée','Généraliste sans','Gain avec','Intervalle à 95 %','Spécialistes, gain'],[[name,pc(q['gen']['b']),delta(q['gen']['diff']),ci(q['gen']),delta(q['spec']['diff'])] for name,q in zip(['Assemblage','Écritures proposées','Réserve protégée'],[A['ablation'][k] for k in ('2','4','8')])],[27,18,14,25,16],(1,2,3,4),8.9,6)
small('Huit premières graines, fin du cycle 7. Gains en points. La V2 complète atteint 90,08 % sur ce sous-ensemble. Le dernier contrôle garde le champion courant et supprime la protection et le tirage préférentiel de la réserve temporelle.')
h('Vitesse d’acquisition au premier cycle')
table(['Génération','1','128','1 024','8 192','32 768'],[[label,*map(str,row)] for label,row in zip(['V2, au moins quatre règles','V1, au moins quatre règles'],E['timing'])]+[[label,*[fmt(x[k],2) for x in E['early'][0]]] for label,k in [('V2, registres du généraliste','bits'),('V2, coût du généraliste','cost')]],[38,10,12,12,13,15],(1,2,3,4,5),9.1,5)
p('Au pas 8 192, les 24 trajectoires V2 possèdent au moins quatre règles vérifiées, contre 7 pour la V1. La complexité utile augmente tôt. Les ablations modifient aussi la suite des tirages aléatoires. Leurs effets ne s’additionnent pas.')
h('La stagnation reste un échec partiel')
p('Au dernier cycle, la durée moyenne depuis le dernier record généraliste dans le cycle atteint 25 048 générations en V2 et 11 506 en V1. Le nombre de signatures comportementales distinctes sur le premier lot de sélection tombe de 71,33 à 67,08. Les hauts niveaux atteints tôt rendent les nouveaux records plus rares.')
note('La V2 améliore la vitesse d’acquisition et la rétention. Ces mesures n’établissent pas une diminution durable de la stagnation. L’absence de score supérieur peut aussi refléter un plafond ou une limite de représentation.')
new('Huit cycles sur le Pico 2 W','16    Expérience physique','La V2 obtient une meilleure moyenne généraliste à chacune des huit fins de cycle. Elle perd face à la V1 sur le dernier défi inédit.')
Z=P['cycles']
assert len(Z)==8 and all(x['novel'] for x in Z)
b.plot([([x['a_gen'] for x in Z],GREEN),([x['b_gen'] for x in Z],ORANGE)],['V2 cumulative','V1 héritante'],list(range(8)),'Généraliste au test de fin de cycle, une trajectoire',60,100,103)
table(['Cycle','Défi V2','Défi V1','Gén. V2','Gén. V1','Règles V2','Règles V1'],[[str(k)+(' *' if k<4 else ''),pc(z['a_early'],1),pc(z['b_early'],1),pc(z['a_gen']),pc(z['b_gen']),str(z['a_exact']),str(z['b_exact'])] for k,z in enumerate(Z)],[10,14,14,16,16,15,15],(1,2,3,4,5,6),9.2,3.8,(7,))
small('Les astérisques signalent les cycles pilotes. Le défi est relevé au pas 128. Les règles sont vérifiées sur les six spécialistes fixes de fin de cycle. Les huit tables sont distinctes.')
p('Sur les cycles 4 à 7, le transfert moyen atteint 87,50 % en V2 et 50,00 % en V1. Le cycle 7 est perdu par la V2, qui ne trouve que quatre réponses sur huit. L’estimateur V2 sans historique obtient les mêmes scores sur ces quatre défis. Ce petit échantillon ne suffit pas pour isoler l’apport de l’historique.')
p('La moyenne généraliste sur les huit fins de cycle vaut 91,23 % contre 75,10 %. Hors pilote, elle vaut 88,46 % contre 74,60 %. Le programme de fin de cycle 7 réunit les six règles fixes vérifiées. Son échec partiel sur la nouvelle table demeure.')
note('Le rejeu indépendant retrouve les 44 relevés, y compris les trois du cycle 8 en cours. Les calculs de moyenne du tableau utilisent uniquement les huit cycles terminés.')
new('Le travail réel des deux cœurs','17    Coût et efficacité','La V2 et la V1 proposent autant de candidats. La V2 écarte la plupart des spécialistes après une seule épreuve.')
ca,cb=[v/1e6 for v in P['clocks']]
b.stats([('temps de recherche V2',fmt(ca,2)+' s'),('temps de recherche V1',fmt(cb,2)+' s'),('réduction observée',pc(100*(1-ca/cb),1))])
table(['Grandeur à la coupure','A, V2','B, V1'],[
['Nouveaux candidats, fondateurs compris',*[fmt(q['births']) for q in HW['arms']]],
['Évaluations et réexamens',*[fmt(q['evals']) for q in HW['arms']]],
['Microsecondes par nouvelle proposition',*[fmt(P['clocks'][k]/HW['arms'][k]['births'],1) for k in range(2)]],
['Relances locales',*[fmt(q['restarts']) for q in HW['arms']]],
['Pile utilisée, dernier démarrage',*[fmt(v)+' o' for v in HW['stack_used']]],
['Empreinte du test de 128 générations',*[f'{x:08x}' for x in HW['bench_crc']]]],[54,23,23],(1,2),9.4,6)
h('Ce qui est chronométré')
p('Le firmware additionne le temps passé dans la recherche de chaque cœur, y compris les variations, les contrôles de sélection et les réévaluations. Les mesures d’avant et après le redémarrage sont additionnées. Le benchmark initial, les audits communs, l’attente de l’autre cœur et les sauvegardes sont exclus.')
p('Chaque lot complet contient 32 épisodes parallèles par mot machine. Le calcul spécialisé traite moins d’épreuves. Chaque complétion d’une table compte comme une proposition et le calcul des signatures est inclus dans le temps de recherche. Le rapport de temps ne mesure ni les joules consommés ni une accélération intégrale de la carte.')
h('Une limite pratique de l’expérience appariée')
p('Les deux cœurs se synchronisent. B fixe donc l’essentiel du rythme réel. Le temps disponible sur A ne sert pas à lui offrir des candidats de plus. Au dernier audit, les deux branches ont été soumises aux mêmes exemples réservés.')
small('Périmètre   /   génération 264 116, soit huit cycles et 1 972 générations. Source des durées cumulées   /   physical/paused.json et physical/cut/status.json, champ engine_us.')
new('Sauvegarder et restaurer sans mélange','18    État persistant','La V1 a été figée au point de reprise n° 58. Deux images distinctes restent disponibles sur le PC et le Pi, celle de la V1 complète et la copie MicroPython antérieure à DARWIN.')
h('Carte de la mémoire flash du Pico')
x=M;y=b.y+3
for width,tone in [(B/8,INK),(B/8,GREEN),(B*3/4,'#B2D3C5')]:
    b.rect(x,y,width-1,26,tone);x+=width
for pos,label in [(0,'0'),(.125,'512 Kio'),(.25,'1 Mio'),(1,'4 Mio')]:
    b.t(M+pos*B,y+39,label,8.1,'Mono',SUB,'right' if pos==1 else 'left')
b.y=y+53
table(['Plage','Usage'],[['0 à 512 Kio','Programme V2 de 333 104 octets, vérifié par picotool après écriture.'],['512 Kio à 1 Mio','Quatre emplacements V2 de 128 Kio. Image de reprise de 100 456 octets.'],['1 à 4 Mio','Les 24 emplacements de la V1 restent réservés. Aucun accès en écriture de la V2 dans cette zone.']],[26,74],size=9.4,pad=5)
h('Intégrité de la V1')
p('À la génération 22 892 368, la V1 suspendue a été copiée, puis redémarrée. Les compteurs, les deux populations exposées et le CRC 2e8917a5 ont été retrouvés. Les 24 emplacements de la copie ont été relus. La base SQLite arrêtée passe son contrôle d’intégrité. Les 3 495 relevés, 674 décisions, 55 records, 2 exports et 57 fichiers de reprise ont été vérifiés.')
h('Reprise physique de la V2')
p('À la génération 47 356, une pause a créé l’image n° 2. Un redémarrage commandé a retrouvé son CRC 2c8763e6. La reprise a créé l’image n° 3. Après les 56 octets de métadonnées du laboratoire, les deux charges utiles sont identiques, bibliothèque comprise. Le rejeu depuis la pause retrouve les 34 relevés suivants.')
note('Les 836 positions de coupure ont été simulées sur une mémoire NOR. Le test réel est un redémarrage contrôlé. Aucune coupure électrique sauvage n’a été provoquée. Une panne peut faire perdre les progrès depuis la dernière écriture.')
small('Retour V1   /   v2/migrate.py restore-v1-paused sauvegarde V2, remet seulement le programme V1 et son observateur, puis laisse V1 en pause. Le retour complet après migration n’a pas été déclenché.')
new('État du déploiement et limites','19    Exploitation','Le Pico évolue sans le PC et sans service distant tant qu’il reste alimenté. Le Pi observe, archive et demande les confirmations de fin de cycle. La boucle de recherche n’attend pas une connexion USB.')
h('Relevé de référence du 17 décembre 2026')
table(['Indicateur','Mesure observée'],[
['Pico et firmware','Pico 2 W, RP2350 à 150 MHz, firmware 2.0.0, LED active.'],
['État à '+stamp(U['now']),f"En évolution, génération {fmt(HW['gen'])}, {fmt(HW['boots'])} démarrages, durée cumulée de {span(HW['uptime_ms'])}."],
['Reprise','4 images valides sur 4. Dernière image n° 4 à la génération 264 112, CRC 1e14d2db.'],
['Mémoire du Pico',f"{fmt(HW['ram_static'])} octets statiques sur 520 Kio. Les deux piles sont limitées à 4 096 octets chacune."],
['Observatoire',U['release']+', actif et activé au démarrage. Aucun trou, défaut d’archive ou incident de sauvegarde au relevé.'],
['Raspberry Pi 3 A+',f"{fmt(U['host']['rss']/1024,2)} Mio résidents pour le service, {fmt(U['host']['available']/1024,1)} Mio disponibles, {fmt(U['host']['temp'],1)} °C. Aucun service en échec au contrôle."],
['Archives et son','Trois généralistes exportés et relus. Le contrôleur confirme les trois séquences GP18. L’audibilité n’a pas été contrôlée.']],[32,68],size=9.3,pad=5)
h('Stockage et continuité')
p('Le relevé des deux bases, des copies et des répertoires techniques donne environ 36,2 Mo pour DARWIN, dans les 3 Go réservés. La base V2 est plafonnée à 384 Mio avec rotation des relevés et des sauvegardes. La base V1 reste séparée. Le service existant garde sa limite de 7 % d’un cœur et 52 Mio de mémoire.')
p('Les sauvegardes automatiques sont programmées toutes les 30 minutes en fonctionnement. Le dernier enregistrement de cette fenêtre a été demandé manuellement. Sans observateur, le Pico conserve les 12 derniers relevés et ses images de reprise. Une longue interruption de collecte peut donc laisser des trous.')
note('Cette fenêtre documente le fonctionnement et la reprise observés. Elle ne mesure pas l’endurance sur plusieurs mois, l’usure effective des quatre emplacements ou l’absence de tout effet sur les autres services.')
end=read(R/'exit/last.json')
assert end['online'] and end['status']['seq']==5 and end['status']['slot']==0 and not end['errors'] and not end['gaps']
small(f"Contrôle ultérieur à {stamp(end['now'])}   /   15 cycles terminés, génération {fmt(end['status']['gen'])}. La cinquième image, vérifiée à la génération 493 484, a réutilisé le premier emplacement. Aucun trou de collecte. Les analyses précédentes restent arrêtées au huitième cycle complet.")
new('Reproduire les résultats','20    Annexe technique','L’archive de reproduction contient le code C, les scripts Python, les relevés physiques, les images de reprise V2 et les campagnes PC. Les secrets, la base privée V1 et l’image complète du Pico restent dans la sauvegarde locale.')
h('Contrôle hors ligne')
b.code('python verify.py\npython tools/native.py --cc clang --v2 --test\npython v2/confirm.py --deep --cut\npython v2/analyse.py\npython v2/effects.py')
p('Python 3.12 et un compilateur C11 suffisent pour ces contrôles. Le premier vérifie le manifeste, les volumes et les calculs essentiels. Le test approfondi reconstruit les jeux de données dans un interpréteur Python indépendant, puis compare les résultats à la sortie du moteur natif et aux données publiées de la V1.')
h('Régénérer les simulations dans une deuxième extraction')
b.code('python v2/replicate.py\npython v2/replicate.py --extra\npython v2/analyse.py\npython v2/effects.py')
p('Chaque graine est obtenue par les quatre premiers octets du SHA-256 de DARWIN/V2/replication/i en ASCII, lus en petit-boutiste pour i de 0 à 23. Les variantes 0, 1, 2, 4 et 8 désignent le moteur complet, puis le retrait de l’historique spectral, de l’assemblage, des écritures proposées ou de la protection temporelle.')
h('Empreintes SHA-256')
for label,digest in [('Programme V2',V['firmware']),('Paquet de l’observatoire V2',V['release']),('Image complète V1 de 4 Mio',F['flash']),('Archive des données arrêtées de la V1',F['db'])]:
    b.t(M,b.y+9,label,9.0,'Strong',SUB);b.y+=14
    b.t(M,b.y+9,digest,8.6,'Mono',GREEN);b.y+=20
small('La V1 d’origine est également conservée sous forme de dépôt Git autonome, révision b5daa15defac787ab9e357d902bc5ecdd72498fa. La construction du firmware nécessite le SDK Pico. Les essais PC ne communiquent avec aucune carte.')
new('Les sept problèmes du laboratoire','21    Annexe expérimentale','Chaque circuit reçoit cinq bits d’observation et trois bits d’identité de tâche. Les quatre bits internes valent zéro au début de chaque épisode. Une sortie binaire est produite avant la mise à jour simultanée des registres.')
table(['N°','Épreuve','Réponse demandée et précautions'],[
['0','Logique','X4 choisit entre la parité de X0 et X1 et celle de X2 et X3. Le domaine comporte 32 configurations.'],
['1','Rappel','Après une écriture initiale à chaque adresse, le circuit doit retrouver la valeur à l’adresse de lecture. La fréquence des écritures passe de 1/4 à 1/16.'],
['2','Prédiction','Le prochain symbole vaut le précédent XOR le produit logique du symbole courant et de la commande. Au test, la commande est plus souvent active.'],
['3','Adaptation','Le symbole est inversé selon une polarité cachée. Le programme voit la réponse précédente. La probabilité de bascule passe de 1/16 à 1/4.'],
['4','Choix différé','Après la présentation des deux gains futurs, choisir le côté qui maximise le gain immédiat plus deux fois le gain futur après un éventuel échange. Les égalités sont exclues.'],
['5','Analogie','Transposer une relation entre deux paires de bits avec un bit de référence. La règle équivaut à la parité des cinq entrées.'],
['6','Défi inédit','À chaque cycle, une fonction équilibrée des cinq entrées remplace la précédente. Les permutations, polarités et sous-fonctions varient.']],[7,23,70],(0,),9.6,5.5)
h('Séparation entre choix et mesure')
p('Le programme ne lit ni cible courante ni fichier, compteur, graine ou périphérique. Les cibles sont accessibles au moteur de notation. Pour les tâches statiques, le moteur masque huit étiquettes avant l’induction. Les scores rapportés sur le jeu normal sont recalculés après sélection, même lorsque le candidat a été choisi avec les variantes temporelles V2.')
p('Les 44 relevés de la carte contiennent 704 programmes de tête, répétitions comprises. Un interpréteur Python reconstruit les prédictions d’entraînement, les deux audits et le test sans mémoire. La branche B reproduit également les 44 relevés de la branche héritante publiée, une fois ses identifiants normalisés.')
small('Code de référence   /   core/tasks.c, core/vm.c, tools/replay.py et research/exhaustive.py. La comparaison des états et des relevés est réalisée dans v2/confirm.py.')
new('Ce que cette expérience établit','22    Conclusion et références','DARWIN V2 construit un répertoire de mécanismes réutilisables. L’évolution sélectionne des circuits et accumule des régularités utiles. La limite la plus nette apparaît quand la structure des tâches change.')
p('La réduction des pertes chez les spécialistes, la progression du nombre de règles vérifiées et le contrôle sans historique appuient une accumulation mesurable. La stagnation tardive et les régressions du généraliste empêchent de conclure à une croissance ouverte de l’intelligence.')
p('Une suite probante consisterait à figer le système avant de définir de nouvelles familles de tâches. Il faudrait mesurer à nouveau le transfert, laisser le moteur choisir comment associer les modules sans identifiant de tâche et contrôler les remplacements sur des contre-exemples gardés hors entraînement.')
h('Repères scientifiques et techniques')
for a,url,desc in [
('[1] Mouret et Clune, 2015. Illuminating search spaces by mapping elites','https://arxiv.org/abs/1504.04909','Les archives de qualité et de diversité motivent la conservation de circuits utiles selon plusieurs caractéristiques.'),
('[2] Ellis et al., 2020. DreamCoder','https://arxiv.org/abs/2006.08381','L’apprentissage de bibliothèques de programmes inspire le réemploi. DARWIN n’implémente pas le modèle bayésien de DreamCoder.'),
('[3] Stanley et Miikkulainen, 2002. Evolving Neural Networks Through Augmenting Topologies','https://nn.cs.utexas.edu/?stanley%3Aec02=','La protection des innovations et la croissance progressive motivent l’ouverture des registres. Les circuits de DARWIN sont booléens.'),
('[4] O’Donnell, 2021. Analysis of Boolean Functions','https://arxiv.org/abs/2105.10386','La représentation des fonctions par des parités sert de base à la description spectrale. Le classement proposé ici est une heuristique.'),
('[5] Lopez-Paz et Ranzato, 2017. Gradient Episodic Memory for Continual Learning','https://arxiv.org/abs/1706.08840','Les mesures de transfert et d’oubli inspirent la séparation des effets. Aucune mise à jour par gradient n’est utilisée.'),
('[6] Real et al., 2020. AutoML-Zero','https://proceedings.mlr.press/v119/real20a.html','La recherche de règles d’apprentissage à partir de primitives souligne l’importance des biais introduits par les opérateurs.'),
('[7] Raspberry Pi. Fiche technique Pico 2 et Pico 2 W','https://www.raspberrypi.com/products/raspberry-pi-pico-2/','Capacité de la mémoire et fréquence nominale. Les temps, les contrôles et les scores viennent des expériences locales.')]:
    b.link(a,url,desc)
b.save()
