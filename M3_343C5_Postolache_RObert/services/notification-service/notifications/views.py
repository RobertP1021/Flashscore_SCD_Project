from django.http import StreamingHttpResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response
import redis
import json
import time
import os

redis_client = redis.Redis(
    host=os.environ.get('REDIS_HOST', 'redis'),
    port=6379,
    password=os.environ.get('REDIS_PASS', 'admin123'),
    decode_responses=True
)

# SSE endpoint pentru notificari live
def notifications_stream(request):
    """Server-Sent Events endpoint pentru notificări live"""
    user_id = request.GET.get('user_id')

    if not user_id:
        return StreamingHttpResponse("event: error\ndata: Missing user_id\n\n", content_type='text/event-stream')

    def event_stream():
        # Seteaza utilizatorul ca fiind online
        redis_client.setex(f"user:{user_id}:online", 60, "1")

        # Stream continuu
        pubsub = redis_client.pubsub()
        pubsub.subscribe(f"notifications:{user_id}")

        # Trimite instant mesajul de confirmare
        yield f"event: connected\ndata: {{\"message\": \"Connected to notifications\"}}\n\n"

        try:
            while True:
                # Consuma toate mesajele disponibile
                has_messages = False
                for _ in range(10):
                    message = pubsub.get_message(ignore_subscribe_messages=True)
                    if message and message['type'] == 'message':
                        # Trimite notificarea catre client
                        yield f"event: notification\ndata: {message['data']}\n\n"
                        has_messages = True
                    time.sleep(0.01)

                # Keep-alive doar daca nu am avut mesaje
                if not has_messages:
                    yield ": keepalive\n\n"

                # Heartbeat - refresh TTL
                redis_client.expire(f"user:{user_id}:online", 60)
                time.sleep(0.9)
        except GeneratorExit:
            # Client deconectat
            redis_client.delete(f"user:{user_id}:online")
            pubsub.unsubscribe()
            pubsub.close()

    response = StreamingHttpResponse(event_stream(), content_type='text/event-stream')
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    return response


# Heartbeat endpoint
@api_view(['POST'])
def heartbeat(request):
    # Primeste heartbeat de la client pentru a mentine statusul online
    user_id = request.data.get('user_id')

    if not user_id:
        return Response({'error': 'user_id required'}, status=400)

    # Refresh TTL
    redis_client.setex(f"user:{user_id}:online", 60, "1")

    return Response({'status': 'online'})
