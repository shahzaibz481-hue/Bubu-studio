"""Topics the trend engine made by itself (data/auto_topics.json).

Pure data, no imports from the bot package, so writer / narrate / songs / episode / viral can all
merge the auto topics into their own tables when they are imported (bot/trend_engine.py writes the file)."""
import json
import os

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "auto_topics.json")


def topics():
    try:
        return json.load(open(PATH, encoding="utf-8")).get("topics", {})
    except Exception:  # no file yet, or a broken one: the studio simply runs on its built-in topics
        return {}
