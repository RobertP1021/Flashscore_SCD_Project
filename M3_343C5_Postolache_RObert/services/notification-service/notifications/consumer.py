import pika
import json
import redis
import os
import time
import requests
from threading import Timer

# Redis client
redis_client = redis.Redis(
    host=os.environ.get('REDIS_HOST', 'redis'),
    port=6379,
    password=os.environ.get('REDIS_PASS', 'admin123'),
    decode_responses=True
)

# URL user-service pentru comunicare intre microservicii
USER_SERVICE_URL = "http://user-service:8000/api"


def get_subscribed_users(match_id):
    # Preia utilizatorii abonati la un meci din user-service
    try:
        # HTTP Request catre user-service
        response = requests.get(
            f"{USER_SERVICE_URL}/matches/{match_id}/subscribers/",
            timeout=5
        )

        if response.status_code == 200:
            data = response.json()
            return data.get('subscribers', [])
        else:
            print(f"Error fetching subscribers from user-service: {response.status_code}")
            return []

    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to user-service: {str(e)}")
        return []


def is_user_online(user_id):
    # Verifica daca un utilizator este conectat la SSE  
    return redis_client.exists(f"user:{user_id}:online") == 1


def send_sse_notification(user_id, notification_data):
    # trimite notificare SSE utilizatorului
    redis_client.publish(f"notifications:{user_id}", json.dumps(notification_data))
    print(f"SSE notification sent to user {user_id}")


def send_email_fallback(email, notification_data):
    # Trimite notificare prin email (simulat prin print)
    print(f"EMAIL FALLBACK to {email}:")
    print(f"   Subject: Gol marcat!")
    print(f"   Body: {notification_data['message']}")


def process_event(event_data):
    # Proceseaza eveniment primit din RabbitMQ
    try:
        match_id = event_data.get('match_id')
        event_type = event_data.get('event_type')
        home_team = event_data.get('home_team')
        away_team = event_data.get('away_team')
        minute = event_data.get('minute')

        # Doar pentru goluri trimitem notificări
        if event_type != 'GOL':
            return

        print(f"\nProcessing notification for match {match_id} (GOL at min {minute})")

        # Gasim utilizatorii abonati la acest meci
        subscribed_users = get_subscribed_users(match_id)

        if not subscribed_users:
            print("   No subscribed users")
            return

        notification_data = {
            'type': 'goal',
            'match_id': match_id,
            'home_team': home_team,
            'away_team': away_team,
            'minute': minute,
            'message': f"⚽ GOL la minutul {minute}! {home_team} vs {away_team}"
        }

        for user in subscribed_users:
            user_id = user['keycloak_id']
            email = user['email']

            # Verificam daca utilizatorul este online
            if is_user_online(user_id):
                # Trimite SSE
                send_sse_notification(user_id, notification_data)

                # Seteaza un fallback pentru email dupa 30s
                def fallback():
                    if not is_user_online(user_id):
                        send_email_fallback(email, notification_data)

                Timer(30.0, fallback).start()
            else:
                # Offline - trimite direct Email
                send_email_fallback(email, notification_data)

    except Exception as e:
        print(f"Error processing event: {str(e)}")


def callback(ch, method, properties, body):
    # Callback pentru procesarea mesajelor RabbitMQ
    try:
        event_data = json.loads(body)
        process_event(event_data)
        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        print(f"Error in callback: {str(e)}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def start_consumer():
    # Porneste consumer-ul RabbitMQ pentru notificari
    print("Starting notification consumer...")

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

    # Declaram Exchange-ul (topic)
    channel.exchange_declare(exchange='events', exchange_type='topic', durable=True)

    # Declaram propriul queue pentru notification-service
    channel.queue_declare(queue='notification_events', durable=True)

    # Bind queue-ul la Exchange cu routing key
    channel.queue_bind(exchange='events', queue='notification_events', routing_key='match.event')

    # Setam QoS
    channel.basic_qos(prefetch_count=1)

    # Consumam mesaje din propriul queue
    channel.basic_consume(queue='notification_events', on_message_callback=callback)

    print("Notification consumer started!")
    channel.start_consuming()


if __name__ == '__main__':
    start_consumer()
