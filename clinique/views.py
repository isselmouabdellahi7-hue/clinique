"""
Vues de l'application Clinique.

Organisation du fichier :
    1. Pages publiques (accueil, à propos, services, médecins, contact)
    2. Authentification (connexion avec redirection selon le rôle)
    3. Espace patient (inscription, prise de RDV, mes rendez-vous, profil, notifications)
    4. Tableau de bord + statistiques (personnel)
    5. CRUD Patients / Médecins / Rendez-vous / Ordonnances / Spécialités (personnel)
    6. Recherche globale
    7. Espace médecin (avec confirmation/annulation des rendez-vous)
    8. Espace réceptionniste
    9. Vue AJAX (filtrage des médecins par spécialité)
"""
import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView, View

from .forms import (
    MedecinForm,
    OrdonnanceForm,
    PatientForm,
    PatientRegisterForm,
    PublicBookingForm,
    RendezVousForm,
    SpecialiteForm,
    StyledAuthenticationForm,
)
from .mixins import (
    AdminOrReceptionRequiredMixin,
    AdminRequiredMixin,
    MedecinOrAdminRequiredMixin,
    MedecinRequiredMixin,
    PatientRequiredMixin,
    StaffRequiredMixin,
)
from .models import (
    Consultation,
    DossierMedical,
    Medecin,
    Notification,
    Ordonnance,
    Patient,
    RendezVous,
    Specialite,
    Utilisateur,
)


# ===========================================================================
# 1. Pages publiques
# ===========================================================================


class HomeView(TemplateView):
    """Page d'accueil publique."""

    template_name = "clinique/public/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["medecins"] = Medecin.objects.filter(actif=True)[:4]
        return context


class AboutView(TemplateView):
    """Page « À propos » (qui sommes-nous)."""

    template_name = "clinique/public/about.html"


class ServicesView(TemplateView):
    """Page « Nos services »."""

    template_name = "clinique/public/services.html"


class DoctorsPublicView(ListView):
    """Page publique listant les médecins de la clinique."""

    model = Medecin
    template_name = "clinique/public/doctors.html"
    context_object_name = "medecins"

    def get_queryset(self):
        return Medecin.objects.filter(actif=True)


# ===========================================================================
# 2. Authentification
# ===========================================================================


class CliniqueLoginView(LoginView):
    """Connexion commune à tous les rôles : redirige ensuite vers le bon espace."""

    template_name = "registration/login.html"
    authentication_form = StyledAuthenticationForm

    def get_success_url(self):
        user = self.request.user
        if user.is_patient_role:
            return reverse_lazy("patient_my_appointments")
        if user.is_medecin:
            return reverse_lazy("medecin_espace")
        if user.is_reception:
            return reverse_lazy("reception_espace")
        return reverse_lazy("dashboard")


# ===========================================================================
# 3. Espace patient
# ===========================================================================


