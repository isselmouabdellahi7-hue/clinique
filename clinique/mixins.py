"""
Mixins de contrôle d'accès basés sur le rôle de l'utilisateur (Utilisateur.role).

Utilisation :
    class MaVue(StaffRequiredMixin, ListView):
        ...
"""
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Autorise uniquement le personnel (admin, médecin, réceptionniste)."""

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_staff_member


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Réservé exclusivement à l'administrateur (ex : gestion des spécialités)."""

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_admin


class AdminOrReceptionRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Réservé à l'administrateur et à la réceptionniste (gestion complète)."""

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_admin or user.is_reception)


class MedecinRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Réservé aux comptes médecin (espace personnel du médecin)."""

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_medecin


class MedecinOrAdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Gestion des ordonnances : réservée aux médecins et à l'administrateur."""

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_medecin or user.is_admin)


class PatientRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Réservé aux comptes patient (espace personnel du patient)."""

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_patient_role
