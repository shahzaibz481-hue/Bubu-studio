"""Thumbnails: the video's two friends big and happy, the topic's object in the middle, 1-2 big words.
Calm, bright and true to the video (research: exaggerated faces and clickbait lower recommendations)."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "studio"))

OBJECTS = {
    "phonics": [("block", "red", "A"), ("apple", "red", None), ("block", "blue", "B")],
    "colors": [("balloon", "red", None), ("balloon", "yellow", None), ("balloon", "blue", None)],
    "numbers": [("block", "orange", "1"), ("block", "green", "2"), ("block", "purple", "3")],
    "shapes": [("shape_circle", "red", None), ("shape_triangle", "blue", None), ("shape_square", "yellow", None)],
    "animals": [("cow", None, None), ("lion", None, None), ("duck", None, None)],
    "vehicles": [("car", "red", None), ("bus", None, None), ("train", None, None)],
    "fruits": [("apple", "red", None), ("banana", None, None), ("watermelon", None, None)],
    "habits": [("toothbrush", None, None), ("soap", None, None), ("bubble", None, None)],
}
FLOAT = ("balloon", "star", "butterfly", "bubble", "music_note", "kite", "cloud", "moon", "bird", "plane", "heart")


def make(story, topic, out_jpg, word):
    import engine
    from . import writer
    if topic in OBJECTS:
        objs, bg = OBJECTS[topic], writer.LEARN[topic]["bg"]
    else:
        T = writer.TOPICS[topic]
        objs, bg = [(T["hero"][0], T["hero"][1], None)], T["bg"]
    props = []
    xs = [0.5] if len(objs) == 1 else [0.36, 0.5, 0.64]
    for (kind, color, label), x in zip(objs, xs):
        p = {"type": kind, "color": color, "x": x, "size": 0.26 if len(objs) == 1 else 0.16, "pop_in": False}
        if label:
            p["label"] = label
        if kind in FLOAT:
            p["y"] = 0.5; p["size"] = 0.18 if len(objs) == 1 else 0.13
        props.append(p)
    sc = {"duration": 3, "background": bg, "camera": {"zoom": [1.18, 1.18], "focus": [0.5, 0.62]},
          "characters": {"dudi": {"x": 0.2, "size": 1.45, "actions": [[0, "wave"]], "mood": [[0, "laugh"]]},
                         "damdam": {"x": 0.8, "size": 1.45, "facing": -1, "actions": [[0, "clap"]], "mood": [[0, "happy"]]}},
          "props": props, "effects": [], "transition": "none"}
    thumb = {"title": "", "music": "happy", "seed": story.get("seed", 1), "scenes": [sc], "cast": story.get("cast"),
             "intro": False, "outro": False}
    png = out_jpg[:-4] + ".png"
    engine.still(thumb, 1.2, png, "long", size=(1280, 720), title=word)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", out_jpg], check=True)
    return out_jpg
