# Recovery policy: merge Run 40 + Run 45 artifacts; never pass Chapter 7 until Chapters 1-6 validate.
#!/usr/bin/env python3
"""Resumable chapter renderer: short Blender processes and verified frame checkpoints."""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

root=Path(sys.argv[1] if len(sys.argv)>1 else "docs/rendered").resolve()
root.mkdir(parents=True,exist_ok=True)
repo=Path(__file__).resolve().parent.parent
blender=shutil.which("blender")
if not blender:
    raise SystemExit("BLENDER_NOT_FOUND")
voices=sorted(root.glob("voice-*.mp3"))
if len(voices)<9:
    raise SystemExit(f"NARRATION_SEGMENTS_INCOMPLETE:{len(voices)}")
FPS=6
CHUNK=12
PROCESS_TIMEOUT=12*60

def duration(path):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],text=True).strip())

def valid_png(path):
    try:
        if path.stat().st_size<=256:
            return False
        with path.open("rb") as f:
            return f.read(8)==b"\x89PNG\r\n\x1a\n"
    except OSError:
        return False

def valid_mp4(path, expected):
    if not path.exists() or path.stat().st_size<100_000:
        return False
    try:
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],text=True))
        v=next(s for s in meta["streams"] if s.get("codec_type")=="video")
        num,den=map(int,v.get("avg_frame_rate","0/1").split("/"))
        good=(v.get("codec_name")=="h264" and v.get("width")==1920 and v.get("height")==1080
              and abs(num/max(1,den)-24)<0.1
              and abs(float(meta["format"]["duration"])-expected)<1.0)
        if not good:
            return False
        return subprocess.run(["ffmpeg","-v","error","-i",str(path),"-f","null","-"],
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
    except Exception:
        return False

chapter_order=[6]+[n for n in range(1,len(voices)+1) if n!=6]
for chapter in chapter_order:
    if chapter == 7:
        incomplete=[]
        for prior in range(1,7):
            prior_voice=voices[prior-1]
            prior_expected=duration(prior_voice)
            prior_total=max(36,int((prior_expected+.35)*FPS))
            prior_mp4=root/f"3d-chapter-{prior:02d}.mp4"
            if not valid_mp4(prior_mp4,prior_expected):
                incomplete.append(prior)
        if incomplete:
            raise RuntimeError(f"CHAPTER_7_BLOCKED_UNTIL_CHAPTERS_1_TO_6_VALID:{incomplete}")
        print("RECOVERY_BARRIER_PASSED_CHAPTERS_1_TO_6_VERIFIED",flush=True)
    voice=voices[chapter-1]
    expected=duration(voice)
    total=max(36,int((expected+.35)*FPS))
    output=root/f"3d-chapter-{chapter:02d}.mp4"
    frames=root/f"3d-chapter-{chapter:02d}-frames"
    if valid_mp4(output,expected):
        print(f"REUSE_VALID_CHAPTER {chapter} {output}",flush=True)
        continue
    output.unlink(missing_ok=True)
    frames.mkdir(parents=True,exist_ok=True)
    print(f"RESUME_CHAPTER {chapter} FROM_ZERO_BASED_FRAME 0 (first PNG frame_0001.png) TOTAL_FRAMES {total}",flush=True)
    for start in range(1,total+1,CHUNK):
        end=min(total,start+CHUNK-1)
        needed=[n for n in range(start,end+1) if not valid_png(frames/f"frame_{n:04d}.png")]
        if not needed:
            print(f"REUSE_VERIFIED_FRAME_BATCH chapter={chapter} frames={start}-{end}",flush=True)
            continue
        success=False
        for attempt in range(1,4):
            cmd=[blender,"--background","--threads","2","--python",
                 str(repo/"scripts/render_documentary_3d.py"),"--",
                 str(root),"--chapter",str(chapter),"--start-frame",str(start),
                 "--end-frame",str(end)]
            print(f"RENDER_FRAME_BATCH chapter={chapter} frames={start}-{end} attempt={attempt}",flush=True)
            try:
                proc=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                    timeout=PROCESS_TIMEOUT)
                print(proc.stdout[-12000:],flush=True)
                complete=(proc.returncode==0 and all(valid_png(frames/f"frame_{n:04d}.png")
                                                       for n in range(start,end+1)))
                if complete:
                    success=True
                    break
                print(f"FRAME_BATCH_ATTEMPT_FAILED chapter={chapter} frames={start}-{end} rc={proc.returncode}",flush=True)
            except subprocess.TimeoutExpired as exc:
                tail=exc.stdout or ""
                if isinstance(tail,bytes):
                    tail=tail.decode("utf-8","replace")
                print(tail[-12000:],flush=True)
                print(f"FRAME_BATCH_TIMEOUT chapter={chapter} frames={start}-{end}",flush=True)
            time.sleep(attempt*5)
        if not success:
            raise RuntimeError(f"FRAME_BATCH_FAILED_AFTER_3_ATTEMPTS chapter={chapter} frames={start}-{end}")
        print(f"FRAME_BATCH_CHECKPOINT_VERIFIED chapter={chapter} frames={start}-{end}",flush=True)
    missing=[n for n in range(1,total+1) if not valid_png(frames/f"frame_{n:04d}.png")]
    if missing:
        raise RuntimeError(f"CHAPTER_FRAME_VALIDATION_FAILED chapter={chapter} missing={missing[:20]}")
    temp=root/f"3d-chapter-{chapter:02d}.partial.mp4"
    temp.unlink(missing_ok=True)
    pattern=str(frames/"frame_%04d.png")
    subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",pattern,
                    "-vf","scale=1920:1080:flags=lanczos","-c:v","libx264",
                    "-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
                    "-r","24","-movflags","+faststart",str(temp)],check=True)
    if not valid_mp4(temp,expected):
        raise RuntimeError(f"CHAPTER_ENCODE_VALIDATION_FAILED:{chapter}")
    os.replace(temp,output)
    shutil.rmtree(frames,ignore_errors=True)
    print(f"CHAPTER_COMPLETE_AND_VERIFIED {chapter}/{len(voices)} {output}",flush=True)

print(f"ALL_CHAPTERS_COMPLETE {len(voices)}",flush=True)
