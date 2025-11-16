"""
Django Signals for Real-time Notifications
apps/alerts/signals.py
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Notification, DiseaseAlert
from .consumers import send_notification_to_user, broadcast_disease_alert


@receiver(post_save, sender=Notification)
def notification_created(sender, instance, created, **kwargs):
    """Send real-time notification when created"""
    if created:
        notification_data = {
            'id': str(instance.id),
            'type': instance.notification_type,
            'title': instance.title,
            'message': instance.message,
            'created_at': instance.created_at.isoformat(),
        }
        
        send_notification_to_user(instance.recipient.id, notification_data)


@receiver(post_save, sender=DiseaseAlert)
def disease_alert_created(sender, instance, created, **kwargs):
    """Broadcast disease alert when created"""
    if created:
        alert_data = {
            'id': str(instance.id),
            'disease_type': instance.disease_type,
            'severity': instance.severity,
            'total_affected': instance.total_affected,
            'farm_name': instance.farm.farm_name,
        }
        
        broadcast_disease_alert(str(instance.farm.id), alert_data)
        
        # Also notify farm owner
        notification_data = {
            'type': 'disease_alert',
            'title': f'Disease Alert: {instance.disease_type}',
            'message': instance.description,
            'severity': instance.severity,
        }
        
        send_notification_to_user(instance.farm.owner.id, notification_data)