def patient_register(request):
    """Inscription publique : crée l'Utilisateur ET la fiche Patient liée."""
    if request.method == "POST":
        form = PatientRegisterForm(request.POST)
        if form.is_valid():
            user, patient = form.save()
            login(request, user)
            # E-mail de bienvenue (voir EMAIL_BACKEND dans settings.py).
            if patient.email:
                send_mail(
                    subject="Bienvenue chez Clinique",
                    message=(
                        f"Bonjour {patient.prenom},\n\n"
                        "Votre compte patient a été créé avec succès sur Clinique.\n"
                        "Vous pouvez dès maintenant prendre rendez-vous avec l'un de nos médecins.\n\n"
                        "— L'équipe Clinique"
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[patient.email],
                    fail_silently=True,
                )
            messages.success(request, "Votre compte a été créé avec succès. Bienvenue !")
            return redirect("patient_book_appointment")
    else:
        form = PatientRegisterForm()
    return render(request, "clinique/public/register.html", {"form": form})


class PatientBookAppointmentView(PatientRequiredMixin, View):
    """Le patient choisit une spécialité, un médecin et un créneau.

    Le RendezVous créé utilise le même modèle que celui du personnel :
    il apparaît donc immédiatement dans /admin/ et dans le tableau de
    bord (réceptionniste / médecin concerné)."""

    template_name = "clinique/public/book_appointment.html"

    def get(self, request):
        form = PublicBookingForm()
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = PublicBookingForm(request.POST)
        patient = getattr(request.user, "patient", None)
        if form.is_valid() and patient is not None:
            rdv = form.save(commit=False)
            rdv.patient = patient
            rdv.statut = RendezVous.Statut.PLANIFIE
            rdv.save()
            messages.success(request, "Votre rendez-vous a été enregistré avec succès.")
            return redirect("patient_my_appointments")
        return render(request, self.template_name, {"form": form})


class PatientMyAppointmentsView(PatientRequiredMixin, ListView):
    template_name = "clinique/public/my_appointments.html"
    context_object_name = "rendez_vous"

    def get_queryset(self):
        patient = getattr(self.request.user, "patient", None)
        if patient is None:
            return RendezVous.objects.none()
        return RendezVous.objects.filter(patient=patient).select_related("medecin")


class PatientProfileUpdateView(PatientRequiredMixin, UpdateView):
    """Le patient modifie ses propres informations (profil)."""

    model = Patient
    form_class = PatientForm
    template_name = "clinique/public/profile.html"
    success_url = reverse_lazy("patient_profile")

    def get_object(self, queryset=None):
        return get_object_or_404(Patient, utilisateur=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Votre profil a été mis à jour.")
        return super().form_valid(form)


class PatientNotificationsView(PatientRequiredMixin, ListView):
    """Liste des notifications du patient connecté (confirmations, annulations...)."""

    template_name = "clinique/public/notifications.html"
    context_object_name = "notifications"

    def get_queryset(self):
        patient = getattr(self.request.user, "patient", None)
        if patient is None:
            return Notification.objects.none()
        qs = Notification.objects.filter(patient=patient)
        # Marque comme lues au moment de la consultation.
        qs.filter(lue=False).update(lue=True)
        return qs


# ===========================================================================
# 4. Tableau de bord + statistiques (personnel)
# ===========================================================================


class DashboardView(StaffRequiredMixin, TemplateView):
    """Tableau de bord professionnel : indicateurs clés + graphiques."""

    template_name = "clinique/dashboard/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()

        context["nb_patients"] = Patient.objects.count()
        context["nb_medecins"] = Medecin.objects.filter(actif=True).count()
        context["nb_rdv_aujourdhui"] = RendezVous.objects.filter(date_rdv=today).count()
        context["nb_ordonnances_mois"] = Ordonnance.objects.filter(
            date_prescription__month=today.month, date_prescription__year=today.year
        ).count()

        context["prochains_rdv"] = (
            RendezVous.objects.select_related("patient", "medecin")
            .filter(date_rdv__gte=today)
            .order_by("date_rdv", "heure_rdv")[:6]
        )

        # Rendez-vous par jour sur les 7 derniers jours (pour le graphique)
        jours, totaux = [], []
        for i in range(6, -1, -1):
            jour = today - timedelta(days=i)
            jours.append(jour.strftime("%d/%m"))
            totaux.append(RendezVous.objects.filter(date_rdv=jour).count())
        context["chart_jours"] = json.dumps(jours)
        context["chart_totaux"] = json.dumps(totaux)

        # Répartition des rendez-vous par statut (pour le graphique en anneau)
        repartition = RendezVous.objects.values("statut").annotate(total=Count("id"))
        labels_statut = {s.value: s.label for s in RendezVous.Statut}
        context["chart_statut_labels"] = json.dumps([labels_statut.get(r["statut"], r["statut"]) for r in repartition])
        context["chart_statut_totaux"] = json.dumps([r["total"] for r in repartition])

        # Top médecins par nombre de rendez-vous
        context["top_medecins"] = (
            Medecin.objects.annotate(nb_rdv=Count("rendez_vous")).order_by("-nb_rdv")[:5]
        )
        return context


# ===========================================================================
# 5. CRUD Patients
# ===========================================================================


class PatientListView(StaffRequiredMixin, ListView):
    model = Patient
    template_name = "clinique/dashboard/patient_list.html"
    context_object_name = "patients"
    paginate_by = 15

    def get_queryset(self):
        qs = Patient.objects.all()
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(telephone__icontains=q))
        return qs


class PatientDetailView(StaffRequiredMixin, DetailView):
    model = Patient
    template_name = "clinique/dashboard/patient_detail.html"
    context_object_name = "patient"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dossier, _ = DossierMedical.objects.get_or_create(patient=self.object)
        context["dossier"] = dossier
        context["consultations"] = dossier.consultations.all()
        context["rendez_vous"] = self.object.rendez_vous.select_related("medecin")
        context["ordonnances"] = self.object.ordonnances.select_related("medecin")
        return context


class PatientCreateView(AdminOrReceptionRequiredMixin, CreateView):
    model = Patient
    form_class = PatientForm
    template_name = "clinique/dashboard/patient_form.html"
    success_url = reverse_lazy("patient_list")

    def form_valid(self, form):
        messages.success(self.request, "Patient ajouté avec succès.")
        return super().form_valid(form)


class PatientUpdateView(AdminOrReceptionRequiredMixin, UpdateView):
    model = Patient
    form_class = PatientForm
    template_name = "clinique/dashboard/patient_form.html"
    success_url = reverse_lazy("patient_list")

    def form_valid(self, form):
        messages.success(self.request, "Fiche patient mise à jour.")
        return super().form_valid(form)


class PatientDeleteView(AdminOrReceptionRequiredMixin, DeleteView):
    model = Patient
    template_name = "clinique/dashboard/confirm_delete.html"
    success_url = reverse_lazy("patient_list")

    def form_valid(self, form):
        messages.success(self.request, "Patient supprimé.")
        return super().form_valid(form)


# ===========================================================================
# 5bis. CRUD Médecins
# ===========================================================================


class MedecinListView(StaffRequiredMixin, ListView):
    model = Medecin
    template_name = "clinique/dashboard/medecin_list.html"
    context_object_name = "medecins"
    paginate_by = 15

    def get_queryset(self):
        qs = Medecin.objects.all()
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(specialite__nom__icontains=q))
        return qs


