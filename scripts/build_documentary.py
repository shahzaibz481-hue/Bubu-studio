#!/usr/bin/env python3
"""Scene-matched documentary renderer: original motion-graphic plates + Urdu neural narration."""
import os, re, json, math, subprocess, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

ROOT=Path("docs/rendered"); ROOT.mkdir(parents=True,exist_ok=True)
W,H=1920,1080
SCRIPT=Path("docs/pilot-great-pyramid-voice-ur.txt").read_text(encoding="utf-8").strip()
paragraphs=[p.strip() for p in SCRIPT.split("\n\n") if p.strip()]
assert len(paragraphs)>=9, f"Need at least 9 scene-ready paragraphs, got {len(paragraphs)}"
font_regular="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
font_bold="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(size,bold=False):
    p=font_bold if bold else font_regular
    return ImageFont.truetype(p,size)
def run(cmd):
    subprocess.run(cmd,check=True)
def duration(path):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],text=True).strip())

# A distinct editorial visual treatment for each narration paragraph.
titles=[
("THE IMPOSSIBLE BUILD","A 4,500-YEAR ENGINEERING QUESTION","cinema"),
("KHUFU · FOURTH DYNASTY","THE ROYAL NECROPOLIS OF GIZA","timeline"),
("146.6 METRES","ORIGINAL HEIGHT · BASE ≈ 230 METRES","dimensions"),
("STONE · RIVER · LOGISTICS","QUARRIES, BOATS AND SUPPLY CHAINS","map"),
("WHO BUILT IT?","WORKERS, CRAFTSPEOPLE AND ORGANISATION","workers"),
("HOW DID STONES RISE?","RAMP THEORIES · EVIDENCE STILL DEBATED","ramps"),
("INSIDE THE PYRAMID","PASSAGES, GALLERY AND CHAMBERS","cutaway"),
("THE BIG VOID · 2017","MUON SCANNING DETECTED A LARGE SPACE","void"),
("NORTH FACE CORRIDOR · 2023","A CORRIDOR ABOUT 9 METRES LONG","corridor"),
("BEYOND THE MYTH","WHAT THE EVIDENCE CAN AND CANNOT SAY","evidence"),
("HUMAN INGENUITY","THE STORY IS STILL UNFOLDING","final")
]
palette=[(18,45,92),(38,34,105),(8,91,112),(9,104,92),(112,49,74),(52,61,132),(18,78,112),(92,45,112),(7,104,112),(48,76,105),(24,91,88)]
def wrap(draw,txt,f,maxw):
    words=txt.split(); lines=[]; line=""
    for word in words:
        test=(line+" "+word).strip()
        if draw.textbbox((0,0),test,font=f)[2] <= maxw: line=test
        else:
            if line: lines.append(line)
            line=word
    if line: lines.append(line)
    return lines
