from rest_framework import serializers
from .models import Order

class OrderSerializer(serializers.ModelSerializer):
    consumer_name = serializers.CharField(source="consumer.username", read_only=True)
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True)

    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = ["id", "blockchain_tx_hash", "order_date"]