class MedecinCreateView(AdminOrReceptionRequiredMixin, CreateView):
    model = Medecin
    form_class = MedecinForm
    template_name = "clinique/dashboard/medecin_form.html"
    success_url = reverse_lazy("medecin_list")

    def form_valid(self, form):
        messages.success(self.request, "Médecin ajouté avec succès.")
        return super().form_valid(form)


class MedecinUpdateView(AdminOrReceptionRequiredMixin, UpdateView):
    model = Medecin
    form_class = MedecinForm
    template_name = "clinique/dashboard/medecin_form.html"
    success_url = reverse_lazy("medecin_list")

    def form_valid(self, form):
        messages.success(self.request, "Fiche médecin mise à jour.")
        return super().form_valid(form)


class MedecinDeleteView(AdminOrReceptionRequiredMixin, DeleteView):
    model = Medecin
    template_name = "clinique/dashboard/confirm_delete.html"
    success_url = reverse_lazy("medecin_list")

    def form_valid(self, form):
        messages.success(self.request, "Médecin supprimé.")
        return super().form_valid(form)


# ===========================================================================
# 5bis-2. CRUD Spécialités (réservé à l'administrateur)
# ===========================================================================


class SpecialiteListView(StaffRequiredMixin, ListView):
    model = Specialite
    template_name = "clinique/dashboard/specialite_list.html"
    context_object_name = "specialites"

    def get_queryset(self):
        return Specialite.objects.annotate(nb_medecins=Count("medecins"))


class SpecialiteCreateView(AdminRequiredMixin, CreateView):
    model = Specialite
    form_class = SpecialiteForm
    template_name = "clinique/dashboard/specialite_form.html"
    success_url = reverse_lazy("specialite_list")

    def form_valid(self, form):
        messages.success(self.request, "Spécialité ajoutée avec succès.")
        return super().form_valid(form)


class SpecialiteUpdateView(AdminRequiredMixin, UpdateView):
    model = Specialite
    form_class = SpecialiteForm
    template_name = "clinique/dashboard/specialite_form.html"
    success_url = reverse_lazy("specialite_list")

    def form_valid(self, form):
        messages.success(self.request, "Spécialité mise à jour.")
        return super().form_valid(form)


class SpecialiteDeleteView(AdminRequiredMixin, DeleteView):
    model = Specialite
    template_name = "clinique/dashboard/confirm_delete.html"
    success_url = reverse_lazy("specialite_list")

    def form_valid(self, form):
        from django.db.models import ProtectedError

        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "Impossible de supprimer cette spécialité : des médecins y sont encore rattachés.",
            )
            return redirect("specialite_list")
        messages.success(self.request, "Spécialité supprimée.")
        return response


# ===========================================================================
# 5ter. CRUD Rendez-vous
# ===========================================================================


