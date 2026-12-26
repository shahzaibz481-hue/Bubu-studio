import json,sys,subprocess,re; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'v2'); from documentary_v2 import storyboard as B, voice, sound_mix as M, composer as C, media_checks as K
p=json.load(open('v2/data/doc_v2/packs/krakatoa-loudest-sound.json')); o=Path('out'); o.mkdir()
for name,mode,sec in [('main','main',p['chapters'])]+[(f'short-{i}','short',[s]) for i,s in enumerate(p['shorts'],1)]:
    d=o/name; n=B.narrate(sec,mode,d,voice.say); v=B.layout(sec,mode,n)
    sp=sum(k['duration'] for c in n['clips'] for k in c); w=sum(len(x['ur'].split()) for x in v['lines'])
    print('PLAN',name,'rate',n['rate'],'total',round(v['duration'],1),'words/min overall',round(w*60/v['duration']),'while speaking',round(w*60/sp),v['voice_engines'],flush=True)
    M.voice_track([(x['start'],d/x['wav']) for x in v['lines']],v['duration'],d/'voice.wav')
    short=mode=='short'; mu=C.play(v['duration'],p['category_slug'],v['chapter_starts'][1:],f"{p['id']}:{name}",short,d); M.write_wav(d/'fx.wav',M.score(v['duration'],p['category_slug'],[],[],[],1.0,notes=mu is None)); M.mix(d/'voice.wav',d/'fx.wav',d/'mix.wav',mu)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(d/'mix.wav'),'-b:a','192k',f'out/{name}.mp3'],check=True)
    print('CLEAR',name,K.narration_clarity(d/'voice.wav',' '.join(x['ur'] for x in v['lines'])),flush=True)
from faster_whisper import WhisperModel
m=WhisperModel('small',compute_type='int8')
for x in B.layout(p['chapters'],'main',{'clips':[[{'duration':1,'engine':'','marks':[]} for _ in c['lines']] for c in p['chapters']],'rate':0})['lines']:
    s,_=m.transcribe(f"out/main/{x['wav']}",language='ur'); print('HEARD',x['ur'],'=>',' '.join(t.text for t in s),flush=True)
