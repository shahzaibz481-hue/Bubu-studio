#!/usr/bin/env python3
"""End-to-end offline/free documentary render: neural narration + Blender 3D + FFmpeg."""
from __future__ import annotations
import argparse, json, subprocess, sys, shutil
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]

def run(cmd):
    print("+", " ".join(map(str,cmd)), flush=True)
    subprocess.run(list(map(str,cmd)),check=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--script",required=True,help="Documentary JSON file")
    p.add_argument("--outdir",default="docs/test-renders")
    p.add_argument("--blender",default="blender")
    a=p.parse_args()
    spec_path=(ROOT/a.script).resolve()
    spec=json.loads(spec_path.read_text(encoding="utf-8"))
    for key in ("title","sources","lines","shots"):
        if not spec.get(key): raise SystemExit("Script JSON missing required field: "+key)
    if len(spec["sources"])<2: raise SystemExit("At least two HTTPS research sources are required")
    if any(not str(x).startswith("https://") for x in spec["sources"]): raise SystemExit("Sources must be HTTPS URLs")
    if sum(float(s.get("seconds",0)) for s in spec["shots"])<30: raise SystemExit("Shots must total at least 30 seconds")
    work=ROOT/".documentary-work"; shutil.rmtree(work,ignore_errors=True); work.mkdir()
    audio=work/"narration.wav"
    from bot.documentary_voice import render as render_voice
    voice=render_voice(spec_path,audio,work/"voice-cache")
    if voice["fallback_lines"]:
        raise SystemExit("Neural voice unavailable: %s lines used fallback. Refusing to label this as finished."%voice["fallback_lines"])
    # Keep the full narration audible: extend every shot proportionally when needed.
    visual_seconds=sum(float(s.get("seconds",0)) for s in spec["shots"])
    required_seconds=float(voice["duration_seconds"])+1.5
    if visual_seconds < required_seconds:
        factor=required_seconds/max(visual_seconds,0.001)
        for shot in spec["shots"]:
            shot["seconds"]=round(float(shot.get("seconds",6))*factor,2)
    render_spec=work/"render-script.json"
    render_spec.write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding="utf-8")
    frames=work/"frames"; frames.mkdir()
    run([a.blender,"--background","--python",ROOT/"bot/documentary_blender.py","--","--input",render_spec,"--frames",frames,"--fps","12","--width","1280","--height","720"])
    if not list(frames.glob("shot_*/*.png")):
        raise SystemExit("Blender exited without producing frame images; refusing to create an empty video.")
    clips=[]
    for folder in sorted(frames.glob("shot_*")):
        clip=work/(folder.name+".mp4")
        run(["ffmpeg","-y","-framerate","12","-start_number","1","-i",folder/"%06d.png","-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p",clip])
        clips.append(clip)
    if not clips: raise SystemExit("Blender did not produce any shot frames")
    concat=work/"concat.txt"
    concat.write_text("".join("file '%s'\n"%x.as_posix().replace("'","'\\''") for x in clips),encoding="utf-8")
    silent=work/"visuals.mp4"
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",concat,"-c","copy",silent])
    outdir=ROOT/a.outdir; outdir.mkdir(parents=True,exist_ok=True)
    slug="".join(ch.lower() if ch.isalnum() else "-" for ch in spec["title"]).strip("-")
    slug="-".join(x for x in slug.split("-") if x)[:48] or "documentary"
    final=outdir/(slug+".mp4")
    srt=ROOT/a.outdir/(slug+".srt"); shutil.copy2(audio.with_suffix(".srt"),srt)
    run(["ffmpeg","-y","-i",silent,"-i",audio,"-vf",f"scale=1920:1080:flags=lanczos,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,subtitles={srt.as_posix()}:force_style='FontName=Noto Naskh Arabic,FontSize=24,Outline=2,Shadow=1,MarginV=52'","-c:v","libx264","-preset","fast","-crf","21","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",final])
    thumb=outdir/(slug+".jpg")
    run(["ffmpeg","-y","-ss","00:00:04","-i",final,"-frames:v","1","-q:v","2",thumb])
    # Strictly verify final playable file before adding to the review queue.
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",final],text=True))
    vs=next((x for x in probe["streams"] if x["codec_type"]=="video"),{})
    au=next((x for x in probe["streams"] if x["codec_type"]=="audio"),None)
    duration=float(probe["format"].get("duration",0))
    if int(vs.get("width",0))<1920 or int(vs.get("height",0))<1080 or duration<30 or not au:
        raise SystemExit("Final file failed 1080p / 30-second / audio validation")
    rel=lambda x:x.relative_to(ROOT).as_posix()
    queue_path=ROOT/"docs/documentary-queue.json"
    queue=json.loads(queue_path.read_text(encoding="utf-8")) if queue_path.exists() else {"version":1,"items":[]}
    item={"id":slug+"-"+datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"),"title":spec["title"],"description":spec.get("description",""),"video":rel(final),"script":rel(spec_path),"sources":spec["sources"],"captions":rel(srt),"thumbnail":rel(thumb),"status":"needs_review","format":"16:9 documentary","resolution":"1920x1080","duration_seconds":round(duration,2),"created_at":datetime.now(timezone.utc).isoformat(),"voice":voice}
    queue.setdefault("items",[]).append(item)
    queue_path.write_text(json.dumps(queue,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":"ready_for_owner_review","video":rel(final),"queue_item":item["id"],"duration":duration,"voice":voice},ensure_ascii=False,indent=2))

if __name__=="__main__": main()
