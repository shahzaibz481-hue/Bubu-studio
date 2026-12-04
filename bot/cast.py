"""The Bubu Toons friends: a different pair of characters in every video.

Every friend is our own simple baby-animal design (drawn by studio/draw_cast.py). Each video gets a pair
picked from the date and its slot (main / short1 / short2), so no two videos in a row share the same pair.
In the story/episode JSON the two roles are still called "dudi" and "damdam"; story["cast"] says how each
role looks, and narrate.NAMES is switched to the pair's names while that video is written and voiced.
"""
import random

from . import narrate

KIDS = [  # the main characters: toddlers who look like the children watching (drawn by studio/draw_kid.py)
    dict(key="ali", names=("अली", "علی", "Ali"), look=dict(kid=1, skin="#F2C9A0", hair="short", hair_color="#3B2A20", shirt="#4AA3FF", pants="#2E4C9E", shoes="#FF6F3C", pattern="star")),
    dict(key="sara", names=("सारा", "سارہ", "Sara"), look=dict(kid=1, skin="#E8B48A", hair="pigtails", hair_color="#2B1B14", shirt="#FF6FAE", dress=True, shoes="#FFFFFF", acc="bow", acc_color="#FFD43B")),
    dict(key="zain", names=("ज़ैन", "زین", "Zain"), look=dict(kid=1, skin="#C68A5C", hair="curly", hair_color="#1E140E", shirt="#3EC98A", pants="#F2B33D", shoes="#FFFFFF", pattern="stripe")),
    dict(key="inaya", names=("इनाया", "عنایہ", "Inaya"), look=dict(kid=1, skin="#F7D7B8", hair="hijab", hijab="#9B7BFF", shirt="#FFB3D1", dress=True, shoes="#7A5BD1")),
    dict(key="hamza", names=("हमज़ा", "حمزہ", "Hamza"), look=dict(kid=1, skin="#D9A273", hair="spiky", hair_color="#2A1A12", shirt="#FF4D4D", pants="#3A3A55", shoes="#FFD43B", acc="cap", acc_color="#FFD43B")),
    dict(key="zoya", names=("ज़ोया", "زویا", "Zoya"), look=dict(kid=1, skin="#8D5A3B", hair="bun", hair_color="#140C08", shirt="#FFD43B", dress=True, shoes="#FF6FAE", acc="clip", acc_color="#FF6FAE")),
    dict(key="ayaan", names=("अयान", "ایان", "Ayaan"), look=dict(kid=1, skin="#E0AC80", hair="short", hair_color="#2B1B14", shirt="#9B6DFF", pants="#3EC98A", shoes="#FFFFFF", acc="glasses", acc_color="#333344")),
    dict(key="hania", names=("हानिया", "ہانیہ", "Hania"), look=dict(kid=1, skin="#F2C9A0", hair="bob", hair_color="#8A4B22", shirt="#7CC8FF", pants="#FF8FB8", shoes="#FFFFFF", freckles=True)),
    dict(key="rayan", names=("रयान", "ریان", "Rayan"), look=dict(kid=1, skin="#A86E48", hair="buzz", hair_color="#1A100B", shirt="#FF9F1C", pants="#2E4C9E", shoes="#3EC98A", pattern="stripe")),
    dict(key="anaya", names=("अनाया", "انایہ", "Anaya"), look=dict(kid=1, skin="#E8B48A", hair="ponytail", hair_color="#3B2A20", shirt="#3EE6D0", dress=True, shoes="#FF6FAE", acc="bow", acc_color="#FF4D4D")),
    dict(key="arham", names=("अरहम", "ارحم", "Arham"), look=dict(kid=1, skin="#F7D7B8", hair="curly", hair_color="#5A3A22", shirt="#FFD43B", pants="#FF6F3C", shoes="#FFFFFF", acc="cap", acc_color="#4AA3FF")),
    dict(key="mahi", names=("माही", "ماہی", "Mahi"), look=dict(kid=1, skin="#C68A5C", hair="long", hair_color="#1E140E", shirt="#C9A7EB", dress=True, shoes="#FFD43B", acc="clip", acc_color="#FFD43B", pattern="star")),
]