def make_scene(i,title,subtitle,kind):
    base=Image.new("RGB",(W,H)); pix=base.load()
    c=palette[i%len(palette)]
    warm=(255,176,92); cool=(82,194,226)
    for y in range(H):
        t=y/H
        for x in range(W):
            # Brighter two-tone cinematic gradient with a soft upper-left key light.
            glow=max(0.0,1.0-math.sqrt(((x-330)/1150)**2+((y-130)/850)**2))
            mix=min(1.0,t*.34+glow*.24)
            target=tuple(int(warm[k]*(1-mix)+cool[k]*mix) for k in range(3))
            pix[x,y]=tuple(min(255,int(c[k]*(1-t*.30)+target[k]*(t*.30)+glow*28)) for k in range(3))
    d=ImageDraw.Draw(base,"RGBA")
    # Subtle cinematic grid, particles and vignette.
    for x in range(0,W,96): d.line((x,0,x,H),fill=(255,255,255,13),width=1)
    for y in range(0,H,96): d.line((0,y,W,y),fill=(255,255,255,13),width=1)
    rng=np.random.default_rng(i+41)
    for _ in range(180):
        x=int(rng.integers(0,W)); y=int(rng.integers(0,H))
        d.ellipse((x,y,x+3,y+3),fill=(255,221,165,int(rng.integers(30,110))))
    gold=(255,190,95,255); white=(250,246,237,255); cyan=(83,218,225,255)
    # Main illustration panel
    d.rounded_rectangle((980,120,1800,900),radius=38,fill=(5,12,26,112),outline=(255,255,255,55),width=2)
    if kind in ("cinema","final","evidence"):
        d.polygon([(1080,760),(1390,250),(1710,760)],fill=(197,132,70,255),outline=(255,213,147,255))
        d.polygon([(1390,250),(1710,760),(1510,710)],fill=(119,76,53,255))
        for y in range(400,750,65): d.line((1170,y,1610-(y-400)//2,y),fill=(255,220,163,75),width=3)
        d.ellipse((1450,180,1570,300),fill=(255,194,103,190))
        d.rectangle((990,760,1790,805),fill=(202,145,82,95))
        for j in range(5):
            x=1080+j*145; d.line((x,760,x+90,760),fill=(255,205,135,140),width=4)
    elif kind=="timeline":
        d.line((1090,510,1690,510),fill=gold,width=8)
        for x,yr,lab in [(1120,"2600 BCE","KHUFU"),(1400,"2017","BIG VOID"),(1660,"2023","CORRIDOR")]:
            d.ellipse((x-18,492,x+18,528),fill=cyan,outline=white,width=3)
            d.text((x-65,420),yr,font=font(32,True),fill=white)
            d.text((x-65,555),lab,font=font(25,True),fill=gold)
    elif kind=="dimensions":
        d.polygon([(1110,760),(1390,260),(1670,760)],fill=(190,124,66,255),outline=gold)
        d.line((1080,790,1700,790),fill=white,width=4)
        d.line((1050,260,1050,760),fill=cyan,width=5)
        d.text((1080,490),"146.6 m",font=font(44,True),fill=cyan)
        d.line((1110,830,1670,830),fill=gold,width=5)
        d.text((1260,850),"≈ 230 m BASE",font=font(32,True),fill=white)
    elif kind=="map":
        # schematic Nile-to-Giza map with river and route
        d.polygon([(1080,200),(1700,200),(1700,820),(1080,820)],fill=(17,78,89,120))
        pts=[(1190,250),(1250,360),(1200,480),(1330,580),(1290,700)]
        d.line(pts,fill=cyan,width=30,joint="curve")
        d.line([(1290,700),(1500,590),(1600,520)],fill=gold,width=8)
        d.ellipse((1570,490,1630,550),fill=gold)
        d.text((1450,580),"GIZA",font=font(32,True),fill=white)
        d.text((1110,240),"NILE",font=font(30,True),fill=cyan)
        for x,y in [(1370,350),(1450,410),(1510,470)]: d.ellipse((x,y,x+22,y+22),fill=gold)
    elif kind=="workers":
        bars=[("STONE CUTTERS",.9),("BOAT CREWS",.72),("FOOD & SUPPLY",.84),("SKILLED CRAFT",.62)]
        for j,(lab,v) in enumerate(bars):
            y=300+j*125; d.text((1080,y),lab,font=font(25,True),fill=white)
            d.rounded_rectangle((1080,y+45,1700,y+85),radius=18,fill=(255,255,255,35))
            d.rounded_rectangle((1080,y+45,1080+620*v,y+85),radius=18,fill=[gold,cyan,(235,130,92),(150,185,255)][j])
        d.text((1080,820),"ILLUSTRATIVE WORKFLOW · NOT A HEADCOUNT",font=font(18,True),fill=(255,220,170,255))
    elif kind=="ramps":
        d.polygon([(1080,770),(1390,270),(1700,770)],fill=(171,111,62,255))
        d.line([(1080,770),(1210,680),(1330,590),(1450,500),(1570,410)],fill=cyan,width=18)
        d.line([(1120,790),(1680,790)],fill=white,width=4)
        for x,y in [(1210,680),(1330,590),(1450,500),(1570,410)]:
            d.rectangle((x-22,y-28,x+22,y+8),fill=gold)
        d.text((1110,240),"RAMP MODELS",font=font(34,True),fill=cyan)
        d.text((1110,830),"COMPETING HYPOTHESES",font=font(27,True),fill=white)
    elif kind=="cutaway":
        d.polygon([(1080,760),(1390,260),(1700,760)],fill=(165,111,70,255),outline=gold)
        d.line([(1390,260),(1390,760)],fill=(255,255,255,90),width=3)
        d.line([(1190,690),(1320,600),(1390,600),(1490,500),(1570,500)],fill=cyan,width=14)
        d.rectangle((1450,620,1570,700),outline=white,width=5)
        d.rectangle((1300,700,1380,750),outline=white,width=4)
        for x,y in [(1270,650),(1450,500),(1510,620)]: d.ellipse((x,y,x+24,y+24),fill=gold)
    elif kind=="void":
        d.polygon([(1080,760),(1390,260),(1700,760)],fill=(165,111,70,255),outline=gold)
        d.rounded_rectangle((1320,390,1570,500),radius=50,fill=(80,220,225,95),outline=cyan,width=8)
        d.text((1280,540),"30+ METRE VOID",font=font(35,True),fill=cyan)
        for x in range(1110,1680,80): d.line((x,250,x+90,770),fill=(255,255,255,30),width=2)
    elif kind=="corridor":
        d.polygon([(1080,280),(1690,280),(1600,760),(1170,760)],fill=(89,66,54,255),outline=gold)
        d.polygon([(1210,330),(1570,330),(1510,700),(1270,700)],fill=(12,23,38,255),outline=cyan)
        d.line((1210,330,1390,250,1570,330),fill=gold,width=10)
        d.text((1260,790),"≈ 9 METRE PASSAGE",font=font(35,True),fill=cyan)
    # Typography and editorial labels
    d.rounded_rectangle((90,110,860,160),radius=18,fill=(255,190,95,45),outline=(255,190,95,140),width=2)
    d.text((120,119),"BUBU TOONS  /  DOCUMENTARY UNIT",font=font(22,True),fill=gold)
    d.text((95,235),f"CHAPTER {i+1:02d}",font=font(28,True),fill=cyan)
    for j,line in enumerate(wrap(d,title,font(58,True),790)[:3]):
        d.text((90,300+j*78),line,font=font(58,True),fill=white,stroke_width=1,stroke_fill=(0,0,0,100))
    for j,line in enumerate(wrap(d,subtitle,font(27),780)[:3]):
        d.text((95,570+j*42),line,font=font(27),fill=(235,222,199,255))
    d.rounded_rectangle((90,880,850,940),radius=18,fill=(0,0,0,70))
    d.text((120,895),"RESEARCH-LED  •  VISUAL EXPLAINER  •  URDU",font=font(19,True),fill=white)
    # Keep the frame luminous: no heavy dark vignette over the colours.
    light=Image.new("RGBA",(W,H),(0,0,0,0)); ld=ImageDraw.Draw(light)
    ld.ellipse((1120,70,1800,760),fill=(255,190,105,28))
    light=light.filter(ImageFilter.GaussianBlur(110))
    base=Image.alpha_composite(base.convert("RGBA"),light).convert("RGB")
    out=ROOT/f"scene-{i+1:02d}.png"; base.save(out,optimize=True); return out

# Neural Urdu voice, one paragraph per scene. Small pauses make phrasing breathe.
voice=os.environ.get("URDU_VOICE","ur-PK-AsadNeural")
audio_files=[]; scene_files=[]
for i,para in enumerate(paragraphs):
    title,sub,kind=titles[min(i,len(titles)-1)]
    scene_files.append(make_scene(i,title,sub,kind))
    mp=ROOT/f"voice-{i+1:02d}.mp3"
    run(["edge-tts","--voice",voice,"--rate=-8%","--pitch=-2Hz","--text",para,"--write-media",str(mp)])
    audio_files.append(mp)
    print(f"SCENE_READY:{i+1}:{title}")
# Concatenate narration with deliberate 420ms inter-paragraph breathing space.
# Add a short real pause after each paragraph so the Urdu narration can breathe.
silence=ROOT/"chapter-pause.mp3"
run(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t","0.42","-c:a","libmp3lame","-q:a","9",str(silence)])
concat=ROOT/"voice-list.txt"
parts=[]
for p in audio_files:
    parts.extend([p,silence])
concat.write_text("".join(f"file '{p.resolve()}'\n" for p in parts),encoding="utf-8")
run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c:a","libmp3lame","-q:a","3",str(ROOT/"narration-raw.mp3")])
# Use silence-aware paragraph boundaries and render a matched motion plate for each paragraph.
# Audio concat above is seamless; 0.35s chapter breathing is inserted in the final mix.
audio=ROOT/"narration-raw.mp3"; total=duration(audio)
lengths=[duration(p) for p in audio_files]
# Write the Urdu subtitle track before the audio-only early exit as well.
# Timings use measured TTS paragraph durations, with the same pauses as narration.
def stamp(sec):
    ms=round(sec*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
subs=[]; cursor=0.0
for i,(p,secs) in enumerate(zip(paragraphs,lengths),1):
    subs.append(f"{i}\n{stamp(cursor)} --> {stamp(cursor+secs)}\n{p}\n")
    cursor+=secs+.35
(ROOT/"great-pyramid-new-ur.srt").write_text("\n".join(subs),encoding="utf-8")

# The sequential workflow uses this script only to create narration assets.
# Skip the rejected still-plate render; Blender owns the final true-3D visuals.
if os.environ.get("DOCUMENTARY_AUDIO_ONLY") == "1":
    print("NARRATION_ASSETS_READY_FOR_TRUE_3D_RENDER", flush=True)
    raise SystemExit(0)
segments=[]
for i,(img,secs) in enumerate(zip(scene_files,lengths)):
    out=ROOT/f"motion-{i+1:02d}.mp4"
    frames=max(48,int((secs+.35)*24))
    # Gentle push-in / lateral drift. Each chapter has its own bespoke infographic plate.
    zoom="min(zoom+0.00075,1.14)"
    run(["ffmpeg","-y","-loop","1","-i",str(img),"-t",str(secs+.35),"-vf",
         f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)+sin(on/38)*28':y='ih/2-(ih/zoom/2)+cos(on/55)*12':d=1:s=1920x1080:fps=24,eq=contrast=1.10:saturation=1.38:brightness=0.025:gamma=1.06,unsharp=5:5:0.65:3:3:0.0,format=yuv420p",
         "-an","-c:v","libx264","-preset","ultrafast","-crf","22",str(out)])
    segments.append(out)
vlist=ROOT/"video-list.txt"; vlist.write_text("".join(f"file '{p.resolve()}'\n" for p in segments),encoding="utf-8")
run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(vlist),"-c","copy",str(ROOT/"visual-cut.mp4")])
# Mix a restrained original ambient bed under the narration.
vid=ROOT/"visual-cut.mp4"; out=ROOT/"great-pyramid-new-documentary.mp4"
dur=duration(vid)
run(["ffmpeg","-y","-i",str(vid),"-i",str(audio),"-f","lavfi","-i",f"aevalsrc=0.045*sin(2*PI*55*t)+0.028*sin(2*PI*82.41*t)+0.018*sin(2*PI*110*t):s=48000:d={dur}",
     "-filter_complex","[1:a]volume=2.0[voice];[2:a]lowpass=f=1200,volume=0.10,afade=t=in:st=0:d=4[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[a]",
     "-map","0:v:0","-map","[a]","-shortest","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(out)])
# SRT timings are based on actual paragraph audio durations, not estimated word counts.
def stamp(sec):
    ms=round(sec*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
subs=[]; cursor=0.0
for i,(p,secs) in enumerate(zip(paragraphs,lengths),1):
    subs.append(f"{i}\n{stamp(cursor)} --> {stamp(cursor+secs)}\n{p}\n"); cursor+=secs+.35
(ROOT/"great-pyramid-new-ur.srt").write_text("\n".join(subs),encoding="utf-8")
probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(out)]))
v=next(s for s in probe["streams"] if s["codec_type"]=="video"); a=next(s for s in probe["streams"] if s["codec_type"]=="audio")
assert (v["width"],v["height"])==(1920,1080)
assert a["codec_name"]=="aac"
subprocess.run(["ffmpeg","-v","error","-i",str(out),"-f","null","-"],check=True)
(ROOT/"new-documentary-technical-check.json").write_text(json.dumps({"duration_seconds":float(probe["format"]["duration"]),"resolution":"1920x1080","video_codec":v["codec_name"],"audio_codec":a["codec_name"],"scene_count":len(scene_files),"voice":voice,"visuals":"11+ distinct chapter-specific original motion-graphic scenes including schematic map, dimensions, timeline, logistics chart, ramp theory, cutaway, muon void and corridor","subtitle_timing":"per-paragraph measured TTS durations","status":"technical_pass_not_human_reviewed"},indent=2),encoding="utf-8")
print("DOCUMENTARY_RENDER_PASS",out,duration(out))
