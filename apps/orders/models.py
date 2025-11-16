from django.db import models
from apps.accounts.models import User
from apps.farms.models import Farm, Batch
from django.core.validators import MinValueValidator
import uuid


class Order(models.Model):
    """Consumer order management"""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(max_length=50, unique=True)

    consumer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, related_name='orders')
    farm = models.ForeignKey(Farm, on_delete=models.SET_NULL, null=True)

    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    blockchain_tx_hash = models.CharField(max_length=66, blank=True)

    order_date = models.DateTimeField(auto_now_add=True)
    expected_delivery_date = models.DateField(null=True, blank=True)
    delivery_date = models.DateTimeField(null=True, blank=True)

    delivery_address = models.TextField()
    tracking_number = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'orders'
        ordering = ['-order_date']

    def __str__(self):
        return f"Order {self.order_number} - {self.consumer.username}"

    def save(self, *args, **kwargs):
        self.total_amount = self.quantity * self.price_per_unit
        super().save(*args, **kwargs)
