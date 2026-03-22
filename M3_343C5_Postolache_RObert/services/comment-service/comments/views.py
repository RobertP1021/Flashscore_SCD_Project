from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Comment
from .auth import require_auth
import redis
import json
import os

redis_client = redis.Redis(
    host=os.environ.get('REDIS_HOST', 'redis'),
    port=6379,
    password=os.environ.get('REDIS_PASS', 'admin123'),
    decode_responses=True
)

@api_view(['GET'])
def get_comments(request, match_id):
    # Returneaza comentariile pentru un meci, folosind cache Redis
    try:
        cache_key = f"comments:match:{match_id}"

        # Verificam in cache
        cached_data = redis_client.get(cache_key)
        if cached_data:
            return Response({
                'source': 'cache',
                'comments': json.loads(cached_data)
            })

        # Daca nu e in cache, luam din baza de date
        comments = Comment.objects.filter(match_id=match_id).values(
            'id', 'user_id', 'username', 'content', 'created_at'
        )

        comments_list = [
            {
                'id': c['id'],
                'user_id': c['user_id'],
                'username': c['username'],
                'content': c['content'],
                'created_at': c['created_at'].isoformat()
            } for c in comments
        ]

        # Salvam in cache, fara TTL (se invalideaza la orice comentariu nou)
        redis_client.set(cache_key, json.dumps(comments_list))

        return Response({
            'source': 'database',
            'comments': comments_list
        })

    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@require_auth
def create_comment(request, match_id):
    try:
        # Luam informatii despre user din token-ul verificat
        user_id_din_sso = request.user_info.get('sub') 
        username_din_sso = request.user_info.get('preferred_username')
        
        # Luam continutul comentariului din request
        content = request.data.get('content')

        if not content:
            return Response({'error': 'Scrie ceva în comentariu!'}, status=400)

        # Cream comentariul in baza de date
        comment = Comment.objects.create(
            match_id=match_id,
            user_id=user_id_din_sso,
            username=username_din_sso,
            content=content
        )

        # Invalideaza cache-ul Redis
        redis_client.delete(f"comments:match:{match_id}")

        return Response({'status': 'Succes!', 'user': username_din_sso}, status=201)
    except Exception as e:
        return Response({'error': str(e)}, status=500)