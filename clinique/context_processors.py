"""
Processeurs de contexte globaux (disponibles dans tous les templates).
"""


def notifications_context(request):
    """Ajoute le nombre de notifications non lues pour un patient connecté
    (utilisé pour la pastille sur la cloche de notification, voir base.html)."""
    user = getattr(request, "user", None)
    if user and user.is_authenticated and getattr(user, "is_patient_role", False):
        patient = getattr(user, "patient", None)
        if patient is not None:
            return {"unread_notifications_count": patient.notifications.filter(lue=False).count()}
    return {"unread_notifications_count": 0}
