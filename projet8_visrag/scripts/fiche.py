"""Composition de la fiche de lecture du projet 8, en deux pages A4."""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
import subprocess

root=Path(__file__).resolve().parents[1]
out=root/'rapport'/'fiche_lecture_VisRAG.pdf'
out.parent.mkdir(exist_ok=True)
W,H=A4
L=44
R=W-L
B=R-L
for name,family,style in [('Sans','Noto Sans','Regular'),('Bold','Noto Sans','Bold'),('Serif','Noto Serif','Bold'),('It','Noto Sans','Italic')]:
    fn=subprocess.check_output(['fc-match','-f','%{file}',family+':style='+style],text=True)
    pm.registerFont(TTFont(name,fn))
pm.registerFontFamily('Sans',normal='Sans',bold='Bold',italic='It',boldItalic='Bold')
ink='#132C43'
body='#203647'
teal='#006963'
gray='#485F72'
soft='#E9F4F1'
steel='#506981'
line='#C9D6DC'
paper='https://proceedings.iclr.cc/paper_files/paper/2025/file/3640a1997a4c9571cea9db2c82e1fc35-Paper-Conference.pdf'
code='https://github.com/OpenBMB/VisRAG/tree/56f9785bf8385bce0c220f19ba7c82ddddc89ba0'
c=Canvas(str(out),pagesize=A4,invariant=1)
c.setTitle('VisRAG — Fiche de lecture scientifique | Projet 8')
c.setAuthor('SupNum · Master 2 · Projet 8')
def label(x,y,t,size=9,font='Sans',color=gray,right=False):
    c.setFillColor(HexColor(color))
    c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,H-y,t)
def rule(y,x=L,r=R,color=line,width=.65):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width)
    c.line(x,H-y,r,H-y)
