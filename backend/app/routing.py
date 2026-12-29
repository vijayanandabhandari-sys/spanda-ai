"""Authority Intelligence Engine: ranks who is responsible, says why, and asks when unsure."""
import re

CONFIDENT = 0.7
CITY_BODIES = {"lnn", "jalkal", "lda"}


def _cand(authority, confidence, en, hi, department=None):
    return {"authority": authority, "department": department, "confidence": confidence, "reason_en": en, "reason_hi": hi}


def road_owner(place):
    """Use the mapped road class. It is a strong hint about ownership, never proof."""
    road = place.get("major_road")
    if not road:
        return [_cand("lnn", .6, "No major road is mapped here, so this looks like a local street. Most are maintained by Nagar Nigam.",
                      "यहाँ कोई मुख्य सड़क दर्ज नहीं है, इसलिए यह स्थानीय सड़क लगती है। ज़्यादातर ऐसी सड़कें नगर निगम देखता है।", "lnn-general"),
                _cand("lda", .2, "It could be in an LDA colony that has not been handed over.", "यह LDA की ऐसी कॉलोनी में हो सकती है जो अभी सौंपी नहीं गई।"),
                _cand("uppwd", .15, "PWD maintains some city streets.", "शहर की कुछ सड़कें PWD देखता है।")]
    ref, name = road.get("ref") or "", road.get("ref") or road.get("name") or "a main road"
    if re.search(r"\bN[HE]", ref):
        return [_cand("nhai", .55, f"This point is on or beside {name}, a national highway.", f"यह जगह {name} राष्ट्रीय राजमार्ग पर या उसके पास है।", "nhai-1033"),
                _cand("uppwd", .35, "PWD's highway wing maintains some national highway stretches inside Lucknow.", "लखनऊ में राजमार्ग के कुछ हिस्से PWD देखता है।", "uppwd-hq"),
                _cand("lnn", .1, "The service lane may belong to Nagar Nigam.", "सर्विस लेन नगर निगम की हो सकती है।", "lnn-general")]
    if re.search(r"\b(SH|MDR|ODR)", ref):
        return [_cand("uppwd", .78, f"{name} is a state or district road, which PWD maintains.", f"{name} राज्य या ज़िला सड़क है, जिसे PWD देखता है।", "uppwd-hq"),
                _cand("lnn", .15, "Part of it may have been handed to Nagar Nigam.", "इसका कुछ हिस्सा नगर निगम के पास हो सकता है।", "lnn-general")]
    return [_cand("uppwd", .42, f"{name} is a main road. PWD, Nagar Nigam and LDA each own some of these.", f"{name} मुख्य सड़क है। ऐसी सड़कें PWD, नगर निगम और LDA तीनों के पास हैं।", "uppwd-hq"),
            _cand("lnn", .38, "Nagar Nigam also maintains many main roads.", "कई मुख्य सड़कें नगर निगम भी देखता है।", "lnn-general"),
            _cand("lda", .15, "LDA maintains roads in newer schemes.", "नई योजनाओं की सड़कें LDA देखता है।")]


def route(pack, category, place, answers=None):
    answers = answers or {}
    rule = pack.data["routing"][category]
    cands = road_owner(place) if rule.get("resolver") == "road_owner" else [dict(c) for c in rule["candidates"]]
    question = rule.get("question")
    fallback = pack.data["fallback_authority"]
    warning = None

    if place.get("municipal") != "likely" and any(c["authority"] in CITY_BODIES for c in cands):
        for c in cands:
            if c["authority"] in CITY_BODIES:
                c["confidence"] = round(c["confidence"] * .6, 2)
        warning = "outside_city_limits"
        if place.get("municipal") == "cantonment" and "cantt" in pack.authorities:
            warning = "cantonment"
            cands.append(_cand("cantt", .6, "This spot is on land mapped as Lucknow Cantonment, which has its own civic body.",
                               "यह जगह नक्शे में लखनऊ छावनी में है, जिसकी अपनी नागरिक संस्था है।"))

    if fallback not in [c["authority"] for c in cands]:
        cands.append(_cand(fallback, .05, "The state grievance portal can forward it to the right department.", "राज्य का जनसुनवाई पोर्टल इसे सही विभाग तक भेज सकता है।"))
    cands.sort(key=lambda c: -c["confidence"])

    chosen = None
    if answers.get("authority") in pack.authorities:
        chosen = answers["authority"]
    elif question and answers.get(question["id"]):
        chosen = next((o["authority"] for o in question["options"] if o["id"] == answers[question["id"]]), None)
    if chosen:
        hit = next((c for c in cands if c["authority"] == chosen), None)
        if hit:
            cands.remove(hit)
        hit = hit or _cand(chosen, 0, "", "")
        hit.update(confidence=1.0, chosen_by_citizen=True)
        hit["reason_en"] = ("You chose this authority. " + hit["reason_en"]).strip()
        hit["reason_hi"] = ("यह विभाग आपने चुना। " + hit["reason_hi"]).strip()
        cands.insert(0, hit)

    top = cands[0]
    # With a question to ask, anything below the bar must be confirmed; .5 general routes go to the state portal.
    needs = not chosen and top["confidence"] < CONFIDENT and top["authority"] != fallback
    return {"candidates": cands, "authority": top["authority"], "department": top.get("department"),
            "needs_confirmation": needs, "question": question if question and category in ("road_damage", "drainage") else None,
            "warning": warning,
            "certainty": "confirmed_by_you" if chosen else "strong" if top["confidence"] >= CONFIDENT else "uncertain"}
