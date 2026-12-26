import asyncio,json,subprocess,edge_tts,torch,soundfile as sf
from pron import for_voice
from transformers import Wav2Vec2ForCTC, Wav2Vec2FeatureExtractor
from huggingface_hub import hf_hub_download
M="facebook/wav2vec2-lv-60-espeak-cv-ft"; fx=Wav2Vec2FeatureExtractor.from_pretrained(M); m=Wav2Vec2ForCTC.from_pretrained(M).eval(); vocab={v:k for k,v in json.load(open(hf_hub_download(M,"vocab.json"))).items()}
for t in ["یہ سولہ سو دو کی ایک company تھی۔","سولہ سو انیس میں اس نے Jakarta پر قبضہ کیا۔","پھر سترہ سو اسی میں Britain کے ساتھ جنگ ہوئی۔","لیکن وہ company بند ہو گئی۔","اس کی راکھ اسی کلومیٹر اوپر جا چکی تھی۔","یہ ہے Mohenjo-daro۔","پانچ دسمبر انیس سو چودہ کو وہ نکلے۔"]:
  for lab,x in (("old",t),("new",for_voice(t))):
    asyncio.run(edge_tts.Communicate(x,"ur-PK-AsadNeural").save("a.mp3")); subprocess.run("ffmpeg -v error -y -i a.mp3 -ar 16000 -ac 1 a.wav",shell=True,check=True); a,_=sf.read("a.wav",dtype="float32")
    with torch.no_grad(): ids=m(fx(a,sampling_rate=16000,return_tensors="pt").input_values).logits[0].argmax(-1).tolist()
    out=[];last=None
    for i in ids:
      if i!=last and vocab[i] not in("<pad>","|","<s>","</s>"): out.append(vocab[i])
      last=i
    print("LINE",lab,x,"["+" ".join(out)+"]",flush=True)
