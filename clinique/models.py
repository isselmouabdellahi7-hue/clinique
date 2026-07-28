"""
Modèles de données de l'application Clinique.

Schéma général :
    Utilisateur (auth) --1:1--> Medecin
    Utilisateur (auth) --1:1--> Patient
    Patient    --1:N--> RendezVous <--N:1-- Medecin
    Patient    --1:1--> DossierMedical --1:N--> Consultation <--N:1-- Medecin
    Consultation --1:N--> Ordonnance (prescription)
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class Utilisateur(AbstractUser):
    """
    Utilisateur du système. Le champ `role` pilote les permissions et
    l'espace affiché après connexion : administrateur, médecin,
    réceptionniste ou patient.
    """

    class Role(models.TextChoices):
        ADMIN = "admin", "Administrateur"
        MEDECIN = "medecin", "Médecin"
        RECEPTION = "reception", "Réceptionniste"
        PATIENT = "patient", "Patient"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.RECEPTION)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_medecin(self):
        return self.role == self.Role.MEDECIN

    @property
    def is_reception(self):
        return self.role == self.Role.RECEPTION

    @property
    def is_patient_role(self):
        return self.role == self.Role.PATIENT

    @property
    def is_staff_member(self):
        """Administrateur, médecin ou réceptionniste : accès au back-office."""
        return self.role in (self.Role.ADMIN, self.Role.MEDECIN, self.Role.RECEPTION)


class Specialite(models.Model):
    """Spécialité médicale (ex : Cardiologie, Pédiatrie...), gérée par l'administrateur."""

    nom = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = "Spécialité"
        verbose_name_plural = "Spécialités"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Medecin(models.Model):
    """Fiche médecin, liée en option à un compte de connexion (role=medecin)."""

    utilisateur = models.OneToOneField(
        Utilisateur, on_delete=models.CASCADE, related_name="medecin", null=True, blank=True
    )
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    specialite = models.ForeignKey(
        Specialite, on_delete=models.PROTECT, related_name="medecins", null=True
    )
    telephone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    photo = models.ImageField(upload_to="medecins/", blank=True, null=True)
    bio = models.TextField(blank=True, help_text="Courte présentation affichée sur le site public.")
    actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Médecin"
        verbose_name_plural = "Médecins"
        ordering = ["nom", "prenom"]

    def __str__(self):
        return f"Dr {self.prenom} {self.nom} ({self.specialite})"

    @property
    def nom_complet(self):
        return f"Dr {self.prenom} {self.nom}"


class Patient(models.Model):
    """Fiche patient, liée en option à un compte de connexion (role=patient)."""

    class Sexe(models.TextChoices):
        HOMME = "H", "Homme"
        FEMME = "F", "Femme"

    utilisateur = models.OneToOneField(
        Utilisateur, on_delete=models.CASCADE, related_name="patient", null=True, blank=True
    )
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    date_naissance = models.DateField(null=True, blank=True)
    sexe = models.CharField(max_length=1, choices=Sexe.choices, blank=True)
    telephone = models.CharField(max_length=20, blank=True)
    adresse = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    date_inscription = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nom", "prenom"]

    def __str__(self):
        return f"{self.prenom} {self.nom}"

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    def get_dossier(self):
        return getattr(self, "dossier_medical", None)


class RendezVous(models.Model):
    """Planification des rendez-vous."""

    class Statut(models.TextChoices):
        PLANIFIE = "planifie", "En attente"
        CONFIRME = "confirme", "Confirmé"
        ANNULE = "annule", "Annulé"
        TERMINE = "termine", "Terminé"

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="rendez_vous")
    medecin = models.ForeignKey(Medecin, on_delete=models.CASCADE, related_name="rendez_vous")
    cree_par = models.ForeignKey(
        Utilisateur, on_delete=models.SET_NULL, null=True, blank=True, related_name="rendez_vous_geres"
    )
    date_rdv = models.DateField()
    heure_rdv = models.TimeField()
    motif = models.CharField(max_length=255, blank=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.PLANIFIE)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Rendez-vous"
        verbose_name_plural = "Rendez-vous"
        ordering = ["-date_rdv", "-heure_rdv"]

    def __str__(self):
        return f"{self.patient} - Dr {self.medecin.nom} le {self.date_rdv} à {self.heure_rdv}"


class DossierMedical(models.Model):
    """Dossier médical du patient (relation 1-1 avec Patient)."""

    patient = models.OneToOneField(Patient, on_delete=models.CASCADE, related_name="dossier_medical")
    date_creation = models.DateTimeField(auto_now_add=True)
    antecedents = models.TextField(blank=True)
    allergies = models.TextField(blank=True)

    class Meta:
        verbose_name = "Dossier médical"
        verbose_name_plural = "Dossiers médicaux"

    def __str__(self):
        return f"Dossier de {self.patient}"


class Consultation(models.Model):
    """Une consultation rattachée à un dossier médical et à un médecin."""

    dossier = models.ForeignKey(DossierMedical, on_delete=models.CASCADE, related_name="consultations")
    medecin = models.ForeignKey(Medecin, on_delete=models.CASCADE, related_name="consultations")
    rendez_vous = models.ForeignKey(
        RendezVous, on_delete=models.SET_NULL, null=True, blank=True, related_name="consultation"
    )
    date_consultation = models.DateTimeField(auto_now_add=True)
    diagnostic = models.TextField(blank=True)
    traitement = models.TextField(blank=True)

    class Meta:
        ordering = ["-date_consultation"]

    def __str__(self):
        return f"Consultation {self.dossier.patient} - {self.date_consultation:%d/%m/%Y}"


class Ordonnance(models.Model):
    """Ordonnance / prescription médicale délivrée à un patient."""

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="ordonnances")
    medecin = models.ForeignKey(Medecin, on_delete=models.CASCADE, related_name="ordonnances")
    consultation = models.ForeignKey(
        Consultation, on_delete=models.SET_NULL, null=True, blank=True, related_name="ordonnances"
    )
    date_prescription = models.DateField(auto_now_add=True)
    medicaments = models.TextField(help_text="Un médicament par ligne, avec dosage.")
    posologie = models.TextField(blank=True, help_text="Instructions de prise (fréquence, durée...).")
    duree_traitement = models.CharField(max_length=100, blank=True)
    remarques = models.TextField(blank=True)

    class Meta:
        verbose_name = "Ordonnance"
        verbose_name_plural = "Ordonnances"
        ordering = ["-date_prescription"]

    def __str__(self):
        return f"Ordonnance {self.patient} - {self.date_prescription}"


class Rapport(models.Model):
    """Rapport médical généré à partir d'une consultation."""

    consultation = models.ForeignKey(Consultation, on_delete=models.CASCADE, related_name="rapports")
    titre = models.CharField(max_length=150)
    date_generation = models.DateTimeField(auto_now_add=True)
    contenu = models.TextField(blank=True)

    class Meta:
        ordering = ["-date_generation"]

    def __str__(self):
        return self.titre


class Notification(models.Model):
    """Notification affichée dans l'espace patient (ex : confirmation/annulation de RDV)."""

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="notifications")
    rendez_vous = models.ForeignKey(
        RendezVous, on_delete=models.SET_NULL, null=True, blank=True, related_name="notifications"
    )
    message = models.CharField(max_length=255)
    lue = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_creation"]

    def __str__(self):
        return f"{self.patient} — {self.message}"
