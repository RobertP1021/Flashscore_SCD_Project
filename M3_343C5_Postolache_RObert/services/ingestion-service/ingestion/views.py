from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Match
from .auth import require_role, require_auth
from .rabbitmq import rabbitmq_publisher

@api_view(['GET'])
def get_matches(request):
    matches = Match.objects.all().values()
    return Response(list(matches))

@api_view(['GET'])
def get_match(request, match_id):
    try:
        match = Match.objects.get(id=match_id)
        return Response({
            'id': match.id,
            'home_team': match.home_team,
            'away_team': match.away_team,
            'home_score': match.home_score,
            'away_score': match.away_score,
        })
    except Match.DoesNotExist:
        return Response({'error': 'Match not found'}, status=404)

@api_view(['POST'])
@require_role('administrator')
def create_match(request):
    home_team = request.data.get('home_team')
    away_team = request.data.get('away_team')
    match_date = request.data.get('match_date')
    status = request.data.get('status')
    home_score = request.data.get('home_score', 0)
    away_score = request.data.get('away_score', 0)

    # Validare campuri noi obligatorii
    if not home_team or not away_team or not match_date or not status:
        return Response({
            'error': 'Missing required fields',
            'required_fields': ['home_team', 'away_team', 'match_date', 'status']
        }, status=400)

    try:
        match = Match.objects.create(
            home_team=home_team,
            away_team=away_team,
            home_score=home_score,
            away_score=away_score,
            match_date=match_date,
            status=status
        )
        return Response({
            'id': match.id,
            'home_team': match.home_team,
            'away_team': match.away_team,
            'home_score': match.home_score,
            'away_score': match.away_score,
            'match_date': match.match_date,
            'status': match.status
        }, status=201)
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['PUT'])
@require_role('administrator')
def update_match(request, match_id):
    try:
        match = Match.objects.get(id=match_id)

        # Actualizeaza date despre meci daca exista in request
        if 'home_score' in request.data:
            match.home_score = request.data.get('home_score')
        if 'away_score' in request.data:
            match.away_score = request.data.get('away_score')
        if 'home_team' in request.data:
            match.home_team = request.data.get('home_team')
        if 'away_team' in request.data:
            match.away_team = request.data.get('away_team')
        if 'match_date' in request.data:
            match.match_date = request.data.get('match_date')
        if 'status' in request.data:
            match.status = request.data.get('status')

        match.save()

        return Response({
            'id': match.id,
            'home_team': match.home_team,
            'away_team': match.away_team,
            'home_score': match.home_score,
            'away_score': match.away_score,
            'match_date': match.match_date,
            'status': match.status
        })
    except Match.DoesNotExist:
        return Response({'error': 'Match not found'}, status=404)

@api_view(['DELETE'])
@require_role('administrator')
def delete_match(request, match_id):
    try:
        match = Match.objects.get(id=match_id)
        match.delete()
        return Response({'message': 'Match deleted successfully'}, status=200)
    except Match.DoesNotExist:
        return Response({'error': 'Match not found'}, status=404)


# Evenimente intr-un meci
@api_view(['GET'])
def get_events(request, match_id):
    try:
        match = Match.objects.get(id=match_id)
        events = match.events.all().values()
        return Response(list(events))
    except Match.DoesNotExist:
        return Response({'error': 'Match not found'}, status=404)

#Adaugare eveniment intr-un meci LIVE
@api_view(['POST'])
@require_role('administrator')
def create_event(request, match_id):
    try:
        match = Match.objects.get(id=match_id)
        # Validare: meciul trebuie să fie LIVE
        if match.status != 'LIVE':
            return Response({
                'error': f'Cannot add events to {match.status} match. Match must be LIVE.'
            }, status=400)

        event_type = request.data.get('event_type')
        team = request.data.get('team')
        minute = request.data.get('minute')
        description = request.data.get('description', '')

        # Validare campuri obligatorii
        if not event_type or not team or minute is None:
            return Response({
                'error': 'Missing required fields',
                'required_fields': ['event_type', 'team', 'minute']
            }, status=400)

        # Validare valori
        if event_type not in ['GOL', 'FAULT', 'SCHIMBARE']:
            return Response({'error': 'Invalid event_type. Must be GOL, FAULT, or SCHIMBARE'}, status=400)

        if team not in ['HOME', 'AWAY']:
            return Response({'error': 'Invalid team. Must be HOME or AWAY'}, status=400)

        # Creeaza payload-ul pentru RabbitMQ
        event_data = {
            'match_id': match.id,
            'home_team': match.home_team,
            'away_team': match.away_team,
            'event_type': event_type,
            'team': team,
            'minute': minute,
            'description': description
        }

        # Publica evenimentul in RabbitMQ pentru procesare asincrona
        success = rabbitmq_publisher.publish_event(event_data)

        if not success:
            return Response({
                'error': 'Failed to publish event to message queue'
            }, status=500)

        return Response({
            'message': 'Event accepted for processing',
            'match_id': match.id,
            'event_type': event_type,
            'team': team,
            'minute': minute
        }, status=202)

    except Match.DoesNotExist:
        return Response({'error': 'Match not found'}, status=404)
    except Exception as e:
        return Response({'error': str(e)}, status=400)
