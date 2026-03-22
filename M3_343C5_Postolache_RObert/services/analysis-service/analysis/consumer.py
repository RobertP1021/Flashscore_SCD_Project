import pika
import json
import redis
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from analysis.models import MatchStats, Event

# Redis client
redis_client = redis.Redis(
    host=os.environ.get('REDIS_HOST', 'redis'),
    port=6379,
    password=os.environ.get('REDIS_PASS', 'admin123'),
    decode_responses=True
)

def process_event(event_data):
    # Proceseaza eveniment primit din RabbitMQ
    try:
        match_id = event_data['match_id']
        home_team = event_data['home_team']
        away_team = event_data['away_team']
        event_type = event_data['event_type']
        team = event_data['team']
        minute = event_data['minute']
        description = event_data.get('description', '')

        # Gaseste sau creeaza MatchStats
        match_stats, created = MatchStats.objects.get_or_create(
            match_id=match_id,
            defaults={
                'home_team': home_team,
                'away_team': away_team,
                'home_score': 0,
                'away_score': 0
            }
        )

        # Creeaza un nou Event
        Event.objects.create(
            match_stats=match_stats,
            event_type=event_type,
            team=team,
            minute=minute,
            description=description
        )

        # Actualizeaza scorul daca e gol
        if event_type == 'GOL':
            if team == 'HOME':
                match_stats.home_score += 1
            else:
                match_stats.away_score += 1
            match_stats.save()

        # Invalidare cache cu mecanism de cooldown (TTL)
        cache_key = f"stats:match:{match_id}"
        cooldown_key = f"stats:match:{match_id}:last_invalidation"

        # Verifica cand a fost ultima invalidare
        last_invalidation = redis_client.get(cooldown_key)

        if not last_invalidation:
            # Prima operatie pe cache seteaza TTL la 15s
            cached_data = redis_client.get(cache_key)
            # Daca exista cache, reseteaza-l cu TTL de 15s
            if cached_data:
                redis_client.setex(cache_key, 15, cached_data)
                print(f"Cache TTL set to 15s for match {match_id} (delayed invalidation)")
            else:
                print(f"No cache to invalidate for match {match_id}")

            # Activeaza cooldown pentru urmatoarele 15 secunde
            redis_client.setex(cooldown_key, 15, "1")
        else:
            # Daca e in cooldown, nu face nicio operatie pe cache
            print(f"Cache operation skipped (cooldown active) for match {match_id}")

        print(f"Processed: {event_type} for match {match_id} ({home_team} vs {away_team})")
        return True

    except Exception as e:
        print(f"Error processing event: {str(e)}")
        return False


def callback(ch, method, properties, body):
    # Callback pentru procesarea mesajelor RabbitMQ
    try:
        event_data = json.loads(body)
        success = process_event(event_data)
        if success:
            ch.basic_ack(delivery_tag=method.delivery_tag)
        else:
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
    except Exception as e:
        print(f"Error in callback: {str(e)}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def start_consumer():
    # Pornim consumer-ul RabbitMQ
    print("Starting RabbitMQ consumer...")

    # Conexiune la RabbitMQ
    credentials = pika.PlainCredentials(
        os.environ.get('RABBITMQ_USER', 'admin'),
        os.environ.get('RABBITMQ_PASS', 'admin123')
    )
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=os.environ.get('RABBITMQ_HOST', 'rabbitmq'),
            credentials=credentials
        )
    )
    channel = connection.channel()

    # Declaram Exchange-ul
    channel.exchange_declare(exchange='events', exchange_type='topic', durable=True)

    # Declaram propriul queue pentru analysis-service
    channel.queue_declare(queue='analysis_events', durable=True)

    # Bind queue-ul la Exchange cu routing key
    channel.queue_bind(exchange='events', queue='analysis_events', routing_key='match.event')

    # procesam cate un mesaj odata
    channel.basic_qos(prefetch_count=1)

    # Consumam mesaje din propriul queue
    channel.basic_consume(
        queue='analysis_events',
        on_message_callback=callback
    )

    print("Consumer started! Waiting for messages...")
    channel.start_consuming()


if __name__ == '__main__':
    start_consumer()
