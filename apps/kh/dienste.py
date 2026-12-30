from django.db import transaction

from .models import KhRezept
from .rezeptformat import RESERVIERT, kennung_aus


def freie_kennung(titel):
    basis = kennung_aus(titel) or "rezept"
    kennung, n = basis, 2
    while kennung in RESERVIERT or KhRezept.objects.filter(kennung=kennung).exists():
        kennung, n = f"{basis}-{n}", n + 1
    return kennung


def import_kennung(roh):
    """Kennung aus der Datei, damit ein erneuter Import dasselbe Rezept trifft."""
    kennung = kennung_aus(roh.get("id") or "") or kennung_aus(roh.get("title") or "") or "rezept"
    return f"{kennung}-rezept" if kennung in RESERVIERT else kennung


@transaction.atomic
def importiere(eintraege, kategorie, user=None):
    """eintraege: Liste aus (kennung, geprüfte Daten). Vorhandene werden ersetzt."""
    for kennung, daten in eintraege:
        KhRezept.objects.update_or_create(kennung=kennung, defaults={
            "kategorie": kategorie, "titel": daten["title"], "daten": daten, "geaendert_von": user,
        })
