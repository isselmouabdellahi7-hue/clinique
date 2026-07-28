# Clinique — Projet Django

Application web complète de gestion de clinique : site public, espace
patient, tableau de bord professionnel (administrateur / médecin /
réceptionniste), CRUD complet, statistiques et Django Admin.

## Stack technique

- **Django** (5.x) — SQLite par défaut (MySQL possible, voir plus bas)
- **Bootstrap 5** + **Bootstrap Icons** (via CDN)
- **Chart.js** (via CDN) pour les statistiques du tableau de bord
- **Pillow** pour les photos des médecins

---

## 1. Installation

### Prérequis
- Python 3.10+ installé
- (Optionnel) Visual Studio Code avec l'extension Python

### Étapes

```bash
# 1. Se placer dans le dossier du projet
cd al_ihsan_clinic_django

# 2. Créer un environnement virtuel
python -m venv venv

# 3. L'activer
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows

# 4. Installer les dépendances
pip install -r requirements.txt

# 5. Appliquer les migrations (crée la base SQLite automatiquement)
python manage.py makemigrations
python manage.py migrate

# 6. (Recommandé) Générer des données de démonstration
python manage.py seed_demo

# 7. Ou créer votre propre compte administrateur
python manage.py createsuperuser

# 8. Lancer le serveur
python manage.py runserver
```

Ouvrez ensuite : **http://127.0.0.1:8000/**

---

## 2. Comptes de démonstration

Si vous avez lancé `python manage.py seed_demo`, les comptes suivants sont disponibles :

| Rôle             | Identifiant  | Mot de passe     |
|------------------|--------------|------------------|
| Administrateur   | `admin`      | `admin1234`      |
| Réceptionniste   | `reception`  | `reception1234`  |
| Médecin          | `medecin1`   | `medecin1234`    |
| Patient          | `patient1`   | `patient1234`    |

L'administrateur a également accès à **Django Admin** :
http://127.0.0.1:8000/admin/

---

## 3. Structure du projet

```
al_ihsan_clinic_django/
├── manage.py
├── requirements.txt
├── db.sqlite3                  # créé après migrate
├── al_ihsan_clinic/            # configuration du projet
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── templates/                  # gabarits partagés
│   ├── base.html               # site public (navbar/footer Bootstrap)
│   └── dashboard_base.html     # back-office (sidebar)
└── clinique/                   # application principale
    ├── models.py                # Utilisateur, Medecin, Patient, RendezVous,
    │                            # DossierMedical, Consultation, Ordonnance, Rapport
    ├── forms.py                  # formulaires (Bootstrap stylés)
    ├── views.py                  # toutes les vues (voir sommaire en tête de fichier)
    ├── urls.py
    ├── admin.py                  # Django Admin (gestion système)
    ├── mixins.py                 # contrôle d'accès par rôle
    ├── management/commands/seed_demo.py
    ├── static/clinique/css/style.css
    └── templates/clinique/
        ├── public/                # site public + espace patient
        └── dashboard/             # back-office (CRUD, tableau de bord...)
```

---

## 4. Rôles et permissions

Le modèle `Utilisateur` (personnalisé) porte un champ `role` :

| Rôle          | Accès |
|---------------|-------|
| `admin`       | Accès complet : CRUD sur tout (y compris Spécialités), Django Admin, tous les espaces |
| `medecin`     | Tableau de bord, ses rendez-vous (confirmer/annuler), ses patients, ses ordonnances, Espace médecin |
| `reception`   | Gestion des patients / rendez-vous, Espace réception |
| `patient`     | Site public, inscription, prise de rendez-vous, « Mes rendez-vous », profil, notifications |

**Django Admin est réservé à l'administration technique du système**
(utilisateurs, données brutes) — la gestion quotidienne se fait via le
tableau de bord de l'application.

---

## 5. Fonctionnalités incluses

