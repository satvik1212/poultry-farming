from rest_framework import serializers
from .models import InsuranceClaim

class InsuranceClaimSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = InsuranceClaim
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'blockchain_tx_hash']
