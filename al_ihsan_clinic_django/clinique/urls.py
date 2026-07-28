from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    # ---------- Pages publiques ----------
    path("", views.HomeView.as_view(), name="home"),
    path("a-propos/", views.AboutView.as_view(), name="about"),
    path("services/", views.ServicesView.as_view(), name="services"),
    path("medecins/", views.DoctorsPublicView.as_view(), name="doctors_public"),

    # ---------- Authentification ----------
    path("login/", views.CliniqueLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("inscription/", views.patient_register, name="patient_register"),

    # ---------- Espace patient ----------
    path("patient/rendez-vous/prendre/", views.PatientBookAppointmentView.as_view(), name="patient_book_appointment"),
    path("patient/rendez-vous/", views.PatientMyAppointmentsView.as_view(), name="patient_my_appointments"),

    # ---------- Tableau de bord ----------
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("recherche/", views.RechercheGlobaleView.as_view(), name="recherche_globale"),

    # ---------- CRUD Patients ----------
    path("dashboard/patients/", views.PatientListView.as_view(), name="patient_list"),
    path("dashboard/patients/ajouter/", views.PatientCreateView.as_view(), name="patient_create"),
    path("dashboard/patients/<int:pk>/", views.PatientDetailView.as_view(), name="patient_detail"),
    path("dashboard/patients/<int:pk>/modifier/", views.PatientUpdateView.as_view(), name="patient_update"),
    path("dashboard/patients/<int:pk>/supprimer/", views.PatientDeleteView.as_view(), name="patient_delete"),

    # ---------- CRUD Médecins ----------
    path("dashboard/medecins/", views.MedecinListView.as_view(), name="medecin_list"),
    path("dashboard/medecins/ajouter/", views.MedecinCreateView.as_view(), name="medecin_create"),
    path("dashboard/medecins/<int:pk>/modifier/", views.MedecinUpdateView.as_view(), name="medecin_update"),
    path("dashboard/medecins/<int:pk>/supprimer/", views.MedecinDeleteView.as_view(), name="medecin_delete"),

    # ---------- CRUD Rendez-vous ----------
    path("dashboard/rendez-vous/", views.RendezVousListView.as_view(), name="rendezvous_list"),
    path("dashboard/rendez-vous/ajouter/", views.RendezVousCreateView.as_view(), name="rendezvous_create"),
    path("dashboard/rendez-vous/<int:pk>/modifier/", views.RendezVousUpdateView.as_view(), name="rendezvous_update"),
    path("dashboard/rendez-vous/<int:pk>/supprimer/", views.RendezVousDeleteView.as_view(), name="rendezvous_delete"),

    # ---------- CRUD Ordonnances ----------
    path("dashboard/ordonnances/", views.OrdonnanceListView.as_view(), name="ordonnance_list"),
    path("dashboard/ordonnances/ajouter/", views.OrdonnanceCreateView.as_view(), name="ordonnance_create"),
    path("dashboard/ordonnances/<int:pk>/modifier/", views.OrdonnanceUpdateView.as_view(), name="ordonnance_update"),
    path("dashboard/ordonnances/<int:pk>/supprimer/", views.OrdonnanceDeleteView.as_view(), name="ordonnance_delete"),

    # ---------- Espaces dédiés ----------
    path("medecin/espace/", views.MedecinEspaceView.as_view(), name="medecin_espace"),
    path("reception/espace/", views.ReceptionEspaceView.as_view(), name="reception_espace"),
]
