"""
WebSocket Consumers for Real-time Notifications
apps/alerts/consumers.py
"""

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model

User = get_user_model()


class NotificationConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time notifications
    URL: ws://localhost:8000/ws/notifications/
    """
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope['user']
        
        # Reject unauthenticated users
        if not self.user.is_authenticated:
            await self.close()
            return
        
        # Create user-specific channel group
        self.user_group_name = f'user_{self.user.id}'
        
        # Join user group
        await self.channel_layer.group_add(
            self.user_group_name,
            self.channel_name
        )
        
        # Accept connection
        await self.accept()
        
        # Send initial connection message
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'Connected to notification service',
            'user': self.user.username
        }))
        
        # Send unread notification count
        unread_count = await self.get_unread_count()
        await self.send(text_data=json.dumps({
            'type': 'unread_count',
            'count': unread_count
        }))
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        # Leave user group
        if hasattr(self, 'user_group_name'):
            await self.channel_layer.group_discard(
                self.user_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        data = json.loads(text_data)
        message_type = data.get('type')
        
        if message_type == 'mark_read':
            # Mark notification as read
            notification_id = data.get('notification_id')
            await self.mark_notification_read(notification_id)
            
            await self.send(text_data=json.dumps({
                'type': 'notification_marked_read',
                'notification_id': notification_id
            }))
        
        elif message_type == 'mark_all_read':
            # Mark all notifications as read
            count = await self.mark_all_notifications_read()
            
            await self.send(text_data=json.dumps({
                'type': 'all_notifications_marked_read',
                'count': count
            }))
        
        elif message_type == 'get_notifications':
            # Fetch recent notifications
            notifications = await self.get_recent_notifications()
            
            await self.send(text_data=json.dumps({
                'type': 'notifications_list',
                'notifications': notifications
            }))
    
    async def notification_message(self, event):
        """
        Handle notification messages sent to user group
        Called when a notification is sent via channel layer
        """
        # Send notification to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'new_notification',
            'notification': event['notification']
        }))
    
    async def disease_alert(self, event):
        """Handle disease alert messages"""
        await self.send(text_data=json.dumps({
            'type': 'disease_alert',
            'alert': event['alert'],
            'severity': event.get('severity', 'medium')
        }))
    
    async def order_update(self, event):
        """Handle order status update messages"""
        await self.send(text_data=json.dumps({
            'type': 'order_update',
            'order': event['order'],
            'status': event['status']
        }))
    
    async def insurance_update(self, event):
        """Handle insurance claim update messages"""
        await self.send(text_data=json.dumps({
            'type': 'insurance_update',
            'claim': event['claim'],
            'status': event['status']
        }))
    
    # Database operations
    
    @database_sync_to_async
    def get_unread_count(self):
        """Get count of unread notifications"""
        from apps.alerts.models import Notification
        return Notification.objects.filter(
            recipient=self.user,
            read=False
        ).count()
    
    @database_sync_to_async
    def mark_notification_read(self, notification_id):
        """Mark a notification as read"""
        from apps.alerts.models import Notification
        from django.utils import timezone
        
        try:
            notification = Notification.objects.get(
                id=notification_id,
                recipient=self.user
            )
            notification.read = True
            notification.read_at = timezone.now()
            notification.save()
            return True
        except Notification.DoesNotExist:
            return False
    
    @database_sync_to_async
    def mark_all_notifications_read(self):
        """Mark all user notifications as read"""
        from apps.alerts.models import Notification
        from django.utils import timezone
        
        count = Notification.objects.filter(
            recipient=self.user,
            read=False
        ).update(read=True, read_at=timezone.now())
        
        return count
    
    @database_sync_to_async
    def get_recent_notifications(self, limit=20):
        """Get recent notifications for user"""
        from apps.alerts.models import Notification
        
        notifications = Notification.objects.filter(
            recipient=self.user
        ).order_by('-created_at')[:limit]
        
        return [
            {
                'id': str(notif.id),
                'type': notif.notification_type,
                'title': notif.title,
                'message': notif.message,
                'read': notif.read,
                'created_at': notif.created_at.isoformat(),
            }
            for notif in notifications
        ]


class FarmMonitorConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time farm monitoring
    For farmers to monitor their batches in real-time
    URL: ws://localhost:8000/ws/farm/<farm_id>/
    """
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope['user']
        self.farm_id = self.scope['url_route']['kwargs']['farm_id']
        
        # Check authentication and ownership
        if not self.user.is_authenticated:
            await self.close()
            return
        
        # Verify farm ownership
        has_access = await self.verify_farm_access()
        if not has_access:
            await self.close()
            return
        
        # Join farm monitoring group
        self.farm_group_name = f'farm_monitor_{self.farm_id}'
        
        await self.channel_layer.group_add(
            self.farm_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send initial farm data
        farm_data = await self.get_farm_dashboard_data()
        await self.send(text_data=json.dumps({
            'type': 'farm_data',
            'data': farm_data
        }))
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'farm_group_name'):
            await self.channel_layer.group_discard(
                self.farm_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data):
        """Handle incoming messages"""
        data = json.loads(text_data)
        message_type = data.get('type')
        
        if message_type == 'get_batch_details':
            batch_id = data.get('batch_id')
            batch_data = await self.get_batch_details(batch_id)
            
            await self.send(text_data=json.dumps({
                'type': 'batch_details',
                'data': batch_data
            }))
        
        elif message_type == 'refresh_dashboard':
            farm_data = await self.get_farm_dashboard_data()
            await self.send(text_data=json.dumps({
                'type': 'farm_data',
                'data': farm_data
            }))
    
    async def stock_update(self, event):
        """Handle stock update broadcasts"""
        await self.send(text_data=json.dumps({
            'type': 'stock_update',
            'batch': event['batch'],
            'quantity': event['quantity']
        }))
    
    async def batch_status_change(self, event):
        """Handle batch status change broadcasts"""
        await self.send(text_data=json.dumps({
            'type': 'batch_status_change',
            'batch': event['batch'],
            'old_status': event['old_status'],
            'new_status': event['new_status']
        }))
    
    @database_sync_to_async
    def verify_farm_access(self):
        """Verify user has access to farm"""
        from apps.farms.models import Farm
        
        try:
            farm = Farm.objects.get(id=self.farm_id)
            return farm.owner == self.user or self.user.role == 'admin'
        except Farm.DoesNotExist:
            return False
    
    @database_sync_to_async
    def get_farm_dashboard_data(self):
        """Get farm dashboard data"""
        from apps.farms.models import Farm, Batch
        from django.db.models import Sum, Count
        
        try:
            farm = Farm.objects.get(id=self.farm_id)
            
            # Get batch statistics
            batches = farm.batches.all()
            
            stats = {
                'farm_name': farm.farm_name,
                'credibility_score': farm.credibility_score,
                'total_batches': batches.count(),
                'active_batches': batches.filter(status__in=['hatched', 'growing']).count(),
                'ready_batches': batches.filter(status='ready').count(),
                'current_stock': batches.aggregate(
                    total=Sum('current_quantity')
                )['total'] or 0,
                'disease_alerts': farm.disease_alerts.filter(resolved=False).count(),
                'recent_orders': farm.orders.filter(
                    status__in=['pending', 'confirmed', 'processing']
                ).count(),
            }
            
            return stats
        except Farm.DoesNotExist:
            return {}
    
    @database_sync_to_async
    def get_batch_details(self, batch_id):
        """Get detailed batch information"""
        from apps.farms.models import Batch
        
        try:
            batch = Batch.objects.get(id=batch_id, farm_id=self.farm_id)
            
            return {
                'id': str(batch.id),
                'batch_number': batch.batch_number,
                'status': batch.status,
                'current_quantity': batch.current_quantity,
                'mortality_rate': float(batch.mortality_rate),
                'disease_detected': batch.disease_detected,
                'blockchain_id': batch.blockchain_id,
            }
        except Batch.DoesNotExist:
            return {}
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