class RendezVousListView(StaffRequiredMixin, ListView):
    model = RendezVous
    template_name = "clinique/dashboard/rendezvous_list.html"
    context_object_name = "rendez_vous_liste"
    paginate_by = 20

    def get_queryset(self):
        qs = RendezVous.objects.select_related("patient", "medecin")
        # Un médecin ne voit que ses propres rendez-vous
        user = self.request.user
        if user.is_medecin and hasattr(user, "medecin"):
            qs = qs.filter(medecin=user.medecin)
        statut = self.request.GET.get("statut")
        if statut:
            qs = qs.filter(statut=statut)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["statuts"] = RendezVous.Statut.choices
        return context


class RendezVousCreateView(AdminOrReceptionRequiredMixin, CreateView):
    model = RendezVous
    form_class = RendezVousForm
    template_name = "clinique/dashboard/rendezvous_form.html"
    success_url = reverse_lazy("rendezvous_list")

    def form_valid(self, form):
        form.instance.cree_par = self.request.user
        messages.success(self.request, "Rendez-vous planifié avec succès.")
        return super().form_valid(form)


class RendezVousUpdateView(StaffRequiredMixin, UpdateView):
    """Mise à jour ouverte à tout le personnel (ex : un médecin qui confirme
    ou termine un rendez-vous), pas seulement à la réception."""

    model = RendezVous
    form_class = RendezVousForm
    template_name = "clinique/dashboard/rendezvous_form.html"
    success_url = reverse_lazy("rendezvous_list")

    def form_valid(self, form):
        messages.success(self.request, "Rendez-vous mis à jour.")
        return super().form_valid(form)


class RendezVousDeleteView(AdminOrReceptionRequiredMixin, DeleteView):
    model = RendezVous
    template_name = "clinique/dashboard/confirm_delete.html"
    success_url = reverse_lazy("rendezvous_list")

    def form_valid(self, form):
        messages.success(self.request, "Rendez-vous supprimé.")
        return super().form_valid(form)


# ===========================================================================
# 5quater. CRUD Ordonnances (prescriptions)
# ===========================================================================


class OrdonnanceListView(StaffRequiredMixin, ListView):
    model = Ordonnance
    template_name = "clinique/dashboard/ordonnance_list.html"
    context_object_name = "ordonnances"
    paginate_by = 15

    def get_queryset(self):
        qs = Ordonnance.objects.select_related("patient", "medecin")
        user = self.request.user
        if user.is_medecin and hasattr(user, "medecin"):
            qs = qs.filter(medecin=user.medecin)
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(patient__nom__icontains=q) | Q(patient__prenom__icontains=q))
        return qs


class OrdonnanceCreateView(MedecinOrAdminRequiredMixin, CreateView):
    model = Ordonnance
    form_class = OrdonnanceForm
    template_name = "clinique/dashboard/ordonnance_form.html"
    success_url = reverse_lazy("ordonnance_list")

    def get_initial(self):
        initial = super().get_initial()
        user = self.request.user
        if user.is_medecin and hasattr(user, "medecin"):
            initial["medecin"] = user.medecin
        return initial

    def form_valid(self, form):
        messages.success(self.request, "Ordonnance créée avec succès.")
        return super().form_valid(form)


class OrdonnanceUpdateView(MedecinOrAdminRequiredMixin, UpdateView):
    model = Ordonnance
    form_class = OrdonnanceForm
    template_name = "clinique/dashboard/ordonnance_form.html"
    success_url = reverse_lazy("ordonnance_list")

    def form_valid(self, form):
        messages.success(self.request, "Ordonnance mise à jour.")
        return super().form_valid(form)


class OrdonnanceDeleteView(MedecinOrAdminRequiredMixin, DeleteView):
    model = Ordonnance
    template_name = "clinique/dashboard/confirm_delete.html"
    success_url = reverse_lazy("ordonnance_list")

    def form_valid(self, form):
        messages.success(self.request, "Ordonnance supprimée.")
        return super().form_valid(form)


# ===========================================================================
# 6. Recherche globale
# ===========================================================================


class RechercheGlobaleView(StaffRequiredMixin, TemplateView):
    """Recherche transversale sur les patients, médecins et rendez-vous."""

    template_name = "clinique/dashboard/recherche.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        q = self.request.GET.get("q", "").strip()
        context["q"] = q
        if q:
            context["patients"] = Patient.objects.filter(
                Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(telephone__icontains=q) | Q(email__icontains=q)
            )
            context["medecins"] = Medecin.objects.filter(
                Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(specialite__icontains=q)
            )
            context["rendez_vous"] = RendezVous.objects.select_related("patient", "medecin").filter(
                Q(motif__icontains=q) | Q(patient__nom__icontains=q) | Q(medecin__nom__icontains=q)
            )
        else:
            context["patients"] = context["medecins"] = context["rendez_vous"] = []
        return context


