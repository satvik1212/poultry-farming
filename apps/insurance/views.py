from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import InsuranceClaim
from .serializers import InsuranceClaimSerializer

class InsuranceClaimViewSet(viewsets.ModelViewSet):
    queryset = InsuranceClaim.objects.all().order_by('-filed_date')
    serializer_class = InsuranceClaimSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