def rect(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def para(y,t,x=L,w=B,size=10.35,lead=15.2,color=body):
    p=Paragraph(t, ParagraphStyle('fiche',fontName='Sans',fontSize=size,leading=lead,textColor=HexColor(color),splitLongWords=False))
    _,h=p.wrap(w,1000)
    p.drawOn(c,x,H-y-h)
    return y+h
def header(n):
    label(L,36,'SUPNUM    /    MASTER 2     •     LLM ET IA GÉNÉRATIVE',8.5,'Bold',teal)
    label(R,36,'FICHE DE LECTURE     /     PROJET 08',8.5,'Bold',ink,True)
    rule(46,color=teal,width=1.25)
    rule(796)
    label(L,813,'Yu et al.  (2025)     /     VisRAG     /     ICLR',8.4,'Sans',gray)
    label(R,813,f'{n}   /   2',9,'Bold',teal,True)
def heading(y,title):
    label(L,y,title,14.2,'Serif',ink)
def tag(y,t):
    label(L,y,t,8.6,'Bold',teal)
header(1)
label(L,86,'VisRAG',30,'Serif',ink)
label(L,112,'Que perd-on en convertissant une page en texte ?',16,'Bold',teal)
y=para(127,'<b>Shi Yu, Chaoyue Tang, Bokai Xu, Junbo Cui et al.</b> (2025). <i>VisRAG: Vision-based Retrieval-Augmented Generation on Multi-modality Documents.</i> International Conference on Learning Representations (ICLR).',size=9.4,lead=13.3,color=gray)
rule(y+12)
y+=38
heading(y,'Une erreur peut survenir à deux étapes')
y=para(y+10,'Un système de génération augmentée par recherche (RAG) doit retrouver la page utile puis y lire la réponse. La reconnaissance optique de caractères (OCR) peut omettre un titre et faire manquer la page. Elle peut aussi conserver tous les chiffres d’un graphique en perdant leur lien avec la légende. La page est alors bien classée, mais la réponse peut être fausse.')
y=para(y+9,'Les auteurs demandent si un modèle vision-langage peut exploiter directement les pages pour améliorer ces deux étapes. VisRAG conserve l’image de la page jusqu’à la génération de la réponse.')
y+=23
heading(y,'Deux parcours pour une même question')
y+=13
rect(L,y,B,86,soft)
for x,t in [(L+12,'CHAÎNE'),(L+108,'REPRÉSENTATION'),(L+266,'RECHERCHE'),(L+386,'LECTURE')]:
    label(x,y+16,t,8,'Bold',teal)
for j,(m,a,b,d) in enumerate([('Text-RAG','Texte issu de l’OCR','Vecteur textuel','Texte extrait'),('VisRAG','Image de la page','Vecteur visuel','Page originale')]):
    z=y+40+j*27
    for x,t in [(L+12,m),(L+108,a),(L+266,b),(L+386,d)]:
        label(x,z,t,9.4,'Bold' if x==L+12 else 'Sans',ink)
    if j==0: rule(z+9,L+12,R-12,'#B8D4CF')
y+=102
tag(y,'RECHERCHE   /   VisRAG-Ret')
y=para(y+7,'Le modèle MiniCPM-V 2.0 encode séparément la question écrite et chaque page en image. Il combine les états de la dernière couche par une moyenne pondérée selon la position. Avec le masque causal, les derniers jetons voient davantage de contexte et reçoivent plus de poids. Le modèle classe les pages par similarité cosinus entre vecteurs de 2&#160;304 dimensions.')
y+=20
tag(y,'GÉNÉRATION   /   VisRAG-Gen')
y=para(y+7,'Pour un modèle limité à une image, les auteurs juxtaposent les pages ou produisent une réponse par page et combinent la confiance du générateur avec le score de recherche. Un modèle capable de traiter plusieurs images reçoit directement les pages sélectionnées. Les générateurs sont utilisés sans entraînement supplémentaire.')
y+=24
heading(y,'Protocole de l’article')
y=para(y+9,'Les auteurs entraînent le moteur de recherche par apprentissage contrastif sur des paires question–page issues de jeux annotés et de PDF enrichis de questions synthétiques. Ils évaluent six jeux de données, dont ChartQA, DocVQA et SlideVQA. Ils filtrent les questions ambiguës hors contexte et comparent aussi les lecteurs en leur fournissant directement la page de référence. Pour certaines réponses numériques, ils tolèrent un écart relatif de 5 %.')
y=para(y+9,'<b>Résultat global.</b> Sur ces six jeux, l’exactitude moyenne passe de 37,97 % à 53,32 % avec MiniCPM-V 2.6, soit un gain de 15,35 points. Avec GPT-4o, elle passe de 43,54 % à 52,44 % (figure 1).')
assert y<768
print('page 1, fin du corps',y)
label(L,778,'Repères dans l’article   § 3 et 4, figures 1 et 2, tableaux 1 à 3, annexes A et F.',8.6,'Sans',gray)
c.showPage()
header(2)
label(L,86,'Où se situe le gain ?',23,'Serif',ink)
y=para(103,'<b>Sur InfographicsVQA, l’écart se creuse surtout à la lecture.</b> Avec MiniCPM-V 2.6 et une seule page retenue, VisRAG retrouve 18 pages utiles de plus, mais aboutit à 189 réussites supplémentaires combinant bonne page et bonne réponse.',size=10.5,lead=15.3)
y+=19
tag(y,'FIGURE 3 RECOMPOSÉE    /    718 QUESTIONS PAR MÉTHODE')
y+=10
for i,(name,n,m) in enumerate([('Page correcte au premier rang',552,570),('Page correcte et réponse exacte',178,367)]):
    z=y+i*72
    label(L,z+12,name,10,'Bold',ink)
    for j,(text,val,clr) in enumerate([('Text-RAG',n,steel),('VisRAG',m,teal)]):
        t=z+23+19*j
        label(L,t+9,text,9,'Bold',clr)
        rect(L+69,t,B-190,10,'#E6ECEF')
        rect(L+69,t,(B-190)*val/718,10,clr)
        label(R-55,t+9,f'{val} / 718',8.8,'Sans',gray,True)
        label(R,t+9,('%.1f %%'%(100*val/718)).replace('.',','),9.8,'Bold',clr,True)
y+=144
rule(y)
y=para(y+10,'Parmi les pages correctement retrouvées, le lecteur répond juste dans <b>178 cas sur 552 (32,2 %)</b> avec le texte et <b>367 sur 570 (64,4 %)</b> avec l’image. Ces taux, recalculés à partir de la figure 3, portent sur deux sous-ensembles différents. Pour isoler l’effet de la lecture, il faut fournir aux deux lecteurs les mêmes pages de référence.')
y+=24
heading(y,'Résultats et limites de la comparaison')
y=para(y+10,'<b>Recherche.</b> Sur les six jeux, en entraînement dans le domaine, VisRAG-Ret obtient un MRR@10 moyen de 77,91 % contre 74,78 % pour MiniCPM avec OCR. Cet indicateur favorise une première page pertinente bien classée. Le rappel à dix pages atteint respectivement 92,20 % et 87,83 % (tableaux 2 et 6). Sur ChartQA, le texte reste devant en MRR@10 (77,74 % contre 76,63 %).')
y=para(y+9,'<b>Qualité de l’extraction.</b> Dans l’exemple de l’annexe F, les deux systèmes trouvent la bonne infographie. Après extraction, le lecteur attribue à l’Europe les 49 % de l’Amérique du Nord. Sur l’image, il lit correctement 53 %. Le choix de l’OCR compte aussi. Avec MiniCPM, le MRR@10 moyen passe de 66,13 % avec Tesseract à 74,78 % avec PP-OCR et fusion des zones proches (tableau 5).')
y=para(y+9,'<b>Coût.</b> Sur PlotQA, les auteurs mesurent 121 ms par page pour VisRAG et 312 ms pour la chaîne OCR, dont 284 ms de reconnaissance. La recherche en ligne dure 54 ms dans les deux cas. Ces temps dépendent du matériel et excluent la génération (annexe H).')
y+=24
heading(y,'Conséquences pour le projet 8')
y=para(y+9,'Nous comparerons les deux chaînes sur les mêmes 30 questions, puis nous imposerons la bonne page pour diagnostiquer les erreurs de lecture. Les PDF natifs, scannés et bilingues français–arabe seront analysés séparément. Avec Tesseract, E5 et un lecteur commun plus petit, les écarts observés dépendront aussi de la langue, de la qualité de l’OCR et des modèles retenus. ')
assert y<739
print('page 2, fin du corps',y)
rule(745)
para(754,f'<b>Sources</b>     <link href="{paper}" color="{teal}"><u>Article intégral, ICLR 2025</u></link>      /      <link href="{code}" color="{teal}"><u>Code OpenBMB, révision 56f9785</u></link>',size=8.8,lead=12)
para(773,'Rédaction et mise en page assistées par IA générative. Les mesures présentées proviennent de l’article.',size=8.1,lead=11,color=gray)
c.showPage()
c.save()
