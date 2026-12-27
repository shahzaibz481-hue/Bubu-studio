import asyncio,json,re,subprocess,sys,edge_tts,torch,soundfile as sf
from difflib import SequenceMatcher as SM
from transformers import Wav2Vec2ForCTC, Wav2Vec2FeatureExtractor
from huggingface_hub import hf_hub_download
M="facebook/wav2vec2-lv-60-espeak-cv-ft"; fx=Wav2Vec2FeatureExtractor.from_pretrained(M); m=Wav2Vec2ForCTC.from_pretrained(M).eval(); vocab={v:k for k,v in json.load(open(hf_hub_download(M,"vocab.json"))).items()}
part=int(sys.argv[1]); P=json.load(open("pairs.json")); V={"asad":("ur-PK-AsadNeural",0),"salman":("ur-IN-SalmanNeural",0),"madhur":("hi-IN-MadhurNeural",1),"andrew":("en-US-AndrewMultilingualNeural",1),"brian":("en-US-BrianMultilingualNeural",1)}
norm=lambda s: re.sub(r"[ˈˌːˑ ʰʱ̪̩̃\-_\n()a-z]*?(?=x)x","",s)
def clean(s): 
    s=re.sub(r"\(.*?\)","",s); s=re.sub(r"[ˈˌːˑ\sʰʱ̪̩̃ʲ\-_]","",s)
    for a,b in (("ʈ","t"),("ɖ","d"),("ɾ","r"),("ɽ","r"),("ɹ","r"),("ʋ","v"),("w","v"),("ɦ","h"),("ɛ","e"),("æ","e"),("ɔ","o"),("ʊ","u"),("ɪ","i"),("ʌ","ə"),("ɐ","ə"),("ɑ","a"),("ɒ","a"),("ɜ","ə"),("ɡ","g"),("q","k"),("ɳ","n"),("ŋ","n"),("c","tʃ"),("ɟ","dʒ")): s=s.replace(a,b)
    return s
for i,(u,h) in enumerate(P):
    if i%10!=part or i>=40: continue
    ref=clean(subprocess.run(["espeak-ng","-q","--ipa","-v","hi",h],capture_output=True,text=True).stdout); row={}
    for n,(v,k) in V.items():
        ok=0
        for t in range(3):
            try: asyncio.run(edge_tts.Communicate([u,h][k],v,rate="-3%").save("a.mp3")); ok=1; break
            except Exception as e: err=e
        if not ok: row[n]=("FAIL",""); continue
        subprocess.run("ffmpeg -v error -y -i a.mp3 -ar 16000 -ac 1 a.wav",shell=True,check=True); a,_=sf.read("a.wav",dtype="float32")
        with torch.no_grad(): ids=m(fx(a,sampling_rate=16000,return_tensors="pt").input_values).logits[0].argmax(-1).tolist()
        out=[];last=None
        for x in ids:
            if x!=last and vocab[x] not in("<pad>","|","<s>","</s>"): out.append(vocab[x])
            last=x
        g=clean("".join(out)); row[n]=(round(SM(None,ref,g,autojunk=False).ratio(),3),"".join(out))
    print("PAIR",json.dumps({"i":i,"u":u,"ref":ref,**row},ensure_ascii=False),flush=True)
