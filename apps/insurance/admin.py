# from django.contrib import admin
# from .models import InsurancePolicy, InsuranceClaim  # adjust if needed

# @admin.register(InsurancePolicy)
# class InsurancePolicyAdmin(admin.ModelAdmin):
#     list_display = ['policy_number', 'farm', 'coverage_amount', 'premium', 'status']
#     list_filter = ['status']
#     search_fields = ['policy_number', 'farm__farm_name']

# @admin.register(InsuranceClaim)
# class InsuranceClaimAdmin(admin.ModelAdmin):
#     list_display = ['claim_number', 'policy', 'claim_amount', 'claim_status', 'created_at']
#     list_filter = ['claim_status']
#     search_fields = ['claim_number']