# ===========================================================================
# 7. Espace médecin
# ===========================================================================


class MedecinEspaceView(MedecinRequiredMixin, TemplateView):
    """Tableau de bord personnel du médecin connecté."""

    template_name = "clinique/dashboard/medecin_espace.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        medecin = getattr(self.request.user, "medecin", None)
        today = timezone.localdate()
        if medecin:
            context["medecin"] = medecin
            context["rdv_aujourdhui"] = RendezVous.objects.filter(
                medecin=medecin, date_rdv=today
            ).select_related("patient")
            context["prochains_rdv"] = RendezVous.objects.filter(
                medecin=medecin, date_rdv__gte=today
            ).select_related("patient")[:8]
            context["mes_patients"] = (
                Patient.objects.filter(rendez_vous__medecin=medecin).distinct()
            )
            context["nb_ordonnances"] = Ordonnance.objects.filter(medecin=medecin).count()
            context["historique_rdv"] = RendezVous.objects.filter(
                medecin=medecin, date_rdv__lt=today
            ).select_related("patient")[:10]
        return context


class RendezVousStatusUpdateView(MedecinRequiredMixin, View):
    """Le médecin confirme ou annule l'un de ses rendez-vous.

    À chaque changement de statut : une Notification est créée pour le
    patient ET un e-mail lui est envoyé (voir EMAIL_BACKEND dans settings.py).
    """

    def post(self, request, pk, action):
        medecin = getattr(request.user, "medecin", None)
        rdv = get_object_or_404(RendezVous, pk=pk, medecin=medecin)

        if action == "confirmer":
            rdv.statut = RendezVous.Statut.CONFIRME
            message = f"Votre rendez-vous du {rdv.date_rdv:%d/%m/%Y} à {rdv.heure_rdv:%H:%M} a été confirmé."
        elif action == "annuler":
            rdv.statut = RendezVous.Statut.ANNULE
            message = f"Votre rendez-vous du {rdv.date_rdv:%d/%m/%Y} à {rdv.heure_rdv:%H:%M} a été annulé."
        else:
            messages.error(request, "Action inconnue.")
            return redirect("medecin_espace")

        rdv.save()

        # Notification dans l'espace patient
        Notification.objects.create(patient=rdv.patient, rendez_vous=rdv, message=message)

        # E-mail au patient
        if rdv.patient.email:
            send_mail(
                subject="Mise à jour de votre rendez-vous — Clinique",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[rdv.patient.email],
                fail_silently=True,
            )

        messages.success(request, "Statut du rendez-vous mis à jour, patient notifié par e-mail.")
        return redirect(request.META.get("HTTP_REFERER") or reverse_lazy("medecin_espace"))


# ===========================================================================
# 8. Espace réceptionniste
# ===========================================================================


class ReceptionEspaceView(AdminOrReceptionRequiredMixin, TemplateView):
    """Tableau de bord dédié à l'accueil : rendez-vous du jour, actions rapides."""

    template_name = "clinique/dashboard/reception_espace.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        context["rdv_aujourdhui"] = RendezVous.objects.filter(date_rdv=today).select_related(
            "patient", "medecin"
        )
        context["nb_patients"] = Patient.objects.count()
        context["nb_rdv_semaine"] = RendezVous.objects.filter(
            date_rdv__gte=today, date_rdv__lte=today + timedelta(days=7)
        ).count()
        return context


# ===========================================================================
# 9. Vue AJAX — filtrage dynamique des médecins par spécialité
# ===========================================================================


def medecins_par_specialite(request):
    """Retourne (en JSON) la liste des médecins actifs d'une spécialité donnée.

    Appelée en JavaScript depuis la page de prise de rendez-vous
    (`book_appointment.html`) pour mettre à jour la liste des médecins
    sans recharger la page. Si `specialite_id` est vide, tous les
    médecins actifs sont renvoyés.
    """
    specialite_id = request.GET.get("specialite_id")
    medecins = Medecin.objects.filter(actif=True)
    if specialite_id:
        medecins = medecins.filter(specialite_id=specialite_id)

    data = [
        {"id": m.id, "label": f"Dr {m.prenom} {m.nom} — {m.specialite}"}
        for m in medecins.order_by("nom", "prenom")
    ]
    return JsonResponse({"medecins": data})
