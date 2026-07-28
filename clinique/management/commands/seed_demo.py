"""
Commande de gestion : crée des données de démonstration
(médecins, patients, rendez-vous, comptes de connexion).

Usage :
    python manage.py seed_demo
"""
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from clinique.models import Medecin, Notification, Ordonnance, Patient, RendezVous, Specialite

Utilisateur = get_user_model()


class Command(BaseCommand):
    help = "Crée des données de démonstration pour Clinique."

    def handle(self, *args, **options):
        # --- Administrateur -------------------------------------------------
        if not Utilisateur.objects.filter(username="admin").exists():
            Utilisateur.objects.create_superuser(
                username="admin", password="admin1234", email="admin@clinique.mr",
                role=Utilisateur.Role.ADMIN, first_name="Amine", last_name="Admin",
            )
            self.stdout.write(self.style.SUCCESS("Compte administrateur créé : admin / admin1234"))

        # --- Réceptionniste ---------------------------------------------------
        if not Utilisateur.objects.filter(username="reception").exists():
            Utilisateur.objects.create_user(
                username="reception", password="reception1234", email="reception@clinique.mr",
                role=Utilisateur.Role.RECEPTION, first_name="Salma", last_name="Réception",
            )
            self.stdout.write(self.style.SUCCESS("Compte réceptionniste créé : reception / reception1234"))

        # --- Spécialités ---------------------------------------------------
        noms_specialites = ["Cardiologie", "Pédiatrie", "Dermatologie", "Médecine générale", "Gynécologie"]
        specialites = {}
        for nom in noms_specialites:
            spec, _ = Specialite.objects.get_or_create(nom=nom)
            specialites[nom] = spec
        self.stdout.write(self.style.SUCCESS(f"{len(specialites)} spécialités prêtes."))

        # --- Médecins ----------------------------------------------------------
        medecins_data = [
            ("Amina", "Sow", "Cardiologie"),
            ("Moussa", "Ba", "Pédiatrie"),
            ("Fatou", "N'Diaye", "Dermatologie"),
            ("Sidi", "Ahmed", "Médecine générale"),
        ]
        medecins = []
        for i, (prenom, nom, specialite_nom) in enumerate(medecins_data):
            username = f"medecin{i+1}"
            user, created = Utilisateur.objects.get_or_create(
                username=username,
                defaults=dict(email=f"{username}@clinique.mr", role=Utilisateur.Role.MEDECIN,
                              first_name=prenom, last_name=nom),
            )
            if created:
                user.set_password("medecin1234")
                user.save()
            medecin, _ = Medecin.objects.get_or_create(
                utilisateur=user,
                defaults=dict(
                    nom=nom, prenom=prenom, specialite=specialites[specialite_nom],
                    telephone="+222 45 00 00 00", actif=True,
                ),
            )
            medecins.append(medecin)
        self.stdout.write(self.style.SUCCESS(f"{len(medecins)} médecins prêts (mot de passe : medecin1234)."))

        # --- Patients ------------------------------------------------------
        patients_data = [
            ("Fatima", "Diallo"), ("Ahmed", "Fall"), ("Mariem", "Camara"), ("Khadija", "Traoré"),
        ]
        patients = []
        for i, (prenom, nom) in enumerate(patients_data):
            username = f"patient{i+1}"
            user, created = Utilisateur.objects.get_or_create(
                username=username,
                defaults=dict(email=f"{username}@example.com", role=Utilisateur.Role.PATIENT,
                              first_name=prenom, last_name=nom),
            )
            if created:
                user.set_password("patient1234")
                user.save()
            patient, _ = Patient.objects.get_or_create(
                utilisateur=user,
                defaults=dict(nom=nom, prenom=prenom, telephone="+222 46 00 00 00"),
            )
            patients.append(patient)
        self.stdout.write(self.style.SUCCESS(f"{len(patients)} patients prêts (mot de passe : patient1234)."))

        # --- Rendez-vous -----------------------------------------------------
        today = timezone.localdate()
        statuts = [RendezVous.Statut.PLANIFIE, RendezVous.Statut.CONFIRME, RendezVous.Statut.TERMINE]
        created_count = 0
        for i in range(10):
            patient = random.choice(patients)
            medecin = random.choice(medecins)
            date_rdv = today + timedelta(days=random.randint(-5, 10))
            heure = f"{random.randint(8, 17):02d}:{random.choice(['00', '30'])}"
            if not RendezVous.objects.filter(patient=patient, medecin=medecin, date_rdv=date_rdv).exists():
                RendezVous.objects.create(
                    patient=patient, medecin=medecin, date_rdv=date_rdv, heure_rdv=heure,
                    motif="Consultation de routine", statut=random.choice(statuts),
                )
                created_count += 1
        self.stdout.write(self.style.SUCCESS(f"{created_count} rendez-vous de démonstration créés."))

        # --- Ordonnances -------------------------------------------------------
        if not Ordonnance.objects.exists():
            Ordonnance.objects.create(
                patient=patients[0], medecin=medecins[0],
                medicaments="Paracétamol 500mg — 1 comprimé, 3x/jour",
                posologie="Après les repas, pendant 5 jours",
                duree_traitement="5 jours",
            )
            self.stdout.write(self.style.SUCCESS("1 ordonnance de démonstration créée."))

        # --- Notification de démonstration --------------------------------------
        if not Notification.objects.exists():
            Notification.objects.create(
                patient=patients[0],
                message="Votre rendez-vous a été confirmé par le médecin.",
            )
            self.stdout.write(self.style.SUCCESS("1 notification de démonstration créée."))

        self.stdout.write(self.style.SUCCESS("\nDonnées de démonstration prêtes ! Voir README.md pour les identifiants."))
