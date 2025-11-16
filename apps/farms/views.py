from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db import transaction
from blockchain.web3_client import get_blockchain_client

from .models import Farm, Batch, StockUpdate
from .serializers import FarmSerializer, BatchSerializer, StockUpdateSerializer

import logging
logger = logging.getLogger(__name__)


class FarmViewSet(viewsets.ModelViewSet):
    queryset = Farm.objects.all()
    serializer_class = FarmSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role == "farmer":
            return Farm.objects.filter(owner=self.request.user)
        return super().get_queryset()


class BatchViewSet(viewsets.ModelViewSet):
    queryset = Batch.objects.all()
    serializer_class = BatchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role == "farmer":
            return Batch.objects.filter(farm__owner=self.request.user)
        return super().get_queryset()

    @action(detail=True, methods=["post"])
    def update_stock(self, request, pk=None):
        batch = self.get_object()
        serializer = StockUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            stock_update = serializer.save(batch=batch)
            batch.current_quantity += stock_update.quantity_change
            batch.save()

        return Response({"message": "Stock updated successfully"})


class StockUpdateViewSet(viewsets.ModelViewSet):
    queryset = StockUpdate.objects.all()
    serializer_class = StockUpdateSerializer
    permission_classes = [IsAuthenticated]
