from django.db import models
import uuid


class SupplyEvent(models.Model):
    """Generic supply chain event"""

    EVENT_TYPES = [
        ('harvest', 'Harvest'),
        ('processing', 'Processing'),
        ('packaging', 'Packaging'),
        ('transport', 'Transport'),
        ('delivery', 'Delivery'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch = models.ForeignKey('farms.Batch', on_delete=models.CASCADE, related_name='supply_events')
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    description = models.TextField(blank=True)

    timestamp = models.DateTimeField(auto_now_add=True)
    location = models.CharField(max_length=255, blank=True)

    blockchain_tx_hash = models.CharField(max_length=66, blank=True)

    class Meta:
        db_table = 'supply_events'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.event_type} - {self.batch.batch_number}"


class TransportLog(models.Model):
    """Transport tracking logs"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch = models.ForeignKey('farms.Batch', on_delete=models.CASCADE, related_name='transport_logs')

    vehicle_number = models.CharField(max_length=50)
    driver_name = models.CharField(max_length=100)
    start_location = models.CharField(max_length=255)
    end_location = models.CharField(max_length=255)
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField(null=True, blank=True)

    temperature = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    humidity = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    blockchain_tx_hash = models.CharField(max_length=66, blank=True)

    class Meta:
        db_table = 'transport_logs'
        ordering = ['-departure_time']

    def __str__(self):
        return f"TransportLog - {self.vehicle_number}"


class QualityCheck(models.Model):
    """Quality assurance checks during supply chain"""

    RESULT_CHOICES = [
        ('pass', 'Pass'),
        ('fail', 'Fail'),
        ('warning', 'Warning'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch = models.ForeignKey('farms.Batch', on_delete=models.CASCADE, related_name='quality_checks')

    checked_by = models.CharField(max_length=100)
    result = models.CharField(max_length=20, choices=RESULT_CHOICES)
    remarks = models.TextField(blank=True)

    timestamp = models.DateTimeField(auto_now_add=True)

    blockchain_tx_hash = models.CharField(max_length=66, blank=True)

    class Meta:
        db_table = 'quality_checks'
        ordering = ['-timestamp']

    def __str__(self):
        return f"QC - {self.batch.batch_number} - {self.result}"
