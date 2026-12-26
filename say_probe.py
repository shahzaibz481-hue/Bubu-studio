import asyncio, json, subprocess, sys, edge_tts, torch, soundfile as sf
from transformers import Wav2Vec2ForCTC, Wav2Vec2FeatureExtractor
from huggingface_hub import hf_hub_download
M="facebook/wav2vec2-lv-60-espeak-cv-ft"; fx=Wav2Vec2FeatureExtractor.from_pretrained(M); m=Wav2Vec2ForCTC.from_pretrained(M).eval()
vocab={v:k for k,v in json.load(open(hf_hub_download(M,"vocab.json"))).items()}
part,parts=int(sys.argv[1]),int(sys.argv[2]); W=json.load(open(sys.argv[3])); jobs=[("en",w,w) for w in W.get("en",[])]+[("num",w,w) for w in W.get("num",[])]+[("extra",k,c) for k,v in W.get("extra",{}).items() for c in v]
async def tts(text,out):
    marks=[]
    with open(out,"wb") as f:
        async for c in edge_tts.Communicate(text,"ur-PK-AsadNeural",boundary="WordBoundary").stream():
            if c["type"]=="audio": f.write(c["data"])
            elif c["type"]=="WordBoundary": marks.append((c["offset"]/1e7,(c["offset"]+c["duration"])/1e7,c["text"]))
    return marks
def ref(w): return subprocess.run(["espeak-ng","-q","--ipa","-v","en-us",w],capture_output=True,text=True).stdout.strip()
for i,(k,w,c) in enumerate(jobs):
    if i%parts!=part: continue
    for t in range(4):
        try: marks=asyncio.run(tts(f"یہ لفظ {c} ہے۔","a.mp3")); break
        except Exception as e: err=e; marks=None
    if marks is None: print("SAY",k,w,c,"ERR",err); continue
    subprocess.run("ffmpeg -v error -y -i a.mp3 -ar 16000 -ac 1 a.wav",shell=True,check=True); a,_=sf.read("a.wav",dtype="float32")
    with torch.no_grad(): ids=m(fx(a,sampling_rate=16000,return_tensors="pt").input_values).logits[0].argmax(-1).tolist()
    s=marks[2][0]-.04; e=marks[-1][0]+.02; out=[]; last=None
    for n,x in enumerate(ids):
        if x!=last and vocab[x] not in("<pad>","|","<s>","</s>") and s<=n*.02+.0125<=e: out.append(vocab[x])
        last=x
    print("SAY",k,w,c,"["+" ".join(out)+"]",ref(w) if k!="num" else "",f"{e-s:.2f}",sep="\t",flush=True)
