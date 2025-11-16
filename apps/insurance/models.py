from django.db import models
from apps.farms.models import Farm, Batch
from apps.accounts.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid
class InsurancePolicy(models.Model):
    """Insurance policy for farms"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='policies')
    
    policy_number = models.CharField(max_length=50, unique=True)
    coverage_amount = models.DecimalField(max_digits=12, decimal_places=2)
    premium_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    start_date = models.DateField()
    end_date = models.DateField()
    active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'insurance_policies'
        verbose_name_plural = 'Insurance policies'
    
    def __str__(self):
        return f"{self.policy_number} - {self.farm.farm_name}"


class InsuranceClaim(models.Model):
    """Insurance claim tracking"""
    
    CLAIM_TYPES = [
        ('disease', 'Disease Outbreak'),
        ('mortality', 'High Mortality'),
        ('natural_disaster', 'Natural Disaster'),
        ('theft', 'Theft'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('under_review', 'Under Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('settled', 'Settled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    claim_number = models.CharField(max_length=50, unique=True)
    
    # Relations
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='claims')
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, related_name='claims')
    policy = models.ForeignKey(InsurancePolicy, on_delete=models.SET_NULL, null=True)
    
    # Claim details
    claim_type = models.CharField(max_length=20, choices=CLAIM_TYPES)
    affected_quantity = models.IntegerField()
    claimed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    approved_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Blockchain (smart contract)
    blockchain_claim_id = models.IntegerField(null=True, blank=True)
    smart_contract_tx = models.CharField(max_length=66, blank=True)
    auto_approved = models.BooleanField(default=False, help_text="Auto-approved by smart contract")
    
    # Documentation
    description = models.TextField()
    supporting_documents = models.JSONField(default=list, blank=True)
    
    # Dates
    filed_date = models.DateTimeField(auto_now_add=True)
    review_date = models.DateTimeField(null=True, blank=True)
    settlement_date = models.DateTimeField(null=True, blank=True)
    
    # Review
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_claims')
    rejection_reason = models.TextField(blank=True)
    
    class Meta:
        db_table = 'insurance_claims'
        ordering = ['-filed_date']
    
    def __str__(self):
        return f"Claim {self.claim_number} - {self.get_claim_type_display()}"