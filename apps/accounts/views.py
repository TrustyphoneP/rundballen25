from django.conf import settings
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.cache import never_cache


@never_cache
def kh_zugang(request):
    """
    Zugangsprüfung für die Rezept-App (kh.rundballen24.de).
    nginx fragt hier vor jeder Auslieferung der Rezepte nach und wertet nur den Status aus:
    200 = Zugang, 401 = nicht angemeldet, 403 = angemeldet, aber (noch) kein Zugang.
    Die App selbst nutzt zusätzlich den Inhalt.
    """
    user = request.user
    if not user.is_authenticated:
        return JsonResponse({"grund": "anmelden"}, status=401)
    daten = {
        "name": user.get_full_name() or user.username,
        "rolle": user.get_role_display(),
        "csrf": get_token(request),
    }
    if user.must_change_password:
        return JsonResponse({**daten, "grund": "passwort"}, status=403)
    if settings.KH_ROLLEN and user.role not in settings.KH_ROLLEN and not user.is_superuser:
        return JsonResponse({**daten, "grund": "rolle"}, status=403)
    return JsonResponse(daten)


@login_required
def force_password_change(request):
    """Erzwingt Passwortänderung beim ersten Login."""
    if not request.user.must_change_password:
        return redirect("camps:dashboard")

    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            user.must_change_password = False
            user.save(update_fields=["must_change_password"])
            update_session_auth_hash(request, user)
            messages.success(request, "Passwort erfolgreich geändert.")
            return redirect("camps:dashboard")
    else:
        form = PasswordChangeForm(request.user)

    return render(request, "accounts/force_password_change.html", {"form": form})
