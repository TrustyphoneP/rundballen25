"""Wer darf die Rezept-App nutzen, wer darf Rezepte ändern?"""
from functools import wraps

from django.conf import settings
from django.http import JsonResponse


def sperrgrund(user):
    """None = Zugang, sonst anmelden | passwort | rolle"""
    if not user.is_authenticated:
        return "anmelden"
    if user.must_change_password:
        return "passwort"
    if settings.KH_ROLLEN and user.role not in settings.KH_ROLLEN and not user.is_superuser:
        return "rolle"
    return None


def darf_bearbeiten(user):
    return sperrgrund(user) is None and user.is_leitung()


def nur_mit_zugang(bearbeiten=False):
    def dekorator(view):
        @wraps(view)
        def innen(request, *args, **kwargs):
            grund = sperrgrund(request.user)
            if grund:
                return JsonResponse({"grund": grund, "fehler": ["Bitte neu anmelden."]}, status=401 if grund == "anmelden" else 403)
            if bearbeiten and not request.user.is_leitung():
                return JsonResponse({"grund": "bearbeiten", "fehler": ["Rezepte ändern dürfen nur Admin und Leitung."]}, status=403)
            return view(request, *args, **kwargs)
        return innen
    return dekorator
