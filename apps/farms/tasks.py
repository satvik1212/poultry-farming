"""
Celery Tasks for Automated Background Processes
apps/farms/tasks.py, apps/insurance/tasks.py, apps/alerts/tasks.py
"""

from celery import shared_task
from django.utils import timezone
from django.db.models import Q, Sum
from datetime import timedelta
from blockchain.web3_client import get_blockchain_client
import logging

logger = logging.getLogger(__name__)


# ============================================
# FARM MONITORING TASKS
# ============================================

@shared_task
def check_batch_health_status():
    """
    Check all active batches for health issues
    Runs every 6 hours
    """
    from apps.farms.models import Batch
    from apps.alerts.models import DiseaseAlert, Notification
    
    logger.info("Starting batch health status check...")
    
    # Check batches in growing/hatched status
    active_batches = Batch.objects.filter(
        status__in=['hatched', 'growing'],
        disease_detected=False
    )
    
    alerts_created = 0
    
    for batch in active_batches:
        # Check mortality rate threshold
        if batch.mortality_rate > 5.0:  # 5% threshold
            logger.warning(f"High mortality rate detected in batch {batch.batch_number}: {batch.mortality_rate}%")
            
            # Create disease alert
            alert = DiseaseAlert.objects.create(
                farm=batch.farm,
                disease_type="High Mortality Rate",
                severity='medium',
                total_affected=batch.total_mortality,
                description=f"Batch {batch.batch_number} has exceeded 5% mortality rate threshold",
                authorities_notified=False
            )
            alert.affected_batches.add(batch)
            
            # Notify farm owner
            Notification.objects.create(
                recipient=batch.farm.owner,
                notification_type='disease',
                title='High Mortality Alert',
                message=f'Batch {batch.batch_number} has a mortality rate of {batch.mortality_rate}%. Please investigate.',
                related_batch=batch
            )
            
            alerts_created += 1
    
    logger.info(f"Health check complete. {alerts_created} alerts created.")
    return f"Checked {active_batches.count()} batches, created {alerts_created} alerts"


@shared_task
def update_farm_credibility_scores():
    """
    Recalculate farm credibility scores based on performance
    Runs daily
    """
    from apps.farms.models import Farm, Batch
    
    logger.info("Updating farm credibility scores...")
    
    farms = Farm.objects.all()
    updated_count = 0
    
    for farm in farms:
        # Calculate metrics
        total_batches = farm.batches.count()
        if total_batches == 0:
            continue
        
        successful_batches = farm.batches.filter(
            status='delivered',
            disease_detected=False
        ).count()
        
        disease_batches = farm.batches.filter(disease_detected=True).count()
        
        # Calculate average mortality rate
        avg_mortality = farm.batches.aggregate(
            avg=Sum('mortality_rate')
        )['avg'] or 0
        
        # Calculate new score
        base_score = 100
        
        # Penalize for disease outbreaks
        base_score -= (disease_batches * 5)
        
        # Penalize for high mortality
        if avg_mortality > 5:
            base_score -= 10
        
        # Reward for successful deliveries
        if total_batches > 0:
            success_rate = (successful_batches / total_batches) * 100
            if success_rate > 90:
                base_score += 5
        
        # Ensure score stays in bounds
        new_score = max(0, min(100, base_score))
        
        if farm.credibility_score != new_score:
            farm.credibility_score = new_score
            farm.save()
            updated_count += 1
    
    logger.info(f"Updated {updated_count} farm credibility scores")
    return f"Updated {updated_count} farms"


@shared_task
def check_batch_readiness():
    """
    Check if batches are ready for market based on age
    Runs every 12 hours
    """
    from apps.farms.models import Batch
    from apps.alerts.models import Notification
    
    logger.info("Checking batch readiness...")
    
    # Typical broiler ready time: 35-42 days
    ready_date = timezone.now().date() - timedelta(days=35)
    
    batches_to_update = Batch.objects.filter(
        status='growing',
        hatch_date__lte=ready_date,
        disease_detected=False
    )
    
    updated_count = 0
    
    for batch in batches_to_update:
        # Update status to ready
        batch.status = 'ready'
        batch.expected_market_date = timezone.now().date()
        batch.save()
        
        # Update blockchain
        try:
            blockchain_client = get_blockchain_client()
            blockchain_client.update_batch_status(
                blockchain_batch_id=batch.blockchain_id,
                new_status=2  # READY
            )
        except Exception as e:
            logger.error(f"Blockchain update failed for batch {batch.id}: {str(e)}")
        
        # Notify farmer
        Notification.objects.create(
            recipient=batch.farm.owner,
            notification_type='stock',
            title='Batch Ready for Market',
            message=f'Batch {batch.batch_number} is now ready for market with {batch.current_quantity} birds.',
            related_batch=batch
        )
        
        updated_count += 1
    
    logger.info(f"Updated {updated_count} batches to ready status")
    return f"Updated {updated_count} batches"


@shared_task
def sync_blockchain_events():
    """
    Sync blockchain events with database
    Runs every hour
    """
    from apps.farms.models import Batch
    from apps.supply_chain.models import SupplyChainEvent
    
    logger.info("Syncing blockchain events...")
    
    blockchain_client = get_blockchain_client()
    synced_count = 0
    
    # Get recent batches
    recent_batches = Batch.objects.filter(
        blockchain_id__isnull=False,
        created_at__gte=timezone.now() - timedelta(days=7)
    )
    
    for batch in recent_batches:
        try:
            # Get blockchain history
            blockchain_events = blockchain_client.get_batch_history(batch.blockchain_id)
            
            # Get existing events
            existing_event_ids = set(
                SupplyChainEvent.objects.filter(
                    batch=batch,
                    metadata__has_key='blockchain_event_id'
                ).values_list('metadata__blockchain_event_id', flat=True)
            )
            
            # Add new events
            for event in blockchain_events:
                event_id = event['event_id']
                
                if event_id not in existing_event_ids:
                    SupplyChainEvent.objects.create(
                        batch=batch,
                        event_type='other',
                        description=f"Blockchain event: {event['event_type']}",
                        location=event['location'],
                        metadata={
                            'blockchain_event_id': event_id,
                            'blockchain_metadata': event['metadata'],
                            'blockchain_timestamp': event['timestamp']
                        }
                    )
                    synced_count += 1
        
        except Exception as e:
            logger.error(f"Failed to sync events for batch {batch.id}: {str(e)}")
    
    logger.info(f"Synced {synced_count} new blockchain events")
    return f"Synced {synced_count} events"