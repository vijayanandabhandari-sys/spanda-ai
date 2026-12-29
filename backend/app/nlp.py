"""Understands typed or spoken reports in English, Hindi and Hinglish.

A transparent lexicon rather than a language model: it runs instantly, every decision can be
explained by the words that caused it, and it never adds facts the citizen did not state.
"""
import re

LEXICON = {
    "power_outage": [(3, r"no (electricity|power|light since)|power ?(cut|outage|failure)|(electricity|power) (is )?(gone|out|off)|load ?shedding|transformer|low voltage|voltage"),
                     (3, r"बिजली|बत्ती (गुल|नहीं)|ट्रांसफार्मर|ट्रांसफॉर्मर|वोल्टेज|लाइट नहीं|लाइट चली"), (3, r"\bbijl[ie]e?\b|light nahi|light nhi|light chali|batti gul")],
    "no_water": [(3, r"no water|water (supply )?(is )?(not (coming|available)|stopped|gone)|without water|taps? (are |is )?dry"),
                 (3, r"पानी (की सप्लाई |की आपूर्ति )?(बिल्कुल |भी )?(नहीं|बंद|नही)|पानी.{0,12}(नहीं आ|बंद है)|नल.{0,8}सूख"), (3, r"pa+ni (nahi|nhi|nahin|band)|pa+ni.{0,12}(nahi|nhi|nahin) aa")],
    "irregular_water": [(4, r"(irregular|low|dirty|contaminated|smelly) (water|supply|pressure)|water.{0,20}(dirty|smell|low pressure|irregular|sometimes)|low pressure"),
                        (4, r"गंदा पानी (आ|नल)|पानी.{0,15}(कभी[- ]कभी|कम प्रेशर|बदबू)|पानी का (प्रेशर|दबाव) कम"), (4, r"ganda pa+ni aa|pa+ni.{0,15}(kabhi kabhi|pressure kam|badbu)")],
    "water_leak": [(4, r"(water|pipe|pipeline).{0,25}(leak|burst|broken|gush)|(leak|burst)\w*.{0,20}(pipe|water|pipeline)"),
                   (4, r"(पाइप|पानी).{0,20}(लीक|रिस|फट|टूट|बह रहा)"), (4, r"(pipe|pa+ni).{0,20}(leak|phat|fat gay|toot|beh raha)")],
    "streetlight": [(5, r"street ?-?light|lamp ?post|street lamp|pole light"), (5, r"स्ट्रीट ?लाइट|सड़क की (लाइट|बत्ती)|खंभे की लाइट"), (5, r"khamb[ae] ki light|sadak ki light")],
    "garbage": [(3, r"garbage|trash|rubbish|litter|waste|\bdump"), (3, r"कूड़ा|कूड़े|कूडा|कचरा|कचरे|गंदगी"), (3, r"\bk(oo|u)d[ae]\b|\bkachr[ae]\b|gandagi")],
    "road_damage": [(3, r"pot ?hole|(road|street).{0,20}(broken|damage|crack|cave|sunk|bad)|(broken|damaged|bad) road"),
                    (3, r"गड्ढ|गड्ढे|सड़क.{0,15}(टूट|खराब|धंस|उखड़)|टूटी सड़क"), (3, r"\bg(a|u)d+h?[ae]\b|sad?ak.{0,15}(toot|tut|kharab)")],
    "drainage": [(3, r"drain|sewage|sewer|manhole|gutter|water ?logg"), (3, r"नाली|नाला|नाले|सीवर|मैनहोल|जलभराव|गटर"), (3, r"\bna+l[ia]\b|\bnale\b|seewar|jal ?bhar")],
    "infrastructure": [(3, r"(bench|railing|footpath|pavement|bus (stop|shelter)|sign ?board|park|divider|public toilet).{0,25}(broken|damage|fallen|vandal)|(broken|damaged|fallen).{0,20}(bench|railing|footpath|bus (stop|shelter)|sign|divider|fence)"),
                       (3, r"(बेंच|रेलिंग|फुटपाथ|बस स्टॉप|डिवाइडर|पार्क|बोर्ड).{0,20}(टूट|खराब|गिर)"), (3, r"(bench|railing|footpath|divider|park).{0,20}(toot|tut|kharab|gir)")],
}
FACTORS = {
    "danger": (3, r"accident|injur|fell|danger|unsafe|electric shock|live wire|sparking|open manhole|दुर्घटना|चोट|खतर|हादस|करंट|चिंगारी|खुला मैनहोल|khatr|chot|haads|current"),
    "sensitive_place": (2, r"school|hospital|clinic|college|स्कूल|अस्पताल|विद्यालय|कॉलेज|aspatal"),
    "blocking": (2, r"block|traffic|cannot pass|can't pass|jam\b|रास्ता बंद|जाम|आना-जाना|rasta band"),
    "long_running": (1, r"week|month|\b([5-9]|[1-9]\d) ?(days|din)|हफ्त|महीन|([5-9]|[1-9]\d) ?दिन|hafte|mahin"),
}
BASE = {"garbage": 1, "road_damage": 2, "drainage": 2, "water_leak": 2, "streetlight": 1, "infrastructure": 1,
        "no_water": 3, "irregular_water": 2, "power_outage": 3, "other_service": 1}


def understand(text: str) -> dict:
    t = " ".join(text.lower().split())
    scores, words = {}, {}
    for cat, rules in LEXICON.items():
        for weight, pattern in rules:
            m = re.search(pattern, t)
            if m:
                scores[cat] = scores.get(cat, 0) + weight
                words.setdefault(cat, []).append(m.group(0))
    if not scores:
        return {"category": None, "certainty": "unsure", "alternatives": [], "matched": []}
    ranked = sorted(scores, key=lambda c: -scores[c])
    top = ranked[0]
    tie = len(ranked) > 1 and scores[ranked[1]] == scores[top]
    return {"category": top, "certainty": "possible" if tie else "clear", "alternatives": ranked[1:3], "matched": words[top]}


def severity(category: str, text: str, answers: dict) -> tuple[str, list[str]]:
    """Add up named factors. The factor ids are shown to the citizen as the explanation."""
    factors = [f for f, (_, p) in FACTORS.items() if answers.get(f) or re.search(p, text.lower())]
    score = BASE.get(category, 1) + sum(FACTORS[f][0] for f in factors)
    level = "high" if score >= 5 else "medium" if score >= 3 else "low"
    return level, ([f"base_{BASE.get(category, 1)}"] + factors)
