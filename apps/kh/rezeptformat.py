"""
JSON-Format der Rezeptkarten: aufräumen, prüfen, für die Einkaufsliste ergänzen.
"""
import re
import unicodedata

EINHEITEN = {None, "g", "kg", "ml", "l", "tsp", "tbsp", "cup", "fl_oz", "oz", "lb", "pinch"}
# Adressen, die die App selbst belegt
RESERVIERT = {"einkauf", "einkaufsliste", "neu", "import"}

# Abteilungen der Einkaufsliste, in der Reihenfolge der Anzeige
GEMUESE = "Gemüse, Obst und Kräuter"
FLEISCH = "Fleisch und Fisch"
KUEHL = "Kühlregal"
TROCKEN = "Trockenwaren und Konserven"
GEWUERZ = "Gewürze, Öl und Essig"
GETRAENK = "Wein und Getränke"
SONSTIGES = "Sonstiges"
KEINE = "keine"  # wird nicht eingekauft, z. B. Nudelwasser
ABTEILUNGEN = [GEMUESE, FLEISCH, KUEHL, TROCKEN, GEWUERZ, GETRAENK, SONSTIGES]

# Die erste passende Regel gilt. Geprüft wird der Name in Kleinbuchstaben.
REGELN = [(re.compile(muster), abteilung) for muster, abteilung in [
    (r"(^| )(nudel|pasta|koch|leitungs|eis)?wasser$", KEINE),
    (r"fond$|brühe|bouillon|kokosmilch|tomatenmark|passata|passierte|stückige|geschälte|dosentomat|dose|konserve", TROCKEN),
    (r"trockenhefe|erdnussbutter|kichererbse|linsen|currypaste|sojaso|sojasauce|worcester|ketchup|senf$|kapern|oliven$", TROCKEN),
    (r"öl$|essig$|salz$|fleur de sel|pfeffer$|pfeffer aus|pfefferkörn|msg|glutamat|pulver$|flocken$|senfkörner|senfsaat|gewürz|getrocknete[rsn]? "
     r"|kümmel|kurkuma|muskat|zimt|lorbeer|nelken|wacholder|piment|garam|koriandersamen|safran|vanille|edelsüß|rosenscharf", GEWUERZ),
    (r"(wein|sekt|bier|prosecco|marsala|sherry|cognac|weinbrand|mineralwasser)$", GETRAENK),
    (r"zwiebel|schalotte|knoblauch|kartoffel|tomate|karotte|möhre|sellerie|lauch|spinat|kohl|rucola|salat|romana|basilikum|petersilie"
     r"|rosmarin|thymian|oregano|salbei|minze|koriander|dill|kräuter|zitrone|limette|orange|beere|apfel|gurke|paprika|zucchini|aubergine"
     r"|pilz|champignon|trüffel$|spargel|ingwer|chili|brokkoli|kürbis|bohnen|erbsen|avocado|fenchel|radieschen|kresse|meerrettich", GEMUESE),
    (r"fleisch|(^| |rinder|schweine)hack$|hähnchen|hühnchen|schwein|rind|kalb|lamm|pute|speck|schinken|salami|pancetta|guanciale|wurst"
     r"|medaillon|fisch|lachs|garnele|sardelle|thunfisch", FLEISCH),
    (r"butter|parmesan|pecorino|mozzarella|burrata|käse|milch|sahne|joghurt|quark|schmand|crème|creme|ricotta|mascarpone|hefe"
     r"|(^| )ei$|eier$|eigelb|eiweiß", KUEHL),
    (r"reis$|mehl|grieß|polenta|nudel|pasta|spaghetti|spaghettoni|penne|rigatoni|linguine|tagliatelle|tonnarelli|zucker|honig|stärke"
     r"|brösel|paniermehl|panko|brot|brötchen|toast|croutons|nüsse|kerne|mandel|backpulver|schokolade|kakao", TROCKEN),
]]
# Wässrige Flüssigkeiten: 1 g gilt beim Zusammenzählen als 1 ml
FLUESSIG = re.compile(r"(fond|brühe|wein|milch|sahne|essig|saft|passata|sekt|bier)$")
PLATZHALTER = re.compile(r"\{([^{}]*)\}")

FELDER = ("title", "description", "component", "base_servings", "servings_label", "ingredients", "steps", "notes")
FELDER_ZUTAT = ("id", "name", "amount", "unit", "shopping_name", "department")
FELDER_SCHRITT = ("id", "title", "content", "timer_seconds")


def kennung_aus(text):
    """Champ mit Frühlingszwiebeln -> champ-mit-fruehlingszwiebeln"""
    text = str(text).lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:70].strip("-")


def _ist_zahl(w):
    return isinstance(w, (int, float)) and not isinstance(w, bool) and 0 < w < 1_000_000


def _text(w, laenge):
    return isinstance(w, str) and bool(w.strip()) and len(w) <= laenge


def _putze(w):
    return unicodedata.normalize("NFC", w).replace("\x00", "").strip() if isinstance(w, str) else w


def _auswahl(quelle, felder):
    """Nur bekannte Felder. Leere Texte werden weggelassen."""
    d = {f: _putze(quelle.get(f)) for f in felder}
    return {f: w for f, w in d.items() if w not in (None, "") or f in ("amount", "unit", "timer_seconds")}


