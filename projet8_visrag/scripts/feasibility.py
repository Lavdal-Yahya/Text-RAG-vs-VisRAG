"""VisRAG-Ret smoke test. Use scripts/ret.sh, with local verified dependencies."""
import argparse, difflib, importlib.metadata, json, os, platform, resource, runpy
from pathlib import Path
import subprocess, sys, time, traceback
from datetime import datetime, timezone
import numpy as np
from PIL import Image
import torch
from transformers import AutoTokenizer, AutoModel
import timm
from assets import ROOT, REPO, MODEL, REV, GIT, verify, digest
from fixture import create, QUERIES

DEMO=REPO/'visrag_scripts/demo'
PIPE=DEMO/'visrag_pipeline'
sys.path.insert(0,str(PIPE))
from utils import encode as encode_upstream

def adapted(path, folder, replacements):
    """Change plumbing only. Store the exact diff, keep upstream directory untouched."""
    source=path.read_text()
    changed=source
    for old,new in replacements:
        if changed.count(old)!=1:
            raise RuntimeError('Upstream mismatch: '+old)
        changed=changed.replace(old,new)
    patch=difflib.unified_diff(source.splitlines(True),changed.splitlines(True),
                               fromfile=str(path.relative_to(REPO)),tofile=path.name)
    (folder/(path.stem+'.diff')).write_text(''.join(patch))
    target=folder/path.name
    target.write_text(changed)
    return target

