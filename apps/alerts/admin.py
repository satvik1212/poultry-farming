# from django.contrib import admin
# from .models import Alert, Notification  # adjust if needed

# @admin.register(Alert)
# class AlertAdmin(admin.ModelAdmin):
#     list_display = ['alert_type', 'batch', 'severity', 'created_at']
#     list_filter = ['severity', 'alert_type']
#     search_fields = ['batch__batch_number']

# @admin.register(Notification)
# class NotificationAdmin(admin.ModelAdmin):
#     list_display = ['user', 'message', 'status', 'created_at']
#     list_filter = ['status']
#     search_fields = ['user__email']