def send_notification_to_user(user_id, notification_data):
    """
    Send real-time notification to a specific user
    Usage: send_notification_to_user(user.id, {...})
    """
    channel_layer = get_channel_layer()
    
    async_to_sync(channel_layer.group_send)(
        f'user_{user_id}',
        {
            'type': 'notification_message',
            'notification': notification_data
        }
    )


def broadcast_disease_alert(farm_id, alert_data):
    """
    Broadcast disease alert to farm monitoring channel
    """
    channel_layer = get_channel_layer()
    
    async_to_sync(channel_layer.group_send)(
        f'farm_monitor_{farm_id}',
        {
            'type': 'disease_alert',
            'alert': alert_data,
            'severity': alert_data.get('severity', 'medium')
        }
    )


def broadcast_stock_update(farm_id, batch_data, new_quantity):
    """
    Broadcast stock update to farm monitoring channel
    """
    channel_layer = get_channel_layer()
    
    async_to_sync(channel_layer.group_send)(
        f'farm_monitor_{farm_id}',
        {
            'type': 'stock_update',
            'batch': batch_data,
            'quantity': new_quantity
        }
    )


def broadcast_order_update(user_id, order_data, status):
    """
    Send order update notification to consumer
    """
    channel_layer = get_channel_layer()
    
    async_to_sync(channel_layer.group_send)(
        f'user_{user_id}',
        {
            'type': 'order_update',
            'order': order_data,
            'status': status
        }
    )