"""
Formulaires de l'application.

`BootstrapFormMixin` ajoute automatiquene la classe CSS Bootstrap
appropriée (`form-control`, `form-select`, `form-check-input`) à chaque
champ, pour éviter de la répéter dans chaque formulaire.
"""
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm

from .models import Consultation, DossierMedical, Medecin, Ordonnance, Patient, RendezVous

Utilisateur = get_user_model()


class BootstrapFormMixin:
    """Ajoute les classes Bootstrap 5 à tous les champs du formulaire."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", "form-select")
            else:
                widget.attrs.setdefault("class", "form-control")


class StyledAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    """Formulaire de connexion Django, stylé Bootstrap."""
    pass


# ---------------------------------------------------------------------------
# Formulaires "back-office" (personnel)
# ---------------------------------------------------------------------------


class PatientForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Patient
        fields = ["nom", "prenom", "date_naissance", "sexe", "telephone", "adresse", "email"]
        widgets = {"date_naissance": forms.DateInput(attrs={"type": "date"})}


class MedecinForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Medecin
        fields = ["nom", "prenom", "specialite", "telephone", "email", "photo", "bio", "actif"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 3})}


class RendezVousForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = RendezVous
        fields = ["patient", "medecin", "date_rdv", "heure_rdv", "motif", "statut"]
        widgets = {
            "date_rdv": forms.DateInput(attrs={"type": "date"}),
            "heure_rdv": forms.TimeInput(attrs={"type": "time"}),
        }


class OrdonnanceForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Ordonnance
        fields = ["patient", "medecin", "consultation", "medicaments", "posologie", "duree_traitement", "remarques"]
        widgets = {
            "medicaments": forms.Textarea(attrs={"rows": 4, "placeholder": "Ex : Paracétamol 500mg — 1 comprimé 3x/jour"}),
            "posologie": forms.Textarea(attrs={"rows": 2}),
            "remarques": forms.Textarea(attrs={"rows": 2}),
        }


class ConsultationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Consultation
        fields = ["medecin", "rendez_vous", "diagnostic", "traitement"]
        widgets = {
            "diagnostic": forms.Textarea(attrs={"rows": 3}),
            "traitement": forms.Textarea(attrs={"rows": 3}),
        }


class DossierMedicalForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DossierMedical
        fields = ["antecedents", "allergies"]
        widgets = {
            "antecedents": forms.Textarea(attrs={"rows": 3}),
            "allergies": forms.Textarea(attrs={"rows": 3}),
        }


# ---------------------------------------------------------------------------
# Formulaires "espace public / patient"
# ---------------------------------------------------------------------------


class PatientRegisterForm(BootstrapFormMixin, forms.Form):
    """Inscription publique : crée à la fois l'Utilisateur et la fiche Patient."""

    prenom = forms.CharField(max_length=100, label="Prénom")
    nom = forms.CharField(max_length=100, label="Nom")
    email = forms.EmailField(label="Adresse e-mail")
    telephone = forms.CharField(max_length=20, required=False, label="Téléphone")
    username = forms.CharField(max_length=150, label="Nom d'utilisateur")
    password = forms.CharField(widget=forms.PasswordInput, label="Mot de passe")
    confirm_password = forms.CharField(widget=forms.PasswordInput, label="Confirmer le mot de passe")

    def clean_username(self):
        username = self.cleaned_data["username"]
        if Utilisateur.objects.filter(username=username).exists():
            raise forms.ValidationError("Ce nom d'utilisateur est déjà pris.")
        return username

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") and cleaned.get("confirm_password"):
            if cleaned["password"] != cleaned["confirm_password"]:
                raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return cleaned

    def save(self):
        data = self.cleaned_data
        user = Utilisateur.objects.create_user(
            username=data["username"],
            password=data["password"],
            email=data["email"],
            first_name=data["prenom"],
            last_name=data["nom"],
            role=Utilisateur.Role.PATIENT,
        )
        patient = Patient.objects.create(
            utilisateur=user,
            nom=data["nom"],
            prenom=data["prenom"],
            telephone=data["telephone"],
            email=data["email"],
        )
        return user, patient


class PublicBookingForm(BootstrapFormMixin, forms.ModelForm):
    """Prise de rendez-vous côté patient (spécialité + médecin + créneau)."""

    specialite = forms.ChoiceField(label="Spécialité", required=False)

    class Meta:
        model = RendezVous
        fields = ["specialite", "medecin", "date_rdv", "heure_rdv", "motif"]
        widgets = {
            "date_rdv": forms.DateInput(attrs={"type": "date"}),
            "heure_rdv": forms.TimeInput(attrs={"type": "time"}),
            "motif": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        specialites = Medecin.objects.filter(actif=True).values_list("specialite", flat=True).distinct()
        self.fields["specialite"].choices = [("", "Toutes les spécialités")] + [(s, s) for s in specialites]
        self.fields["medecin"].queryset = Medecin.objects.filter(actif=True)
        self.fields["medecin"].label_from_instance = lambda m: f"Dr {m.prenom} {m.nom} — {m.specialite}"
