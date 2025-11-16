from django.db import models
from apps.accounts.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class Farm(models.Model):
    """Farm details and verification"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='farms')
    farm_name = models.CharField(max_length=200)
    registration_number = models.CharField(max_length=50, unique=True)

    # Location
    address = models.TextField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)

    # Blockchain
    blockchain_address = models.CharField(max_length=42, blank=True)

    # Verification & credibility
    verified = models.BooleanField(default=False)
    credibility_score = models.IntegerField(
        default=100,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    # Capacity
    total_capacity = models.IntegerField(help_text="Maximum birds capacity")
    current_stock = models.IntegerField(default=0)

    # Metadata
    description = models.TextField(blank=True)
    established_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'farms'
        ordering = ['-credibility_score', '-created_at']

    def __str__(self):
        return f"{self.farm_name} - {self.owner.username}"

    def update_credibility(self, change):
        self.credibility_score = max(0, min(100, self.credibility_score + change))
        self.save()


class Batch(models.Model):
    """Poultry batch tracking"""

    STATUS_CHOICES = [
        ('hatched', 'Hatched'),
        ('growing', 'Growing'),
        ('ready', 'Ready for Market'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('disrupted', 'Disrupted'),
    ]

    BREED_CHOICES = [
        ('broiler', 'Broiler'),
        ('layer', 'Layer'),
        ('dual', 'Dual Purpose'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch_number = models.CharField(max_length=50, unique=True)
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='batches')

    # Blockchain integration
    blockchain_id = models.IntegerField(null=True, blank=True)
    blockchain_tx_hash = models.CharField(max_length=66, blank=True)

    # Batch details
    breed = models.CharField(max_length=20, choices=BREED_CHOICES, default='broiler')
    initial_quantity = models.IntegerField(validators=[MinValueValidator(1)])
    current_quantity = models.IntegerField()

    hatch_date = models.DateField()
    expected_market_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='hatched')

    feed_type = models.CharField(max_length=100)
    vaccination_status = models.BooleanField(default=False)
    disease_detected = models.BooleanField(default=False)
    disease_type = models.CharField(max_length=100, blank=True)

    total_mortality = models.IntegerField(default=0)
    mortality_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'batches'
        ordering = ['-created_at']
        verbose_name_plural = 'Batches'

    def __str__(self):
        return f"{self.batch_number} - {self.farm.farm_name}"

    def save(self, *args, **kwargs):
        if self.initial_quantity > 0:
            self.mortality_rate = (self.total_mortality / self.initial_quantity) * 100
        super().save(*args, **kwargs)

    def update_quantity(self, change, reason=""):
        from apps.farms.models import StockUpdate  # Lazy import to prevent circular import

        self.current_quantity += change
        if change < 0:
            self.total_mortality += abs(change)
        self.save()

        StockUpdate.objects.create(
            batch=self,
            update_type='mortality' if change < 0 else 'adjustment',
            quantity_change=change,
            reason=reason
        )


class StockUpdate(models.Model):
    """Daily stock updates and mortality tracking"""

    UPDATE_TYPES = [
        ('mortality', 'Mortality'),
        ('sale', 'Sale'),
        ('transfer', 'Transfer'),
        ('adjustment', 'Manual Adjustment'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch = models.ForeignKey("Batch", on_delete=models.CASCADE, related_name='stock_updates')

    update_type = models.CharField(max_length=20, choices=UPDATE_TYPES)
    quantity_change = models.IntegerField()
    mortality_count = models.IntegerField(default=0)

    blockchain_tx_hash = models.CharField(max_length=66, blank=True)

    reason = models.TextField(blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'stock_updates'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.batch.batch_number} - {self.get_update_type_display()} ({self.quantity_change})"
