from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.cache import never_cache

from apps.kh.zugang import darf_bearbeiten, sperrgrund


@never_cache
def kh_zugang(request):
    """
    Zugangsprüfung für die Rezept-App (kh.rundballen24.de).
    200 = Zugang, 401 = nicht angemeldet, 403 = angemeldet, aber (noch) kein Zugang.
    """
    user = request.user
    grund = sperrgrund(user)
    if grund == "anmelden":
        return JsonResponse({"grund": grund}, status=401)
    daten = {
        "name": user.get_full_name() or user.username,
        "rolle": user.get_role_display(),
        "bearbeiten": darf_bearbeiten(user),
        "csrf": get_token(request),
    }
    if grund:
        return JsonResponse({**daten, "grund": grund}, status=403)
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