def test(args,folder,r):
    verify()
    r['code_sha256']={p.name:digest(p) for p in sorted((ROOT/'scripts').glob('*')) if p.is_file()}
    r['versions']={pkg:importlib.metadata.version(pkg) for pkg in
                   ('torch','torchvision','transformers','tokenizers','sentencepiece','einops','PyMuPDF',
                    'numpy','Pillow','huggingface-hub','accelerate','safetensors','protobuf','tqdm')}
    r['versions'].update(python=platform.python_version(),timm=timm.__version__,cuda=torch.version.cuda)
    torch.set_num_threads(4)
    torch.manual_seed(42)
    cuda=args.device=='cuda'
    dtype=torch.bfloat16 if cuda else torch.float32
    def sync():
        if cuda:torch.cuda.synchronize()
    def timer(fn,*a):
        sync()
        start=time.perf_counter()
        result=fn(*a)
        sync()
        return result,round(time.perf_counter()-start,5)
    if cuda:
        if not torch.cuda.is_bf16_supported():raise RuntimeError('BF16 unavailable')
        torch.cuda.reset_peak_memory_stats()
        r['gpu']=torch.cuda.get_device_name()
        r['vram_free_start_MiB']=round(torch.cuda.mem_get_info()[0]/2**20)
        r['driver']=subprocess.check_output(['nvidia-smi','--query-gpu=driver_version','--format=csv,noheader'],text=True).strip()
    def load():
        tok=AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True,trust_remote_code=True)
        model,info=AutoModel.from_pretrained(str(MODEL),local_files_only=True,trust_remote_code=True,
                         torch_dtype=dtype,attn_implementation='sdpa',low_cpu_mem_usage=True,output_loading_info=True)
        r['weight_checks']=info
        if any(info.values()):raise RuntimeError(str(info))
        model.eval()
        if cuda:
            # No logits are used by VisRAG_Ret.forward. Keep the unused head on the host.
            model.llm.model.to('cuda')
            model.vpm.to('cuda')
            model.resampler.to('cuda')
            if [k for k,p in model.named_parameters() if not p.is_cuda]!=['llm.lm_head.weight']:
                raise RuntimeError('Unexpected CPU placement')
        return tok,model
    (tok,model),r['load_s']=timer(load)
    r['parameters']=sum(p.numel() for p in model.parameters())
    r['cuda_parameters']=sum(p.numel() for p in model.parameters() if p.is_cuda)
    r['dtype']=str(dtype)
    print('Model loaded:',r['parameters'],'parameters, device',model.device,'dtype',dtype)
    # Run both upstream entry points with the same model, one image at a time.
    demo=adapted(DEMO/'retriever/demo.py',folder,[
        ('model_name_or_path = "openbmb/VisRAG"','model_name_or_path = model_dir'),
        ('tokenizer = AutoTokenizer.from_pretrained(model_name_or_path, trust_remote_code=True)','tokenizer = shared_tokenizer'),
        ('model = AutoModel.from_pretrained(model_name_or_path,torch_dtype=torch.bfloat16, trust_remote_code=True).to("cuda")','model = shared_model'),
        ('script_dir = os.path.dirname(os.path.realpath(__file__))','script_dir = upstream_images'),
        ('embeddings_doc = encode(passages)','import numpy as np\nembeddings_doc = np.concatenate([encode([img]) for img in passages])')])
    shared=dict(shared_tokenizer=tok,shared_model=model,model_dir=str(MODEL),
                upstream_images=str(DEMO/'retriever'))
    demo_ns,r['demo_s']=timer(runpy.run_path,str(demo),shared)
    scores=demo_ns['scores'][0]
    r['demo']=dict(query=demo_ns['queries'][0],cat=float(scores[0]),dog=float(scores[1]),
                   dog_ranked_first=bool(scores[1]>scores[0]))
    if not np.isfinite(scores).all() or not r['demo']['dog_ranked_first']:
        raise RuntimeError('Official dog query check failed')
    source=create(folder/'source')
    r['pdf_sha256']=digest(source)
    index=folder/'index'
    original=(PIPE/'build_index.py').read_text()
    upstream=adapted(PIPE/'build_index.py',folder,[
        (original[original.index("model_path = 'openbmb/VisRAG-Ret'"):],
         'model = shared_model\ntokenizer = shared_tokenizer\nknowledge_base_path = index_path\n'
         'os.makedirs(knowledge_base_path)\nadd_pdfs(input_dir)\n')])
    _,r['build_index_s']=timer(runpy.run_path,str(upstream),dict(shared,input_dir=str(source.parent),index_path=str(index)))
    vectors=np.load(index/'reps.npy',allow_pickle=False)
    names=(index/'index2img_filename.txt').read_text().splitlines()
    if names!=[source.name+'_'+str(i)+'.png' for i in range(3)]:raise RuntimeError(names)
    if vectors.shape!=(3,2304) or not np.isfinite(vectors).all():raise RuntimeError(vectors.shape)
    norms=np.linalg.norm(vectors,axis=1)
    np.testing.assert_allclose(norms,1,atol=1e-5)
    r['index']=dict(shape=list(vectors.shape),norms=norms.tolist(),dtype=str(vectors.dtype),
                    bytes=(index/'reps.npy').stat().st_size,sha256=digest(index/'reps.npy'),pages=names,dpi=200)
    repeated=[]
    for name in names:
        with Image.open(index/name) as img:
            emb=demo_ns['encode']([img.convert('RGB')])
            repeated.append(emb[0])
    repeated=np.stack(repeated)
    r['index']['max_abs_diff_reencode']=float(abs(repeated-vectors).max())
    np.testing.assert_allclose(vectors,repeated,atol=1e-5)
    print('Index integrity:',r['index'])
    prefix=demo_ns['INSTRUCTION']
    r['prefix']=prefix
    r['retrieval']=[]
    def rank(q):
        v=encode_upstream(model,tok,[prefix+q])
        np.testing.assert_allclose(np.linalg.norm(v),1,atol=1e-5)
        sims=(v@vectors.T)[0]
        if not np.isfinite(sims).all():raise ValueError('Invalid score')
        order=np.argsort(-sims,kind='stable')
        np.testing.assert_array_equal(order,np.argsort(-(v@repeated.T)[0],kind='stable'))
        return v,sims,order
    queries=[]
    for question,expected in QUERIES:
        (v,sims,order),duration=timer(rank,question)
        queries.append(v[0])
        item=dict(question=question,expected=expected,ranking=(order+1).tolist(),scores_by_page=sims.tolist(),
                  correct=bool(order[0]+1==expected),seconds=duration)
        r['retrieval'].append(item)
        print(item)
    np.save(folder/'queries.npy',np.stack(queries))
    r['technical_pass']=True
    r['top1_correct']=sum(row['correct'] for row in r['retrieval'])
    r['n_queries']=len(QUERIES)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--device',choices=['cuda','cpu'],default='cuda')
    parser.add_argument('--run',default=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    args=parser.parse_args()
    if Path(args.run).name!=args.run or args.run in ('','.','..'):raise ValueError('Bad run id')
    folder=ROOT/'runs'/args.run
    folder.mkdir(parents=True,exist_ok=False)
    r=dict(start_utc=datetime.now(timezone.utc).isoformat(),device=args.device,git=GIT,revision=REV,
           technical_pass=False,fixture='Synthetic diagnostic, not experimental data')
    try:
        test(args,folder,r)
    except Exception:
        r['error']=traceback.format_exc()
        raise
    finally:
        if torch.cuda.is_initialized():
            r['gpu_peak_allocated_MiB']=round(torch.cuda.max_memory_allocated()/2**20,1)
            r['gpu_peak_reserved_MiB']=round(torch.cuda.max_memory_reserved()/2**20,1)
        r['peak_process_rss_MiB']=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)
        r['end_utc']=datetime.now(timezone.utc).isoformat()
        (folder/'run.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
        print('Results:',folder/'run.json','technical pass:',r['technical_pass'])
if __name__=='__main__':main()
