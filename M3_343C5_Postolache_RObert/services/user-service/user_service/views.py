import requests
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import UserProfile, Subscription
from .auth import keycloak_openid, require_auth

INGESTION_SERVICE_URL = "http://ingestion-service:8000"

@api_view(['POST'])
def login(request):
    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return Response({
            'error': 'Missing required fields',
            'required_fields': ['username', 'password']
        }, status=400)

    try:
        # Obtinem token de la Keycloak
        token = keycloak_openid.token(username, password)
        return Response(token, status=200)
    except Exception as e:
        return Response({'error': f'Login failed: {str(e)}'}, status=401)

# Abonare utilizator la meci
@api_view(['POST'])
@require_auth
def subscribe_match(request):
    match_id = request.data.get('match_id')
    
    if not match_id:
        return Response({'error': 'Field match_id is required'}, status=400)

    try:
        # Extragem userul din token
        k_id = request.user_info.get('sub')
        username = request.user_info.get('preferred_username', 'Unknown')
        email = request.user_info.get('email', '')

        #Gasim / Cream profilul utilizatorului
        user, _ = UserProfile.objects.get_or_create(
            keycloak_id=k_id,
            defaults={'username': username, 'email': email}
        )

        # Cream abonamentul
        # Verificam daca meciul exista validand cu ingestion-service
        check_req = requests.get(f"{INGESTION_SERVICE_URL}/matches/{match_id}/")
        if check_req.status_code == 404: return Response({'error': 'Match does not exist'}, 404)

        sub, created = Subscription.objects.get_or_create(user=user, match_id=match_id)

        if created:
            return Response({'message': f'Subscribed to match {match_id}'}, status=201)
        else:
            return Response({'message': f'Already subscribed to match {match_id}'}, status=200)

    except Exception as e:
        return Response({'error': str(e)}, status=500)

# Returneaza lista meciurilor la care este abonat utilizatorul
@api_view(['GET'])
@require_auth
def get_user_subscriptions(request):
    try:
        #Identificam utilizatorul din token
        k_id = request.user_info.get('sub')
        user = UserProfile.objects.get(keycloak_id=k_id)
        
        # Luam ID-urile meciurilor la care este abonat
        match_ids = user.subscriptions.values_list('match_id', flat=True)
        
        detailed_matches = []

        # Iteram prin ID-urile meciurilor și cerem detalii din ingestion-service
        for m_id in match_ids:
            try:
                # Request intern user-service catre ingestion-service
                # Folosim endpoint-ul get_match definit în ingestion-service
                response = requests.get(f"{INGESTION_SERVICE_URL}/matches/{m_id}/", timeout=3)
                
                if response.status_code == 200:
                    detailed_matches.append(response.json())
                else:
                    detailed_matches.append({'id': m_id, 'status': 'Data Unavailable'})
            except requests.exceptions.RequestException:
                 detailed_matches.append({'id': m_id, 'status': 'Service Unavailable'})

        return Response({
            'username': user.username,
            'subscriptions': detailed_matches
        }, status=200)

    except UserProfile.DoesNotExist:
        return Response({'subscriptions': []}, status=200)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


# Endpoint pentru notification-service
def get_match_subscribers(request, match_id):
    # Returneaza lista utilizatorilor abonati la un meci
    try:
        # Gaseste toate abonamentele pentru meciul dat
        subscriptions = Subscription.objects.filter(match_id=match_id).select_related('user')

        # Construieste lista de utilizatori
        subscribers = [
            {
                'id': sub.user.id,
                'keycloak_id': sub.user.keycloak_id,
                'username': sub.user.username,
                'email': sub.user.email
            }
            for sub in subscriptions
        ]

        return Response({
            'match_id': match_id,
            'subscribers': subscribers,
            'count': len(subscribers)
        }, status=200)

    except Exception as e:
        return Response({'error': str(e)}, status=500)