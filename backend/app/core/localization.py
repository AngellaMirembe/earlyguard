"""Country-by-Country Language Registry for EarlyGuard.

Supports all major common languages in Uganda plus regional East African
and international deployment markets without rewriting core logic.
"""
from typing import Dict, List

COUNTRIES_LANGUAGES: Dict[str, dict] = {
    "UG": {
        "code": "UG",
        "name": "Uganda",
        "phone_prefix": "+256",
        "timezone": "Africa/Kampala",
        "currency": "UGX",
        "languages": [
            {"code": "en", "name": "English", "native": "English", "region": "Official / Nationwide"},
            {"code": "lg", "name": "Luganda", "native": "Oluganda", "region": "Central & Nationwide"},
            {"code": "ttj", "name": "Rutooro", "native": "Orutooro", "region": "Fort Portal / Tooro"},
            {"code": "lhx", "name": "Lhukonzo", "native": "Olhukonzo", "region": "Kasese & Bundibugyo / Rwenzori"},
            {"code": "nyn", "name": "Runyankore-Rukiga", "native": "Orunyankore-Rukiga", "region": "South-Western Uganda"},
            {"code": "sw", "name": "Kiswahili", "native": "Kiswahili", "region": "National / East Africa"},
            {"code": "ach", "name": "Acholi (Luo)", "native": "Leb Acholi", "region": "Northern Uganda"},
            {"code": "teo", "name": "Ateso", "native": "Ateso", "region": "Teso / Eastern Uganda"},
            {"code": "xog", "name": "Lusoga", "native": "Olusoga", "region": "Busoga / Eastern Uganda"},
            {"code": "lgg", "name": "Lugbara", "native": "Lugbarati", "region": "West Nile"},
        ],
    },
    "KE": {
        "code": "KE",
        "name": "Kenya",
        "phone_prefix": "+254",
        "timezone": "Africa/Nairobi",
        "currency": "KES",
        "languages": [
            {"code": "en", "name": "English", "native": "English", "region": "Official"},
            {"code": "sw", "name": "Kiswahili", "native": "Kiswahili", "region": "National"},
            {"code": "ki", "name": "Kikuyu", "native": "Gikuyu", "region": "Central Kenya"},
            {"code": "luo", "name": "Dholuo", "native": "Dholuo", "region": "Western Kenya"},
        ],
    },
    "RW": {
        "code": "RW",
        "name": "Rwanda",
        "phone_prefix": "+250",
        "timezone": "Africa/Kigali",
        "currency": "RWF",
        "languages": [
            {"code": "rw", "name": "Kinyarwanda", "native": "Ikinyarwanda", "region": "National"},
            {"code": "en", "name": "English", "native": "English", "region": "Official"},
            {"code": "fr", "name": "French", "native": "Français", "region": "Official"},
            {"code": "sw", "name": "Kiswahili", "native": "Kiswahili", "region": "Official"},
        ],
    },
    "TZ": {
        "code": "TZ",
        "name": "Tanzania",
        "phone_prefix": "+255",
        "timezone": "Africa/Dar_es_Salaam",
        "currency": "TZS",
        "languages": [
            {"code": "sw", "name": "Kiswahili", "native": "Kiswahili", "region": "National"},
            {"code": "en", "name": "English", "native": "English", "region": "Official"},
        ],
    },
    "CD": {
        "code": "CD",
        "name": "DR Congo",
        "phone_prefix": "+243",
        "timezone": "Africa/Lubumbashi",
        "currency": "CDF",
        "languages": [
            {"code": "fr", "name": "French", "native": "Français", "region": "Official"},
            {"code": "sw", "name": "Kiswahili", "native": "Kiswahili", "region": "Eastern DRC"},
            {"code": "ln", "name": "Lingala", "native": "Lingala", "region": "National"},
            {"code": "en", "name": "English", "native": "English", "region": "International"},
        ],
    },
    "GLOBAL": {
        "code": "GLOBAL",
        "name": "Global / International",
        "phone_prefix": "+",
        "timezone": "UTC",
        "currency": "USD",
        "languages": [
            {"code": "en", "name": "English", "native": "English", "region": "Global"},
            {"code": "fr", "name": "French", "native": "Français", "region": "Global"},
            {"code": "es", "name": "Spanish", "native": "Español", "region": "Global"},
            {"code": "ar", "name": "Arabic", "native": "العربية", "region": "Global"},
            {"code": "zh", "name": "Chinese", "native": "中文", "region": "Global"},
        ],
    },
}

