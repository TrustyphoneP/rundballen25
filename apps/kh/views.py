import json

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import dienste
from .models import KhRezept
from .rezeptformat import ABTEILUNGEN, fuer_app, pruefe, raeume_auf
from .zugang import nur_mit_zugang

KATEGORIEN = list(KhRezept.Kategorie.values)


def _fehler(*texte, status=400, **mehr):
    return JsonResponse({"fehler": list(texte), **mehr}, status=status)


def _keine_konstante(w):
    raise ValueError(f"{w} ist keine gültige Zahl")


def _lies(request):
    """JSON-Objekt aus der Anfrage oder None. NaN und Infinity sind kein gültiges JSON."""
    try:
        daten = json.loads(request.body, parse_constant=_keine_konstante)
    except (ValueError, RecursionError):
        return None
    return daten if isinstance(daten, dict) else None


def _zum_bearbeiten(r):
    return {"id": r.kennung, "kategorie": r.kategorie, "stand": r.geaendert_am.isoformat(), "rezept": r.daten}


@require_GET
@never_cache
@nur_mit_zugang()
def alle(request):
    """Alle Rezepte für die App, erreichbar als kh.rundballen24.de/rezepte.json"""
    return JsonResponse({
        "departments": ABTEILUNGEN,
        "recipes": [fuer_app(r) for r in KhRezept.objects.all()],
    })


@require_POST
@nur_mit_zugang(bearbeiten=True)
def anlegen(request):
    eingabe = _lies(request)
    if eingabe is None or eingabe.get("kategorie") not in KATEGORIEN:
        return _fehler("Die Anfrage ist unvollständig.")
    daten = raeume_auf(eingabe.get("rezept"))
    if fehler := pruefe(daten):
        return _fehler(*fehler)
    try:
        with transaction.atomic():
            r = KhRezept.objects.create(
                kennung=dienste.freie_kennung(daten["title"]), kategorie=eingabe["kategorie"],
                titel=daten["title"], daten=daten, geaendert_von=request.user,
            )
    except IntegrityError:
        return _fehler("Gerade wurde ein Rezept mit demselben Namen angelegt. Bitte noch einmal speichern.", status=409)
    return JsonResponse({"rezept": fuer_app(r)}, status=201)


@require_http_methods(["GET", "PUT", "DELETE"])
@never_cache
@nur_mit_zugang(bearbeiten=True)
@transaction.atomic
def einzeln(request, kennung):
    r = KhRezept.objects.select_for_update().filter(kennung=kennung).first()
    if r is None:
        return _fehler("Dieses Rezept gibt es nicht mehr.", status=404)
    if request.method == "GET":
        return JsonResponse(_zum_bearbeiten(r))
    if request.method == "DELETE":
        r.delete()
        return JsonResponse({"geloescht": kennung})

    eingabe = _lies(request)
    if eingabe is None or eingabe.get("kategorie") not in KATEGORIEN:
        return _fehler("Die Anfrage ist unvollständig.")
    if eingabe.get("stand") != r.geaendert_am.isoformat():
        wer = r.geaendert_von.get_full_name() or r.geaendert_von.username if r.geaendert_von else "jemand"
        return _fehler(f"Das Rezept wurde inzwischen geändert (zuletzt von {wer}).", status=409)
    daten = raeume_auf(eingabe.get("rezept"))
    if fehler := pruefe(daten):
        return _fehler(*fehler)
    r.kategorie, r.titel, r.daten, r.geaendert_von = eingabe["kategorie"], daten["title"], daten, request.user
    r.save()
    return JsonResponse({"rezept": fuer_app(r)})


@require_POST
@nur_mit_zugang(bearbeiten=True)
def importieren(request):
    """
    {"kategorie": ..., "recipes": [...], "probe": true} prüft nur und meldet je Rezept
    Kennung, Fehler und ob es schon existiert. Ohne probe wird alles oder nichts gespeichert.
    """
    eingabe = _lies(request)
    if eingabe is None or eingabe.get("kategorie") not in KATEGORIEN:
        return _fehler("Die Anfrage ist unvollständig.")
    liste = eingabe.get("recipes")
    if not isinstance(liste, list) or not 1 <= len(liste) <= 500:
        return _fehler("Es sind keine Rezepte enthalten.")
    vorhanden = dict(KhRezept.objects.values_list("kennung", "kategorie"))
    ergebnis, eintraege, gesehen = [], [], set()
    for roh in liste:
        daten = raeume_auf(roh)
        fehler = pruefe(daten)
        kennung = dienste.import_kennung(roh) if isinstance(roh, dict) else ""
        if kennung in gesehen:
            fehler = [*fehler, f"Die id {kennung} kommt mehrfach vor."]
        gesehen.add(kennung)
        titel = daten.get("title") if isinstance(daten, dict) else None
        ergebnis.append({"id": kennung, "title": titel if isinstance(titel, str) else "Ohne Titel",
                         "vorhanden": vorhanden.get(kennung), "fehler": fehler})
        eintraege.append((kennung, daten))
    if eingabe.get("probe"):
        return JsonResponse({"ergebnis": ergebnis})
    if any(e["fehler"] for e in ergebnis):
        return _fehler("Nicht importiert, einzelne Rezepte sind fehlerhaft.", ergebnis=ergebnis)
    dienste.importiere(eintraege, eingabe["kategorie"], request.user)
    return JsonResponse({"importiert": len(eintraege)})
