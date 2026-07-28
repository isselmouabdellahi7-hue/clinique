"""
Configuration de l'interface Django Admin.

Conformément au cahier des charges, Django Admin est réservé à
l'administration technique du système (utilisateurs, données brutes) :
la gestion quotidienne (patients, rendez-vous, ordonnances...) se fait
via le tableau de bord de l'application (voir clinique/views.py).
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Consultation,
    DossierMedical,
    Medecin,
    Notification,
    Ordonnance,
    Patient,
    Rapport,
    RendezVous,
    Specialite,
    Utilisateur,
)

admin.site.site_header = "Clinique — Administration"
admin.site.site_title = "Clinique"
admin.site.index_title = "Tableau de bord administrateur"


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Rôle", {"fields": ("role",)}),)
    list_display = ("username", "first_name", "last_name", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("username", "first_name", "last_name", "email")


@admin.register(Specialite)
class SpecialiteAdmin(admin.ModelAdmin):
    list_display = ("nom",)
    search_fields = ("nom",)


@admin.register(Medecin)
class MedecinAdmin(admin.ModelAdmin):
    list_display = ("nom", "prenom", "specialite", "telephone", "actif", "utilisateur")
    list_filter = ("specialite", "actif")
    search_fields = ("nom", "prenom", "specialite__nom")


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("nom", "prenom", "telephone", "date_naissance", "utilisateur")
    search_fields = ("nom", "prenom", "telephone", "email")


@admin.register(RendezVous)
class RendezVousAdmin(admin.ModelAdmin):
    list_display = ("patient", "medecin", "date_rdv", "heure_rdv", "statut")
    list_filter = ("statut", "date_rdv", "medecin")
    search_fields = ("patient__nom", "patient__prenom", "medecin__nom")


@admin.register(DossierMedical)
class DossierMedicalAdmin(admin.ModelAdmin):
    list_display = ("patient", "date_creation")


@admin.register(Consultation)
class ConsultationAdmin(admin.ModelAdmin):
    list_display = ("dossier", "medecin", "date_consultation")
    list_filter = ("medecin",)


@admin.register(Ordonnance)
class OrdonnanceAdmin(admin.ModelAdmin):
    list_display = ("patient", "medecin", "date_prescription", "duree_traitement")
    list_filter = ("medecin", "date_prescription")
    search_fields = ("patient__nom", "patient__prenom", "medicaments")


@admin.register(Rapport)
class RapportAdmin(admin.ModelAdmin):
    list_display = ("titre", "consultation", "date_generation")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("patient", "message", "lue", "date_creation")
    list_filter = ("lue",)
    search_fields = ("patient__nom", "patient__prenom", "message")
