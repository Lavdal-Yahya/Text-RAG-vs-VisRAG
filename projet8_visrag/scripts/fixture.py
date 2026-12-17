"""Three fictional pages for testing index integrity. Never use as test-set data."""
from pathlib import Path
import fitz

QUERIES=[
    ('À quelle heure ouvre la bibliothèque universitaire ?',1),
    ('Quelle quantité de pluie est tombée en août ?',2),
    ('À quelle heure part le bus pour le marché ?',3),
    ('متى تنطلق الحافلة إلى السوق؟',3),
]

def create(folder):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    doc=fitz.open()
    for i,(title,subtitle,values,unit) in enumerate([
        ('Bibliothèque universitaire','Prêt de livres et salle de lecture',
         [('Ouverture','08 h 30'),('Fermeture','18 h 00'),('Durée du prêt','14 jours')],'Services aux étudiants'),
        ('Pluie et précipitations','Station météo • Saison des pluies',
         [('Juillet','42 mm'),('Août','97 mm'),('Septembre','61 mm')],'Hauteur de pluie mensuelle'),
        ('Horaires des bus','Transport urbain • Ligne 7',
         [('Gare routière','07 h 15'),('Marché','09 h 40'),('Port','11 h 05')],'Départs vers chaque destination')
    ]):
        p=doc.new_page(width=595,height=842)
        def text(y,t,x=55,sz=16,bold=False,color=(.08,.19,.28)):
            p.insert_text((x,y),t,fontname='hebo' if bold else 'helv',fontsize=sz,color=color)
        text(56,'PROJET 08    /    TEST TECHNIQUE',sz=11,bold=True,color=(0,.4,.4))
        p.draw_line((55,70),(540,70),color=(0,.4,.4),width=1.5)
        text(145,title,sz=30,bold=True)
        text(185,subtitle,sz=19)
        text(273,unit,sz=17,bold=True)
        for k,(a,b) in enumerate(values):
            y=300+k*60
            if k%2==0:p.draw_rect((55,y,540,y+60),fill=(.91,.95,.95),color=None)
            text(y+38,a,x=72,sz=19)
            text(y+38,b,x=407,sz=19,bold=True)
        if i==2:
            p.insert_htmlbox((55,515,540,685),'<div dir="rtl" style="font-size:22pt">مواعيد الحافلات<br/>تنطلق الحافلة إلى السوق في الساعة التاسعة وأربعين دقيقة صباحا.</div>')
        text(790,'Données fictives, hors corpus expérimental',sz=11)
        text(790,str(i+1),x=525,sz=11)
    output=folder/'controle.pdf'
    doc.save(output,deflate=True,garbage=4,no_new_id=True)
    doc.close()
    return output

if __name__=='__main__':print(create('.runtime/fixture'))