### Site public
- Accueil, À propos, Services, Médecins
- Inscription patient / Connexion / Déconnexion (e-mail de bienvenue à l'inscription)

### Espace patient
- Prise de rendez-vous : le choix de la **spécialité filtre dynamiquement la
  liste des médecins en AJAX**, sans recharger la page
- Impossible de sélectionner une **date passée** (validation navigateur + serveur)
- Suivi de « Mes rendez-vous » (statut mis à jour en temps réel : En attente,
  Confirmé, Annulé, Terminé)
- **Mon profil** : modification de ses propres informations
- **Notifications** : le patient est averti (in-app + e-mail) dès qu'un
  médecin confirme ou annule un rendez-vous

### Tableau de bord (personnel)
- Indicateurs clés (patients, médecins, rendez-vous du jour, ordonnances du mois)
- Graphiques (Chart.js) : rendez-vous des 7 derniers jours, répartition par statut
- **CRUD Patients** (créer / consulter / modifier / supprimer)
- **CRUD Médecins** (avec photo, biographie et spécialité)
- **CRUD Spécialités** (réservé à l'administrateur)
- **CRUD Rendez-vous** (avec filtre par statut)
- **CRUD Ordonnances** (prescriptions médicales)
- **Recherche globale** (patients, médecins, rendez-vous)
- **Espace médecin** dédié : planning du jour, historique, ses patients, ses
  ordonnances, et boutons **Confirmer ✅ / Annuler ❌** sur chaque rendez-vous
  (chaque action notifie automatiquement le patient concerné)
- **Espace réceptionniste** dédié (planning du jour, actions rapides)

### Synchronisation des données
Le projet utilise **une seule base de données** (`db.sqlite3` par défaut,
ou MySQL — voir section 6) référencée par un seul fichier `settings.py`.
Tous les comptes créés depuis le site public (patients), tous les rendez-vous
pris en ligne, et toutes les actions du personnel passent par le même ORM
Django : ils apparaissent donc **immédiatement et simultanément** dans
Django Admin, dans le Dashboard, et dans l'espace du médecin concerné —
sans étape de synchronisation manuelle. Sur PythonAnywhere, veillez simplement
à n'avoir qu'un seul `settings.py` actif (ne dupliquez pas le projet).

### Django Admin
- Gestion des comptes utilisateurs et de leurs rôles
- Accès brut à toutes les données (pour la maintenance)

---

## 6. Configurer l'envoi d'e-mails

Par défaut, les e-mails (bienvenue, confirmation/annulation de rendez-vous)
s'affichent dans la **console** du serveur (aucune configuration requise,
pratique pour tester en local). Pour un envoi réel, ouvrez
`al_ihsan_clinic/settings.py` et remplacez le bloc `EMAIL_BACKEND` par une
configuration SMTP (l'exemple Gmail est déjà prêt en commentaire — il suffit
de renseigner vos identifiants et de décommenter les lignes).

---

## 7. Basculer sur MySQL (optionnel)

Le projet utilise **SQLite par défaut** pour un démarrage immédiat.
Pour utiliser MySQL à la place :

1. Installez le connecteur : `pip install mysqlclient`
2. Créez la base : `CREATE DATABASE al_ihsan_clinic_db CHARACTER SET utf8mb4;`
3. Dans `al_ihsan_clinic/settings.py`, commentez le bloc `DATABASES` SQLite
   et décommentez le bloc MySQL juste en dessous (ajustez `USER` / `PASSWORD`).
4. Relancez `python manage.py migrate`.

---

## 8. Ouvrir le projet dans Visual Studio Code

1. `File > Open Folder...` → sélectionnez `al_ihsan_clinic_django/`
2. Sélectionnez l'interpréteur Python de votre environnement virtuel
   (palette de commandes → `Python: Select Interpreter`)
3. Ouvrez un terminal intégré (`` Ctrl+` ``) et suivez les étapes
   d'installation ci-dessus.
4. Lancez le serveur avec `python manage.py runserver`, ou configurez
   une configuration de lancement Django dans l'onglet "Run and Debug".

---

## 9. Notes de développement

- Le code est organisé par responsabilité (modèles / formulaires / vues /
  permissions) avec des commentaires en français à chaque section.
- Les vues utilisent les vues génériques de Django (`ListView`,
  `CreateView`, `UpdateView`, `DeleteView`) pour un code concis et
  homogène sur l'ensemble des modules CRUD.
- Le contrôle d'accès par rôle est centralisé dans `clinique/mixins.py`.
- Le design est entièrement responsive (Bootstrap 5), utilisable aussi
  bien sur ordinateur que sur mobile.

### Prochaines étapes suggérées
- Ajouter des tests unitaires (`clinique/tests.py`)
- Générer les ordonnances en PDF
- Ajouter des notifications par e-mail lors de la prise de rendez-vous
