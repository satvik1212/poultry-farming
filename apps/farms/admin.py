# from django.contrib import admin
# from .models import Farm, Batch, StockUpdate

# @admin.register(Farm)
# class FarmAdmin(admin.ModelAdmin):
#     list_display = ['farm_name', 'owner', 'verified', 'credibility_score']
#     list_filter = ['verified']
#     search_fields = ['farm_name', 'registration_number']

# @admin.register(Batch)
# class BatchAdmin(admin.ModelAdmin):
#     list_display = ['batch_number', 'farm', 'status', 'current_quantity']
#     list_filter = ['status', 'disease_detected']
#     search_fields = ['batch_number']

# admin.site.register(StockUpdate)