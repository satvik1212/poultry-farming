from rest_framework import serializers
from .models import Farm, Batch, StockUpdate


class FarmSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source='owner.username', read_only=True)
    
    class Meta:
        model = Farm
        fields = [
            'id', 'owner', 'owner_name', 'farm_name', 'registration_number',
            'address', 'latitude', 'longitude', 'verified', 'credibility_score',
            'total_capacity', 'current_stock', 'blockchain_address', 'created_at'
        ]
        read_only_fields = ['id', 'owner', 'credibility_score', 'verified']


class BatchSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source='farm.farm_name', read_only=True)
    
    class Meta:
        model = Batch
        fields = [
            'id', 'batch_number', 'farm', 'farm_name', 'blockchain_id',
            'blockchain_tx_hash', 'breed', 'initial_quantity', 'current_quantity',
            'hatch_date', 'status', 'feed_type', 'disease_detected',
            'total_mortality', 'mortality_rate', 'created_at'
        ]
        read_only_fields = ['id', 'blockchain_id', 'blockchain_tx_hash', 'mortality_rate']


class StockUpdateSerializer(serializers.ModelSerializer):
    batch_number = serializers.CharField(source='batch.batch_number', read_only=True)
    
    class Meta:
        model = StockUpdate
        fields = [
            'id', 'batch', 'batch_number', 'update_type', 'quantity_change',
            'mortality_count', 'reason', 'blockchain_tx_hash', 'timestamp'
        ]
        read_only_fields = ['id', 'blockchain_tx_hash', 'timestamp']
