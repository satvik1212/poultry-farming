@shared_task
def process_pending_insurance_claims():
    """
    Check and process pending insurance claims
    Runs every hour
    """
    from apps.insurance.models import InsuranceClaim
    from apps.alerts.models import Notification
    
    logger.info("Processing pending insurance claims...")
    
    # Get claims pending for more than 24 hours
    threshold_time = timezone.now() - timedelta(hours=24)
    
    pending_claims = InsuranceClaim.objects.filter(
        status='pending',
        filed_date__lte=threshold_time,
        auto_approved=False
    )
    
    processed_count = 0
    
    for claim in pending_claims:
        # Check if claim meets auto-approval criteria
        auto_approve = False
        
        # Auto-approve if:
        # 1. Disease outbreak confirmed
        # 2. Affected quantity < 30% of batch
        # 3. Farm has good credibility score
        
        if claim.batch:
            affected_percentage = (claim.affected_quantity / claim.batch.initial_quantity) * 100
            
            if (claim.claim_type == 'disease' and 
                affected_percentage <= 30 and 
                claim.farm.credibility_score >= 70):
                auto_approve = True
        
        if auto_approve:
            # Process on blockchain
            try:
                blockchain_client = get_blockchain_client()
                tx_hash = blockchain_client.process_insurance_claim(
                    claim_id=claim.blockchain_claim_id,
                    approve=True
                )
                
                claim.status = 'approved'
                claim.approved_amount = claim.claimed_amount
                claim.review_date = timezone.now()
                claim.auto_approved = True
                claim.smart_contract_tx = tx_hash
                claim.save()
                
                # Notify farmer
                Notification.objects.create(
                    recipient=claim.farm.owner,
                    notification_type='insurance',
                    title='Insurance Claim Approved',
                    message=f'Your claim {claim.claim_number} has been approved for ${claim.approved_amount}',
                    related_claim=claim
                )
                
                processed_count += 1
                logger.info(f"Auto-approved claim {claim.claim_number}")
                
            except Exception as e:
                logger.error(f"Failed to process claim {claim.id}: {str(e)}")
        else:
            # Move to under_review for manual processing
            claim.status = 'under_review'
            claim.save()
    
    logger.info(f"Processed {processed_count} insurance claims")
    return f"Processed {processed_count} claims"


@shared_task
def check_insurance_policy_expiry():
    """
    Check for expiring insurance policies
    Runs daily
    """
    from apps.insurance.models import InsurancePolicy
    from apps.alerts.models import Notification
    
    logger.info("Checking insurance policy expiry...")
    
    # Check policies expiring in next 30 days
    expiry_threshold = timezone.now().date() + timedelta(days=30)
    
    expiring_policies = InsurancePolicy.objects.filter(
        active=True,
        end_date__lte=expiry_threshold,
        end_date__gte=timezone.now().date()
    )
    
    notified_count = 0
    
    for policy in expiring_policies:
        days_remaining = (policy.end_date - timezone.now().date()).days
        
        # Notify farm owner
        Notification.objects.create(
            recipient=policy.farm.owner,
            notification_type='insurance',
            title='Insurance Policy Expiring Soon',
            message=f'Your insurance policy {policy.policy_number} will expire in {days_remaining} days. Please renew to maintain coverage.'
        )
        
        notified_count += 1
    
    # Deactivate expired policies
    expired_policies = InsurancePolicy.objects.filter(
        active=True,
        end_date__lt=timezone.now().date()
    )
    expired_count = expired_policies.update(active=False)
    
    logger.info(f"Notified {notified_count} expiring policies, deactivated {expired_count} expired policies")
    return f"Notified: {notified_count}, Deactivated: {expired_count}"