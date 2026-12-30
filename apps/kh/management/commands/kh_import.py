import json
import sys

from django.core.management.base import BaseCommand, CommandError

from apps.kh import dienste
from apps.kh.models import KhRezept
from apps.kh.rezeptformat import pruefe, raeume_auf


class Command(BaseCommand):
    help = "Liest eine Rezept-JSON-Datei von der Standardeingabe: manage.py kh_import kochbuch < datei.json"

    def add_arguments(self, parser):
        parser.add_argument("kategorie", choices=KhRezept.Kategorie.values)
        parser.add_argument("--ersetzen", action="store_true", help="Vorhandene Rezepte überschreiben")

    def handle(self, *args, kategorie, ersetzen, **options):
        try:
            daten = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        except ValueError as e:
            raise CommandError(f"Kein gültiges JSON: {e}")
        if isinstance(daten, dict) and "recipes" in daten:
            daten = daten["recipes"]
        eintraege, fehler = [], []
        for roh in daten if isinstance(daten, list) else [daten]:
            rezept = raeume_auf(roh)
            gefunden = pruefe(rezept)
            if gefunden:
                fehler += [f"{roh.get('title') if isinstance(roh, dict) else roh}: {x}" for x in gefunden]
                continue
            kennung = dienste.import_kennung(roh)
            if not ersetzen and KhRezept.objects.filter(kennung=kennung).exists():
                self.stdout.write(f"übersprungen, schon vorhanden: {kennung}")
                continue
            eintraege.append((kennung, rezept))
        if fehler:
            raise CommandError("Nichts importiert:\n  " + "\n  ".join(fehler))
        dienste.importiere(eintraege, kategorie)
        for kennung, _ in eintraege:
            self.stdout.write(f"importiert: {kategorie}/{kennung}")
