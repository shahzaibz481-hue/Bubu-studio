#!/usr/bin/env python3
"""Build a private 16-second Great Pyramid documentary pipeline demo.
Uses only local Pillow, NumPy, FFmpeg and eSpeak. No paid API or remote assets.
"""
import math, os, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUTDIR = ROOT / "docs" / "test-renders"
OUTDIR.mkdir(parents=True, exist_ok=True)
OUT = OUTDIR / "great-pyramid-documentary-test.mp4"
W, H, FPS, DURATION = 1280, 720, 24, 16
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ARABIC = "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"
if not Path(ARABIC).exists():
    ARABIC = FONT

def font(path, size):
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)

def background(top, bottom):
    a, b = np.array(top, float), np.array(bottom, float)
    arr = np.empty((H, W, 3), np.uint8)
    for y in range(H):
        arr[y, :, :] = (a + (b-a) * y/H).astype(np.uint8)
    return Image.fromarray(arr, "RGB")

def center(draw, text, y, f, color, x=W//2):
    rtl = any("\u0600" <= c <= "\u06ff" for c in text)
    draw.text((x, y), text, font=f, fill=color, anchor="mm",
              direction="rtl" if rtl else None)

def pyramid(draw, cx, base, scale):
    top = (cx, base-int(360*scale))
    left, right = (cx-int(270*scale), base), (cx+int(270*scale), base)
    draw.polygon([top, left, right], fill=(190,145,82), outline=(255,218,155), width=4)
    draw.polygon([top, (cx,base), right], fill=(130,91,50))
    for k in range(1,9):
        yy = base-int(360*scale)+int(k*40*scale)
        half = int((yy-top[1])*.75)
        draw.line((cx-half,yy,cx+half,yy), fill=(225,180,115), width=max(1,int(2*scale)))

def render_frame(t):
    scene = min(3, int(t//4))
    p = (t % 4)/4
    if scene == 0:
        im = background((7,13,28),(45,28,26)); d = ImageDraw.Draw(im,"RGBA")
        for i in range(90):
            x,y=(i*137)%W,(i*71)%430
            d.ellipse((x,y,x+2,y+2),fill=(255,230,185,150))
        d.ellipse((930,90,1060,220),fill=(243,202,132,180))
        d.rectangle((0,540,W,H),fill=(70,45,31,255))
        pyramid(d,640,580,1.0+0.05*math.sin(t*1.3))
        center(d,"THE GREAT PYRAMID",95,font(BOLD,38),(255,238,205))
        center(d,"A 4,500-YEAR-OLD MYSTERY",145,font(BOLD,22),(255,190,105))
        sub="سوچیں... اہرام کے اندر 30 میٹر سے بڑی خالی جگہ!"
    elif scene == 1:
        im = background((8,25,42),(22,55,67)); d = ImageDraw.Draw(im,"RGBA")
        d.rounded_rectangle((90,85,1190,600),radius=28,fill=(9,22,34,210),outline=(75,157,166,200),width=3)
        pts=[(170,230),(270,170),(390,190),(500,150),(630,210),(760,190),(870,240),(1040,210),(1110,320),(1030,420),(900,450),(780,390),(650,430),(500,380),(360,420),(240,360)]
        d.polygon(pts,fill=(146,132,96,255),outline=(214,193,142,255))
        d.line([(890,225),(870,280),(850,340),(830,400),(810,470)],fill=(75,190,206,255),width=12)
        x=850+int(18*math.sin(t*2)); y=310+int(10*math.cos(t*2))
        d.ellipse((x-15,y-15,x+15,y+15),fill=(255,190,90,255),outline=(255,255,255,255),width=3)
        center(d,"GIZA, EGYPT",100,font(BOLD,38),(255,238,205))
        d.text((100,530),"OLD KINGDOM  •  c. 26th century BCE",font=font(FONT,22),fill=(255,219,155))
        sub="یہ اہرام فرعون خوفو کے لیے تعمیر کیا گیا تھا۔"
    elif scene == 2:
        im = background((9,15,31),(35,39,58)); d = ImageDraw.Draw(im,"RGBA")
        pyramid(d,640,600,.95)
        d.polygon([(570,430),(720,430),(770,460),(610,460)],fill=(25,225,226,210),outline=(210,255,255,255))
        for i in range(9):
            x=180+i*110; y=40+int(25*math.sin(t*2+i))
            d.line((x,y,x+120,470),fill=(76,220,255,130),width=3)
            d.ellipse((x-4,y-4,x+4,y+4),fill=(160,245,255,255))
        d.rounded_rectangle((60,65,530,170),radius=18,fill=(5,13,26,220),outline=(66,215,230,220),width=2)
        d.text((90,88),"2017  •  MUON IMAGING",font=font(BOLD,28),fill=(120,240,255))
        d.text((90,130),"A hidden void: at least 30 m long",font=font(FONT,20),fill=(245,245,245))
        sub="2017 میں میون امیجنگ سے ایک بڑی خالی جگہ دریافت ہوئی۔"
    else:
        im = background((12,18,34),(55,37,35)); d = ImageDraw.Draw(im,"RGBA")
        pyramid(d,640,600,.95)
        d.rounded_rectangle((200,115,1080,300),radius=24,fill=(5,12,25,225),outline=(255,194,107,230),width=3)
        center(d,"PURPOSE: UNKNOWN",175,font(BOLD,48),(255,218,157))
        center(d,"Not a confirmed treasure chamber.",245,font(FONT,25),(238,238,238))
        center(d,"Evidence first. Speculation second.",330,font(BOLD,25),(130,231,233))
        sub="اس کا مقصد آج بھی معلوم نہیں۔ آپ کی کیا رائے ہے؟"
    d.rectangle((0,625,W,H),fill=(0,0,0,190))
    center(d,sub,670,font(ARABIC,27),(255,255,255))
    d.rectangle((0,H-5,int(W*t/DURATION),H),fill=(255,180,85))
    return im.convert("RGB")

def main():
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td)/"voice.wav"
        narration = ("Sochiye. Giza ka Great Pyramid, taqreeban paintalees sau saal purana. "
                     "2017 mein muon imaging se is ke andar tees meter se lambi khaali jagah mili. "
                     "Lekin iska maqsad aaj bhi maloom nahin. Kya lagta hai aap ko?")
        subprocess.run(["espeak","-v","en-us","-s","145","-p","38","-a","160","-w",str(wav),narration],check=True)
        cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
             "-i",str(wav),"-filter_complex",
             "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.95,apad=pad_dur=16[voice];"
             "sine=frequency=72:sample_rate=48000:duration=16,volume=0.025,lowpass=f=180[m];"
             "[voice][m]amix=inputs=2:duration=longest:normalize=0[a]",
             "-map","0:v","-map","[a]","-t",str(DURATION),"-c:v","libx264","-preset","veryfast","-crf","27",
             "-pix_fmt","yuv420p","-vf","scale=1920:1080:flags=lanczos","-c:a","aac","-b:a","48k",
             "-movflags","+faststart",str(OUT)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i in range(FPS*DURATION):
                proc.stdin.write(render_frame(i/FPS).tobytes())
        finally:
            proc.stdin.close()
        if proc.wait()!=0:
            raise SystemExit("FFmpeg render failed")
    print(f"Created {OUT} ({OUT.stat().st_size} bytes)")

if __name__=="__main__":
    main()
