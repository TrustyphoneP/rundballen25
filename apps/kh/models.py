from django.conf import settings
from django.db import models


class KhRezept(models.Model):
    """
    Rezept der Rezept-App kh.rundballen24.de. Unabhängig von apps.recipes.
    `daten` enthält das Rezept im JSON-Format der Rezeptkarten, geprüft durch rezeptformat.pruefe().
    """

    class Kategorie(models.TextChoices):
        KOCHBUCH = "kochbuch", "Kochbuch"
        FREIZEIT = "freizeit", "Freizeit"
        PIZZA    = "pizza",    "Pizza"

    kennung       = models.SlugField(max_length=80, unique=True, help_text="Steht in der Adresse")
    kategorie     = models.CharField(max_length=20, choices=Kategorie.choices)
    titel         = models.CharField(max_length=200)
    daten         = models.JSONField()
    erstellt_am   = models.DateTimeField(auto_now_add=True)
    geaendert_am  = models.DateTimeField(auto_now=True)
    geaendert_von = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="+",
    )

    class Meta:
        ordering = ["titel"]
        verbose_name = "Rezept"
        verbose_name_plural = "Rezepte"

    def __str__(self):
        return self.titel
