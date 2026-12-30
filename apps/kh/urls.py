from django.urls import path

from . import views

app_name = "kh"

# nginx bildet auf kh.rundballen24.de ab: /rezepte.json -> /kh/rezepte.json, /api/ -> /kh/api/
urlpatterns = [
    path("rezepte.json",                views.alle,        name="alle"),
    path("api/rezepte/",                views.anlegen,     name="anlegen"),
    path("api/rezepte/<slug:kennung>/", views.einzeln,     name="einzeln"),
    path("api/import/",                 views.importieren, name="importieren"),
]