def raeume_auf(r):
    """Bringt ein Rezept auf die bekannten Felder. Fehler findet erst pruefe()."""
    if not isinstance(r, dict):
        return r
    neu = {f: _putze(r.get(f)) for f in FELDER if r.get(f) not in (None, "")}
    for feld, felder in (("ingredients", FELDER_ZUTAT), ("steps", FELDER_SCHRITT)):
        if isinstance(neu.get(feld), list):
            neu[feld] = [_auswahl(x, felder) if isinstance(x, dict) else x for x in neu[feld]]
            for x in neu[feld]:
                if isinstance(x, dict) and isinstance(x.get("id"), int):
                    x["id"] = str(x["id"])
    if isinstance(neu.get("steps"), list):
        for nr, s in enumerate(neu["steps"], 1):
            if isinstance(s, dict):
                s.setdefault("id", f"s{nr}")
                if isinstance(s.get("timer_seconds"), float) and s["timer_seconds"].is_integer():
                    s["timer_seconds"] = int(s["timer_seconds"])
    return neu


def pruefe(r):
    """Liste der Fehler, leer = in Ordnung."""
    if not isinstance(r, dict):
        return ["Das ist kein Rezept."]
    f = []
    if not _text(r.get("title"), 200):
        f.append("Der Titel fehlt oder ist zu lang.")
    if not _ist_zahl(r.get("base_servings")) or r["base_servings"] > 999:
        f.append("Die Portionszahl (base_servings) muss zwischen 1 und 999 liegen.")
    for feld, name, laenge in (("description", "Die Beschreibung", 1000), ("notes", "Die Tipps", 10000),
                               ("servings_label", "Die Bezeichnung der Portionen", 40), ("component", "Die Komponente", 40)):
        if feld in r and not _text(r[feld], laenge):
            f.append(f"{name} ({feld}) muss Text mit höchstens {laenge} Zeichen sein.")
    for feld, name, muster in (("ingredients", "Zutat", r"\w{1,40}"), ("steps", "Schritt", r"[\w.-]{1,40}")):
        w = r.get(feld)
        if not isinstance(w, list) or not w or len(w) > 200 or not all(isinstance(x, dict) for x in w):
            f.append(f"Es braucht mindestens {'eine Zutat' if name == 'Zutat' else 'einen Schritt'} ({feld}).")
            continue
        ids = [x.get("id") for x in w]
        if not all(isinstance(i, str) and re.fullmatch(muster, i, re.ASCII) for i in ids) or len(set(ids)) != len(ids):
            f.append(f"{name}: Jede id muss vorhanden, eindeutig und ohne Leer- und Sonderzeichen sein.")
    if f:
        return f
    ids = {z["id"] for z in r["ingredients"]}
    for nr, z in enumerate(r["ingredients"], 1):
        wo = f"Zutat {nr}" + (f" ({z['name']})" if isinstance(z.get("name"), str) else "")
        if not _text(z.get("name"), 200):
            f.append(f"{wo}: Der Name fehlt.")
        if z.get("amount") is not None and not _ist_zahl(z["amount"]):
            f.append(f"{wo}: Die Menge muss eine Zahl über 0 oder leer sein.")
        if not (z.get("unit") is None or isinstance(z["unit"], str)) or z.get("unit") not in EINHEITEN:
            f.append(f"{wo}: Die Einheit {z.get('unit')} ist unbekannt.")
        if "shopping_name" in z and not _text(z["shopping_name"], 200):
            f.append(f"{wo}: Der Name auf der Einkaufsliste muss Text sein.")
        if "department" in z and z["department"] not in [KEINE, *ABTEILUNGEN]:
            f.append(f"{wo}: Die Abteilung ist unbekannt.")
    for nr, s in enumerate(r["steps"], 1):
        if not _text(s.get("title"), 200):
            f.append(f"Schritt {nr}: Der Titel fehlt.")
        if not _text(s.get("content"), 10000):
            f.append(f"Schritt {nr}: Der Text fehlt.")
            continue
        t = s.get("timer_seconds")
        if t is not None and (not _ist_zahl(t) or not isinstance(t, int)):
            f.append(f"Schritt {nr}: Der Timer muss in ganzen Sekunden angegeben oder leer sein.")
        for p in PLATZHALTER.findall(s["content"]):
            m = re.fullmatch(r"(\w+)(?::(?:name|[1-9]\d*/[1-9]\d*))?", p, re.ASCII)
            if not m or m.group(1) not in ids:
                f.append(f"Schritt {nr}: {{{p}}} passt zu keiner Zutat.")
    return f


def einkaufsname(z):
    """Aus "Zwiebel, fein gewürfelt" wird "Zwiebel"."""
    return z.get("shopping_name") or re.sub(r"\s*\([^)]*\)", "", z["name"]).split(",")[0].strip() or z["name"]


def fuer_einkauf(z):
    """Ergänzt eine Zutat um alles, was die Einkaufsliste braucht."""
    name = einkaufsname(z)
    klein = name.lower()
    abteilung = z.get("department")
    if not abteilung and re.search(r"getrocknet", z["name"].lower()) and re.search(r"oregano|thymian|rosmarin|basilikum|salbei|majoran|chili", klein):
        abteilung = GEWUERZ
    if not abteilung:
        abteilung = next((a for regel, a in REGELN if regel.search(klein)), SONSTIGES)
    # Einzahl und Mehrzahl zusammenführen: Zwiebel/Zwiebeln, Tomate/Tomaten, Ei/Eier
    schluessel = re.sub(r"([el])n$", r"\1", klein)
    schluessel = re.sub(r"(^| )eier$", r"\1ei", schluessel)
    return dict(z, shopping_name=name, shopping_key=schluessel, department=abteilung, liquid=bool(FLUESSIG.search(klein)))


def fuer_app(rezept):
    """Ein KhRezept so, wie es die App zum Anzeigen braucht."""
    d = rezept.daten
    return {**d, "id": rezept.kennung, "category": rezept.kategorie, "ingredients": [fuer_einkauf(z) for z in d["ingredients"]]}
