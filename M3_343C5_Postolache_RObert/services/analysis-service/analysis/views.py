from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import MatchStats
import redis
import json
import os

# Redis client
redis_client = redis.Redis(
    host=os.environ.get('REDIS_HOST', 'redis'),
    port=6379,
    password=os.environ.get('REDIS_PASS', 'admin123'),
    decode_responses=True
)

@api_view(['GET'])
def get_match_stats(request, match_id):
    # Returneaza statisticile unui meci, folosind cache Redis
    try:
        cache_key = f"stats:match:{match_id}"

        # Incercam sa luam din cache Redis
        cached_data = redis_client.get(cache_key)
        if cached_data:
            return Response({
                'source': 'cache',
                **json.loads(cached_data)
            })

        # Daca nu avem in cache, luam din baza de date
        match_stats = MatchStats.objects.get(match_id=match_id)

        # Ia toate eventurile
        events = match_stats.events.all().values(
            'event_type', 'team', 'minute', 'description', 'created_at'
        )

        stats_data = {
            'match_id': match_stats.match_id,
            'home_team': match_stats.home_team,
            'away_team': match_stats.away_team,
            'home_score': match_stats.home_score,
            'away_score': match_stats.away_score,
            'events': [
                {
                    'event_type': e['event_type'],
                    'team': e['team'],
                    'minute': e['minute'],
                    'description': e['description'],
                    'created_at': e['created_at'].isoformat()
                } for e in events
            ],
            'updated_at': match_stats.updated_at.isoformat()
        }

        # Salvam in cache cu TTL de 5 minute -> Backup in caz ca nu se invalideaza corect
        redis_client.setex(cache_key, 300, json.dumps({
            'match_id': match_stats.match_id,
            'home_team': match_stats.home_team,
            'away_team': match_stats.away_team,
            'home_score': match_stats.home_score,
            'away_score': match_stats.away_score,
            'events': stats_data['events']
        }))

        return Response({
            'source': 'database',
            **stats_data
        })

    except MatchStats.DoesNotExist:
        return Response({'error': 'Match stats not found'}, status=404)
    except Exception as e:
        return Response({'error': str(e)}, status=500)
