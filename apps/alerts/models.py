from django.db import models
from django.utils import timezone
import uuid

class DiseaseAlert(models.Model):
    """Disease outbreak alerts"""

    SEVERITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Use string references to avoid circular imports
    farm = models.ForeignKey('farms.Farm', on_delete=models.CASCADE, related_name='disease_alerts')

    disease_type = models.CharField(max_length=100)
    severity = models.CharField(max_length=10, choices=SEVERITY_LEVELS)

    affected_batches = models.ManyToManyField('farms.Batch', related_name='disease_alerts')

    total_affected = models.IntegerField()

    description = models.TextField()
    containment_measures = models.TextField(blank=True)

    reported_date = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)
    resolution_date = models.DateTimeField(null=True, blank=True)

    authorities_notified = models.BooleanField(default=False)
    nearby_farms_notified = models.BooleanField(default=False)

    class Meta:
        db_table = 'disease_alerts'
        ordering = ['-reported_date']

    def __str__(self):
        return f"{self.disease_type} at {self.farm.farm_name} - {self.get_severity_display()}"


class Notification(models.Model):
    """User notifications"""

    NOTIFICATION_TYPES = [
        ('order', 'Order Update'),
        ('stock', 'Stock Alert'),
        ('disease', 'Disease Alert'),
        ('insurance', 'Insurance Update'),
        ('system', 'System Notification'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # use string reference instead of importing User
    recipient = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='notifications')

    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()

    # Reference objects — all must be STRING references
    related_order = models.ForeignKey('orders.Order', on_delete=models.SET_NULL, null=True, blank=True)
    related_batch = models.ForeignKey('farms.Batch', on_delete=models.SET_NULL, null=True, blank=True)
    related_claim = models.ForeignKey('insurance.InsuranceClaim', on_delete=models.SET_NULL, null=True, blank=True)

    read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.recipient.username}"
