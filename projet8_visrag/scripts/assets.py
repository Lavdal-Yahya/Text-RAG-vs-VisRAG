"""Fetch and verify the pinned public resources used by the retrieval check."""
from hashlib import sha256, sha1
from pathlib import Path
import json, shutil, subprocess, sys

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.runtime'
MODEL=CACHE/'model'
REPO=CACHE/'VisRAG'
GIT='56f9785bf8385bce0c220f19ba7c82ddddc89ba0'
REV='95ef596df871b606167cb7e4b7215caf1bfdf761'
PAPER='https://proceedings.iclr.cc/paper_files/paper/2025/file/3640a1997a4c9571cea9db2c82e1fc35-Paper-Conference.pdf'
PAPER_SHA='38cc53e73119b291f50c6d53f8f86077e068f5618cd62949184bd8cc0332ef96'
def digest(p,git=False):
    h=sha1(f'blob {p.stat().st_size}\0'.encode()) if git else sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(8*1024**2), b''):
            h.update(block)
    return h.hexdigest()
def ensure(url,path,expected,git,download):
    if not path.is_file() and download:
        path.parent.mkdir(parents=True,exist_ok=True)
        part=path.with_name(path.name+'.part')
        subprocess.run(['curl','-fLsS','--retry','4','--connect-timeout','20','-C','-','-o',str(part),url],check=True)
        if digest(part,git)!=expected:
            raise RuntimeError('Invalid download: '+str(part))
        part.rename(path)
    if not path.is_file() or digest(path,git)!=expected:
        raise RuntimeError('Missing or mismatched: '+str(path))
    print('OK',path.name)
def verify(download=False):
    if download and not REPO.exists():
        REPO.mkdir(parents=True)
        subprocess.run(['git','init','-q',str(REPO)],check=True)
        subprocess.run(['git','-C',str(REPO),'fetch','--depth=1','https://github.com/OpenBMB/VisRAG.git',GIT],check=True)
        subprocess.run(['git','-C',str(REPO),'checkout','--detach',GIT],check=True)
    def git(*args):
        return subprocess.check_output(['git','-C',str(REPO),*args],text=True).strip()
    if git('rev-parse','HEAD')!=GIT or git('status','--porcelain'):
        raise RuntimeError('Expected clean upstream checkout at '+GIT)
    manifest=json.loads((ROOT/'references/VisRAG-Ret.lock.json').read_text())
    if manifest['revision']!=REV: raise ValueError('Wrong revision')
    if download:
        required=0
        for f in manifest['files']:
            path=MODEL/f['name']
            if path.exists(): continue
            part=path.with_name(path.name+'.part')
            required+=max(0,f['size']-(part.stat().st_size if part.is_file() else 0))
        if shutil.disk_usage(ROOT).free < required+2*1024**3: raise RuntimeError('Insufficient free disk space')
        ensure(PAPER,ROOT/'references/VisRAG_ICLR_2025.pdf',PAPER_SHA,False,True)
    for f in manifest['files']:
        name=f['name']
        ensure('https://huggingface.co/openbmb/VisRAG-Ret/resolve/'+REV+'/'+name,MODEL/name,
               f['hash'],f['kind']=='git-blob',download)
if __name__=='__main__':
    verify('--fetch' in sys.argv)
