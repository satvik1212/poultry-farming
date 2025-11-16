from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.shortcuts import render, get_object_or_404
from apps.farms.models import Batch
from apps.supply_chain.models import SupplyEvent
from apps.farms.serializers import BatchSerializer
from django.conf import settings
from utils.qr_generator import BatchQRCodeGenerator





@api_view(['GET'])
@permission_classes([AllowAny])  # Public access for consumers
def track_batch(request, batch_id):
    """
    Public API endpoint for batch tracking via QR code
    GET /api/track/<batch_id>/
    """
    batch = get_object_or_404(Batch, id=batch_id)
    
    # Get complete traceability data
    from blockchain.web3_client import get_blockchain_client
    
    try:
        blockchain_client = get_blockchain_client()
        
        # Get blockchain data
        blockchain_history = blockchain_client.get_batch_history(batch.blockchain_id)
        batch_details = blockchain_client.get_batch_details(batch.blockchain_id)
        
    except Exception as e:
        blockchain_history = []
        batch_details = {}
    
    # Get supply chain events
    events = SupplyEvent.objects.filter(batch=batch).order_by('timestamp')
    
    # Format timeline
    timeline = []
    
    # Add hatch event
    timeline.append({
        'stage': 'Hatched',
        'date': batch.hatch_date.isoformat(),
        'location': batch.farm.farm_name,
        'status': 'completed',
        'icon': '🥚'
    })
    
    # Add supply chain events
    for event in events:
        timeline.append({
            'stage': event.get_event_type_display(),
            'date': event.timestamp.isoformat(),
            'location': event.location,
            'description': event.description,
            'status': 'completed',
            'icon': get_event_icon(event.event_type)
        })
    
    # Add current status
    timeline.append({
        'stage': batch.get_status_display(),
        'date': batch.updated_at.isoformat(),
        'location': batch.farm.farm_name,
        'status': 'current',
        'icon': get_status_icon(batch.status)
    })
    
    # Build response
    response_data = {
        'batch': {
            'id': str(batch.id),
            'batch_number': batch.batch_number,
            'blockchain_id': batch.blockchain_id,
            'breed': batch.get_breed_display(),
            'status': batch.get_status_display(),
            'hatch_date': batch.hatch_date.isoformat(),
            'quantity': batch.current_quantity,
            'disease_detected': batch.disease_detected,
        },
        'farm': {
            'name': batch.farm.farm_name,
            'location': batch.farm.address,
            'verified': batch.farm.verified,
            'credibility_score': batch.farm.credibility_score,
        },
        'feed': {
            'type': batch.feed_type,
            'vaccination_status': batch.vaccination_status,
        },
        'health': {
            'mortality_rate': float(batch.mortality_rate),
            'disease_detected': batch.disease_detected,
            'disease_type': batch.disease_type if batch.disease_detected else None,
        },
        'timeline': timeline,
        'blockchain': {
            'verified': batch.blockchain_id is not None,
            'transaction_hash': batch.blockchain_tx_hash,
            'events_count': len(blockchain_history),
        }
    }
    
    return Response(response_data)


def track_batch_web(request, batch_id):
    """
    Web view for batch tracking (for QR code scanning)
    GET /track/<batch_id>/
    """
    batch = get_object_or_404(Batch, id=batch_id)
    
    # Generate QR code
    qr_generator = BatchQRCodeGenerator(batch)
    qr_code_base64 = qr_generator.get_base64_image()
    
    # Get traceability data (same as API)
    from blockchain.web3_client import get_blockchain_client
    
    try:
        blockchain_client = get_blockchain_client()
        blockchain_verified = True
        batch_details = blockchain_client.get_batch_details(batch.blockchain_id)
    except:
        blockchain_verified = False
        batch_details = {}
    
    context = {
        'batch': batch,
        'farm': batch.farm,
        'qr_code': qr_code_base64,
        'blockchain_verified': blockchain_verified,
        'events': SupplyEvent.objects.filter(batch=batch).order_by('timestamp'),
    }
    
    return render(request, 'tracking/batch_detail.html', context)


@api_view(['POST'])
def generate_batch_qr(request, batch_id):
    """
    Generate QR code for a batch (farmer only)
    POST /api/batches/<batch_id>/generate-qr/
    """
    batch = get_object_or_404(Batch, id=batch_id)
    
    # Check permission
    if request.user != batch.farm.owner and request.user.role != 'admin':
        return Response({'error': 'Permission denied'}, status=403)
    
    # Generate QR code
    qr_generator = BatchQRCodeGenerator(batch)
    qr_code_base64 = qr_generator.get_base64_image()
    
    return Response({
        'qr_code': qr_code_base64,
        'tracking_url': f"{settings.SITE_URL}/track/{batch.id}",
        'batch_number': batch.batch_number
    })

