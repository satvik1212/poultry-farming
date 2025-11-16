from celery import Celery
from celery.schedules import crontab

app = Celery('poultry_blockchain')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'check-batch-health-every-6-hours': {
        'task': 'apps.farms.tasks.check_batch_health_status',
        'schedule': crontab(minute=0, hour='*/6'),
    },
    'update-credibility-daily': {
        'task': 'apps.farms.tasks.update_farm_credibility_scores',
        'schedule': crontab(minute=0, hour=2),  # 2 AM daily
    },
    'check-batch-readiness-every-12-hours': {
        'task': 'apps.farms.tasks.check_batch_readiness',
        'schedule': crontab(minute=0, hour='*/12'),
    },
    'sync-blockchain-events-hourly': {
        'task': 'apps.farms.tasks.sync_blockchain_events',
        'schedule': crontab(minute=30),  # Every hour at :30
    },
    'process-insurance-claims-hourly': {
        'task': 'apps.insurance.tasks.process_pending_insurance_claims',
        'schedule': crontab(minute=15),  # Every hour at :15
    },
    'check-policy-expiry-daily': {
        'task': 'apps.insurance.tasks.check_insurance_policy_expiry',
        'schedule': crontab(minute=0, hour=8),  # 8 AM daily
    },
    'check-order-delays-every-6-hours': {
        'task': 'apps.orders.tasks.check_order_delivery_delays',
        'schedule': crontab(minute=0, hour='*/6'),
    },
    'update-orders-from-blockchain': {
        'task': 'apps.orders.tasks.update_order_status_from_blockchain',
        'schedule': crontab(minute=0, hour='*/2'),  # Every 2 hours
    },
}