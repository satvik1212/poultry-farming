@shared_task
def check_order_delivery_delays():
    """
    Check for delayed orders and notify parties
    Runs every 6 hours
    """
    from apps.orders.models import Order
    from apps.alerts.models import Notification
    
    logger.info("Checking for order delivery delays...")
    
    # Find orders past expected delivery date
    delayed_orders = Order.objects.filter(
        status__in=['confirmed', 'processing', 'shipped'],
        expected_delivery_date__lt=timezone.now().date()
    )
    
    notified_count = 0
    
    for order in delayed_orders:
        # Notify consumer
        days_delayed = (timezone.now().date() - order.expected_delivery_date).days
        
        Notification.objects.create(
            recipient=order.consumer,
            notification_type='order',
            title='Order Delivery Delayed',
            message=f'Your order {order.order_number} is delayed by {days_delayed} days. We are working to resolve this.',
            related_order=order
        )
        
        # Notify farm
        Notification.objects.create(
            recipient=order.farm.owner,
            notification_type='order',
            title='Delayed Order Alert',
            message=f'Order {order.order_number} is {days_delayed} days overdue. Please update status.',
            related_order=order
        )
        
        notified_count += 1
    
    logger.info(f"Notified about {notified_count} delayed orders")
    return f"Notified: {notified_count} delayed orders"


@shared_task
def update_order_status_from_blockchain():
    """
    Update order statuses based on blockchain events
    Runs every 2 hours
    """
    from apps.orders.models import Order
    
    logger.info("Updating order statuses from blockchain...")
    
    blockchain_client = get_blockchain_client()
    updated_count = 0
    
    # Get orders in processing/shipped status
    active_orders = Order.objects.filter(
        status__in=['processing', 'shipped'],
        batch__blockchain_id__isnull=False
    )
    
    for order in active_orders:
        try:
            # Check batch status on blockchain
            batch_details = blockchain_client.get_batch_details(
                order.batch.blockchain_id
            )
            
            batch_status = batch_details['status']
            
            # Update order based on batch status
            if batch_status == 4 and order.status != 'delivered':  # DELIVERED
                order.status = 'delivered'
                order.delivery_date = timezone.now()
                order.save()
                updated_count += 1
                
                # Notify consumer
                from apps.alerts.models import Notification
                Notification.objects.create(
                    recipient=order.consumer,
                    notification_type='order',
                    title='Order Delivered',
                    message=f'Your order {order.order_number} has been delivered!',
                    related_order=order
                )
        
        except Exception as e:
            logger.error(f"Failed to update order {order.id}: {str(e)}")
    
    logger.info(f"Updated {updated_count} order statuses")
    return f"Updated {updated_count} orders"

