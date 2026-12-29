"""Builds the Hindi and English complaint from stored facts only. Nothing is generated or guessed."""
import datetime as dt

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MONTHS_HI = "जनवरी फरवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
SUBJECT = {
    "garbage": ("Garbage not cleared", "कूड़ा न उठाए जाने की शिकायत"),
    "road_damage": ("Damaged road / pothole", "टूटी सड़क / गड्ढे की शिकायत"),
    "drainage": ("Drain or sewage problem", "नाली / सीवर की शिकायत"),
    "water_leak": ("Water leaking from supply line", "पानी की लाइन में रिसाव की शिकायत"),
    "streetlight": ("Streetlight not working", "स्ट्रीटलाइट खराब होने की शिकायत"),
    "infrastructure": ("Damaged public property", "सार्वजनिक संपत्ति टूटी होने की शिकायत"),
    "no_water": ("No water supply", "पानी की आपूर्ति बंद होने की शिकायत"),
    "irregular_water": ("Irregular or poor water supply", "अनियमित / खराब जलापूर्ति की शिकायत"),
    "power_outage": ("Electricity outage", "बिजली आपूर्ति बंद होने की शिकायत"),
    "other_service": ("Civic service problem", "नागरिक सेवा से जुड़ी शिकायत"),
}
OPENING = {
    "garbage": ("Garbage has collected at the place below and needs to be cleared.", "नीचे दिए स्थान पर कूड़ा जमा है, जिसे उठवाने की आवश्यकता है।"),
    "road_damage": ("The road at the place below is damaged and needs repair.", "नीचे दिए स्थान पर सड़क क्षतिग्रस्त है और मरम्मत की आवश्यकता है।"),
    "drainage": ("There is a drain or sewage problem at the place below.", "नीचे दिए स्थान पर नाली / सीवर की समस्या है।"),
    "water_leak": ("Water is leaking at the place below.", "नीचे दिए स्थान पर पानी का रिसाव हो रहा है।"),
    "streetlight": ("The streetlight at the place below is not working.", "नीचे दिए स्थान पर स्ट्रीटलाइट काम नहीं कर रही है।"),
    "infrastructure": ("Public property at the place below is damaged.", "नीचे दिए स्थान पर सार्वजनिक संपत्ति क्षतिग्रस्त है।"),
    "no_water": ("There is no water supply at the place below.", "नीचे दिए स्थान पर पानी की आपूर्ति नहीं हो रही है।"),
    "irregular_water": ("Water supply at the place below is irregular or of poor quality.", "नीचे दिए स्थान पर जलापूर्ति अनियमित या खराब है।"),
    "power_outage": ("There is no electricity at the place below.", "नीचे दिए स्थान पर बिजली नहीं आ रही है।"),
    "other_service": ("There is a problem with a civic service at the place below.", "नीचे दिए स्थान पर नागरिक सेवा से जुड़ी समस्या है।"),
}
FACTOR_TEXT = {
    "danger": ("People could get hurt.", "लोगों को चोट लग सकती है।"),
    "sensitive_place": ("It is near a school or hospital.", "यह स्कूल या अस्पताल के पास है।"),
    "blocking": ("It is blocking the way.", "इससे रास्ता रुक रहा है।"),
    "long_running": ("It has continued for several days or more.", "यह समस्या कई दिनों या उससे अधिक समय से है।"),
}
SEVERITY = {"low": ("Low", "कम"), "medium": ("Medium", "मध्यम"), "high": ("High", "अधिक")}


def build(category, place, lat, lon, description, severity, factors, authority, department, when, has_photo, city, ward=None):
    t = when.astimezone(IST)
    clock = t.strftime("%I:%M %p").lstrip("0")
    date_en, date_hi = f"{t.day} {t.strftime('%B %Y')}, {clock}", f"{t.day} {MONTHS_HI[t.month - 1]} {t.year}, {clock}"
    road = place.get("road")
    spot_en = ", ".join(x for x in (road, place.get("locality_en"), city["name_en"]) if x)
    spot_hi = ", ".join(x for x in (road, place.get("locality_hi"), city["name_hi"]) if x)
    pin = f"{lat:.6f}, {lon:.6f}"
    link = f"https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lon:.6f}#map=18/{lat:.6f}/{lon:.6f}"
    words = " ".join(description.split())

    def make(i, to, sir, labels, spot, date, thanks):
        lines = [f"{to}: {authority['name_en' if i == 0 else 'name_hi']}"]
        if department and department.get("verification") == "official_source":
            lines[0] += f", {department['name_en' if i == 0 else 'name_hi']}"
        lines += ["", sir, "", OPENING[category][i]]
        lines += [FACTOR_TEXT[f][i] for f in factors if f in FACTOR_TEXT]
        if words:
            lines += ["", f"{labels[0]}: “{words}”"]
        lines += ["", f"{labels[1]}: {spot}", f"{labels[2]}: {pin}", link]
        if ward:
            lines.append(f"{labels[7]}: {ward}")
        lines.append(f"{labels[3]}: {date}")
        if severity != "low":  # an automatic "low" should never talk an office out of acting
            lines.append(f"{labels[4]}: {SEVERITY[severity][i]}")
        if has_photo:
            lines.append(labels[5])
        lines += ["", labels[6], "", thanks]
        return {"subject": f"{SUBJECT[category][i]} – {(place.get('locality_en') if i == 0 else place.get('locality_hi')) or city['name_en' if i == 0 else 'name_hi']}",
                "body": "\n".join(lines)}

    return {
        "en": make(0, "To", "Sir/Madam,", ["In the citizen's words", "Location", "GPS", "Reported on", "Severity (estimated by SPANDA)", "A photograph is attached.",
                   "Please register this complaint, share the complaint number, and arrange action.", "Ward"], spot_en, date_en, "Thank you."),
        "hi": make(1, "सेवा में", "महोदय/महोदया,", ["नागरिक के शब्दों में", "स्थान", "GPS", "रिपोर्ट का समय", "गंभीरता (SPANDA का अनुमान)", "फोटो संलग्न है।",
                   "कृपया यह शिकायत दर्ज करें, शिकायत संख्या बताएँ और कार्रवाई करवाएँ।", "वार्ड"], spot_hi, date_hi, "धन्यवाद।"),
    }
