@shared_task
def handle_supply_disruption(disrupted_batch_id):
    """
    Handle supply chain disruption by finding alternative sources
    Triggered when disease is detected
    """
    from apps.farms.models import Batch
    from apps.orders.models import Order
    from apps.alerts.models import Notification
    from geopy.distance import distance
    
    logger.info(f"Handling supply disruption for batch {disrupted_batch_id}")
    
    try:
        disrupted_batch = Batch.objects.get(id=disrupted_batch_id)
        
        # Get pending orders for this batch
        pending_orders = Order.objects.filter(
            batch=disrupted_batch,
            status__in=['pending', 'confirmed']
        )
        
        if not pending_orders.exists():
            logger.info("No pending orders to reroute")
            return "No orders to reroute"
        
        total_needed = sum(order.quantity for order in pending_orders)
        
        # Find alternative batches nearby
        farm_location = (
            float(disrupted_batch.farm.latitude),
            float(disrupted_batch.farm.longitude)
        )
        
        # Get available batches of same breed
        alternative_batches = Batch.objects.filter(
            breed=disrupted_batch.breed,
            status='ready',
            disease_detected=False,
            current_quantity__gt=0
        ).exclude(id=disrupted_batch_id)
        
        # Calculate distances and sort
        batch_distances = []
        for batch in alternative_batches:
            batch_location = (
                float(batch.farm.latitude),
                float(batch.farm.longitude)
            )
            dist = distance(farm_location, batch_location).km
            batch_distances.append((batch, dist))
        
        batch_distances.sort(key=lambda x: x[1])
        
        # Reroute orders
        rerouted_count = 0
        remaining_quantity = total_needed
        
        for alt_batch, dist in batch_distances:
            if remaining_quantity <= 0:
                break
            
            available_qty = min(alt_batch.current_quantity, remaining_quantity)
            
            if available_qty > 0:
                # Update blockchain
                try:
                    blockchain_client = get_blockchain_client()
                    blockchain_client.reroute_supply(
                        original_batch_id=disrupted_batch.blockchain_id,
                        new_batch_id=alt_batch.blockchain_id,
                        quantity=available_qty
                    )
                except Exception as e:
                    logger.error(f"Blockchain rerouting failed: {str(e)}")
                
                # Update orders
                for order in pending_orders:
                    if remaining_quantity <= 0:
                        break
                    
                    qty_to_allocate = min(order.quantity, available_qty)
                    
                    order.batch = alt_batch
                    order.save()
                    
                    # Notify consumer
                    Notification.objects.create(
                        recipient=order.consumer,
                        notification_type='order',
                        title='Order Source Changed',
                        message=f'Due to supply disruption, your order has been rerouted to {alt_batch.farm.farm_name} ({dist:.1f} km away). Quality and delivery schedule remain unchanged.',
                        related_order=order
                    )
                    
                    remaining_quantity -= qty_to_allocate
                    available_qty -= qty_to_allocate
                    rerouted_count += 1
        
        logger.info(f"Rerouted {rerouted_count} orders")
        return f"Rerouted {rerouted_count} orders"
    
    except Exception as e:
        logger.error(f"Supply disruption handling failed: {str(e)}")
        return f"Failed: {str(e)}"
