"""Vérifier hors GPU les fichiers de preuve d'une exécution terminée."""
import argparse
from pathlib import Path
import json
import numpy as np
from assets import GIT, REV, digest
from fixture import QUERIES

def check(folder):
    r=json.loads((folder/'run.json').read_text())
    assert r['technical_pass'] and r['git']==GIT and r['revision']==REV
    assert all(not v for v in r['weight_checks'].values())
    assert r['parameters']==3434965792
    assert r['demo']['dog']>r['demo']['cat']
    assert r['demo']['query']==r['prefix']+'What does a dog look like?'
    assert r['pdf_sha256']==digest(folder/'source/controle.pdf')==digest(folder/'index/controle.pdf')
    ix=folder/'index'
    assert r['index']['sha256']==digest(ix/'reps.npy')
    docs=np.load(ix/'reps.npy',allow_pickle=False)
    queries=np.load(folder/'queries.npy',allow_pickle=False)
    assert docs.shape==(3,2304) and queries.shape==(len(QUERIES),2304)
    for matrix in [docs,queries]:
        assert np.isfinite(matrix).all()
        np.testing.assert_allclose(np.linalg.norm(matrix,axis=1),1,atol=1e-5)
    pages=(ix/'index2img_filename.txt').read_text().splitlines()
    assert pages==r['index']['pages']==[f'controle.pdf_{i}.png' for i in range(3)]
    assert all((ix/file).is_file() for file in pages)
    assert len(r['retrieval'])==len(QUERIES)
    hits=0
    for row,(question,expected),q in zip(r['retrieval'],QUERIES,queries):
        assert row['question']==question and row['expected']==expected
        sims=q.astype(np.float64)@docs.astype(np.float64).T
        np.testing.assert_allclose(sims,row['scores_by_page'],rtol=1e-5,atol=1e-6)
        order=(np.argsort(-sims,kind='stable')+1).tolist()
        assert order==row['ranking'] and row['correct']==(order[0]==expected)
        hits+=int(order[0]==expected)
    assert hits==r['top1_correct']
    print(f'Index et scores vérifiés hors GPU. {hits}/{len(QUERIES)} pages attendues au rang 1, sur des exemples fictifs.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    check(p.parse_args().folder)