ANIMAL_FRIENDS = [
    dict(key="pinku", names=("पिंकू", "پنکو", "Pinku"), look=dict(body="#FFB3CF", outline="#C2577F", belly="#FFE3EE", ears="bunny",
         ear_in="#FF7AA8", tail="puff", feet="#FF8FB8", acc="bow", acc_color="#7CC8FF", shape="round")),
    dict(key="mano", names=("मानो", "مانو", "Mano"), look=dict(body="#FFB65C", outline="#C46A1C", belly="#FFE6C2", ears="cat",
         ear_in="#FF9CC2", pattern="stripes", pattern_color="#D9741F", tail="curl", feet="#FFE6C2", acc="scarf", acc_color="#5A8CFF", shape="round")),
    dict(key="bholu", names=("भोलू", "بھولو", "Bholu"), look=dict(body="#C08A5B", outline="#7A5032", belly="#EFD3B3", ears="bear",
         ear_in="#EFD3B3", face="snout", snout_color="#EFD3B3", feet="#7A5032", acc="cap", acc_color="#FF4D4D", shape="chubby")),
    dict(key="cheeku", names=("चीकू", "چیکو", "Cheeku"), look=dict(body="#FFFFFF", outline="#3A3A4A", belly="#F1F1F6", ears="panda",
         ear_color="#2B2B3A", ear_in="#555566", face="panda", feet="#2B2B3A", acc="bandana", acc_color="#3EE6A4", shape="chubby")),
    dict(key="dino", names=("डीनो", "ڈینو", "Dino"), look=dict(body="#7ED957", outline="#3E8E2A", belly="#D8F7C4", top="spikes",
         top_color="#FFB347", pattern="spots", pattern_color="#4FAF34", feet="#3E8E2A", shape="tall")),
    dict(key="chuchu", names=("चूचू", "چوچو", "Chuchu"), look=dict(body="#FFE14D", outline="#D19A00", belly="#FFF4B8", top="tuft",
         face="beak", feet="#FF9F1C", acc="flower", acc_color="#FF6FAE", shape="round")),
    dict(key="tappu", names=("टप्पू", "ٹپو", "Tappu"), look=dict(body="#5CD6A9", outline="#24906A", belly="#CFF5E6", ears="frog",
         feet="#24906A", acc="bow", acc_color="#FF6FAE", shape="chubby")),
    dict(key="moti", names=("मोती", "موتی", "Moti"), look=dict(body="#A9C3E8", outline="#5A79A8", belly="#DCE8F8", ears="elephant",
         ear_in="#FFB3CF", face="trunk", feet="#5A79A8", acc="cap", acc_color="#FFD43B", shape="chubby")),
    dict(key="golu", names=("गोलू", "گولو", "Golu"), look=dict(body="#B07A4F", outline="#6E4528", belly="#F7D9B5", ears="monkey",
         ear_in="#F7D9B5", face="monkey", tail="curl", feet="#6E4528", acc="glasses", acc_color="#FF4D4D", shape="round")),
    dict(key="tommy", names=("टॉमी", "ٹومی", "Tommy"), look=dict(body="#F2E3CF", outline="#9C7A55", belly="#FFFFFF", ears="floppy",
         ear_color="#B48A5E", face="muzzle", snout_color="#FFFFFF", pattern="spots", pattern_color="#9C7A55", tail="curl", feet="#9C7A55",
         acc="bandana", acc_color="#FF4D4D", shape="round")),
    dict(key="dudi", names=("दूदी", "دودی", "Dudi"), look=dict(classic="dudi")),       # the original two
    dict(key="damdam", names=("डम डम", "ڈم ڈم", "Dam Dam"), look=dict(classic="damdam")),
]
FRIENDS = KIDS  # the pair in every video comes from the kids
BY_KEY = {f["key"]: f for f in KIDS + ANIMAL_FRIENDS}


def pair_for(day_ordinal, slot=0):
    """slot 0 = main (and the Short cut from it), 1 and 2 = the other Shorts.
    The 12 friends make two teams of 6 that take turns day by day, so tomorrow's videos have none of
    today's friends. Inside a team the pairs are reshuffled every day, and every 4 weeks the teams
    themselves are mixed again (on that one day a friend may come back two days running)."""
    try:  # the owner can pick one fixed pair on the dashboard (recurring characters build a channel)
        import json, os
        fixed = json.load(open(os.path.join(os.path.dirname(__file__), "..", "config.json"))).get("fixed_cast") or []
        if len(fixed) == 2 and all(k in BY_KEY for k in fixed):
            return BY_KEY[fixed[0]], BY_KEY[fixed[1]]
    except Exception:
        pass
    order = list(range(len(FRIENDS)))
    random.Random(day_ordinal // 28 * 7919).shuffle(order)
    team = order[(day_ordinal % 2) * 6:(day_ordinal % 2) * 6 + 6]
    random.Random(day_ordinal * 104729).shuffle(team)
    a, b = team[(slot % 3) * 2], team[(slot % 3) * 2 + 1]
    return FRIENDS[a], FRIENDS[b]


def apply(story, friends):
    """Put the pair on a story/episode (roles 'dudi' and 'damdam') and switch the narrator's names."""
    a, b = friends
    story["cast"] = {"dudi": dict(a["look"]), "damdam": dict(b["look"])}
    story["cast_names"] = [a["names"][2], b["names"][2]]
    use(friends)
    return story


def use(friends):
    a, b = friends
    narrate.NAMES["dudi"] = a["names"]
    narrate.NAMES["damdam"] = b["names"]


def names_line(friends, script=0):
    a, b = friends
    return a["names"][script], b["names"][script]
