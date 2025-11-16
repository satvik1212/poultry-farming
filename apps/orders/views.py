from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import Order
from .serializers import OrderSerializer  # We'll fix serializer next if missing


class OrderViewSet(viewsets.ModelViewSet):
    """
    API ViewSet for managing consumer orders.
    Provides CRUD operations.
    """
    queryset = Order.objects.all().order_by("-order_date")
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        """
        Auto-attach authenticated user as consumer
        if not explicitly provided.
        """
        serializer.save(consumer=self.request.user)

    def update(self, request, *args, **kwargs):
        """
        Custom update to protect blockchain fields.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        data = request.data.copy()

        # prevent blockchain tampering
        if "blockchain_tx_hash" in data:
            data.pop("blockchain_tx_hash")

        serializer = self.get_serializer(instance, data=data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        return Response(serializer.data)