# Standard safety warning translations across Uganda's major languages & regional languages
ALERT_PHRASES_BY_LANG: Dict[str, Dict[str, str]] = {
    "en": {"flood": "CRITICAL FLOOD WARNING", "landslide": "LANDSLIDE RISK WARNING", "road_safety": "ROAD CRASH ALERT", "action_flood": "Move immediately to higher ground or the nearest Evacuation Centre."},
    "lg": {"flood": "OKULABULA KW'AMATABA AG'AMAANYI", "landslide": "OKULABULA KW'OKUGWA KW'ENSOZI", "road_safety": "OKULABULA KW'AKABENJE K'OKU NGUUDO", "action_flood": "Muvve mangu mu bifo eby'awansi mudde ku nsozi oba ekifo ky'obuddukiro."},
    "ttj": {"flood": "OKWEGENDEREZA KW'AMAANI: AMAAZI", "landslide": "OKULABURA KW'OKUGWA KW'ENSOZI", "road_safety": "OBUTANDWA BWA BODA HA RUGUUDO", "action_flood": "Mugende omu biikaro ebiruguru rundi ekikaro ky'okwehungiraho hati."},
    "lhx": {"flood": "ERILHABUKYA LINENE: AMAGHETSI", "landslide": "ERILHABUKYA LY'ERITWIKA LY'EBITWA", "road_safety": "OBUBI BW'EPIPIIPI OKO NZIRA", "action_flood": "Mughende lhuba endata kutse oko mwanya w'eribisama."},
    "nyn": {"flood": "OKURABURA KW'OMWEYURE GW'AMAIZI", "landslide": "OKURABURA KW'OKUGWA KW'ENSHOZI", "road_safety": "BUTANDWA BWA PIKIPIKI AHA RUGUUDO", "action_flood": "Murugye ahansi bwangu muze aha iguru rundi ahari obuhungiro."},
    "sw": {"flood": "ONYO KALI LA MAFURIKO", "landslide": "ONYO LA MAPOROMOKO YA ARDHI", "road_safety": "TAHADHARI YA AJALI YA BARABARANI", "action_flood": "Ondoka mara moja maeneo ya mabondeni uende sehemu za juu au kituo cha hifadhi."},
    "ach": {"flood": "CIKO MATEK ME PII MA OPONG", "landslide": "CIKO ME NGOM MA MUK", "road_safety": "CIKO ME ACOO I GUDU", "action_flood": "Wek kabedo ma piny oyot, wot i wi got onyo kabedo me gwoko kwo."},
    "teo": {"flood": "AKISIRIANUNET NAKA AKIPII", "landslide": "AKISIRIANUNET NAKA ALUPU", "road_safety": "AKISIRIANUNET NAKA ERUTE", "action_flood": "Konyok atipet kane ejai akipii kolot kuju."},
    "xog": {"flood": "OKULABULA KU MAADHI AG'AMAANI", "landslide": "OKULABULA KU KUGWA KW'ENSOZI", "road_safety": "AKABENJE KU LUGUUDO", "action_flood": "Muve amangu mu bifo ebya wansi mugende mu kifo eky'obukuumi."},
    "lgg": {"flood": "AZI YI OVU AMAYO RII", "landslide": "NYAKU AYI RII", "road_safety": "PIRI KILE RII", "action_flood": "Mi fu driba diyi azi tro ma alia."},
    "rw": {"flood": "UMUBURO W'IMYUZURE IKABIJE", "landslide": "UMUBURO W'INKANGU", "road_safety": "IMPANUKA YO MU MUHANDA", "action_flood": "Va mu bibaya wihutira kugana ahantu hirengeye."},
    "fr": {"flood": "ALERTE INONDATION CRITIQUE", "landslide": "ALERTE GLISSEMENT DE TERRAIN", "road_safety": "ALERTE ACCIDENT ROUTIER", "action_flood": "Évacuez immédiatement vers un terrain élevé ou le centre d'accueil le plus proche."},
    "es": {"flood": "ALERTA CRÍTICA DE INUNDACIÓN", "landslide": "ALERTA DE DESLIZAMIENTO", "road_safety": "ALERTA DE ACCIDENTE VIAL", "action_flood": "Muévase de inmediato a terreno alto o al refugio más cercano."},
    "ar": {"flood": "تحذير عاجل من الفيضانات", "landslide": "تحذير من انزلاق أرضي", "road_safety": "تنبيه حادث مروري", "action_flood": "انتقل فوراً إلى أرض مرتفعة أو أقرب مركز إيواء."},
    "zh": {"flood": "严重洪水预警", "landslide": "山体滑坡预警", "road_safety": "道路交通事故警报", "action_flood": "请立即转移至高处或最近的应急避难所。"},
}


def get_localization_catalog() -> dict:
    all_langs: List[dict] = []
    seen = set()
    for c in COUNTRIES_LANGUAGES.values():
        for l in c["languages"]:
            if l["code"] not in seen:
                seen.add(l["code"])
                all_langs.append(l)
    return {
        "default_country": "UG",
        "default_language": "en",
        "countries": list(COUNTRIES_LANGUAGES.values()),
        "supported_languages": all_langs,
    }
