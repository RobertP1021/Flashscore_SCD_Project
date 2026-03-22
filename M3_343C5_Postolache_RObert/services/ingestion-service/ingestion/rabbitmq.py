import pika
import json
import os
from django.conf import settings

class RabbitMQPublisher:
    def __init__(self):
        self.host = os.environ.get('RABBITMQ_HOST', 'rabbitmq')
        self.user = os.environ.get('RABBITMQ_USER', 'admin')
        self.password = os.environ.get('RABBITMQ_PASS', 'admin123')

    def publish_event(self, event_data):
        # Publica un eveniment in RabbitMQ
        try:
            # Conexiune la RabbitMQ
            credentials = pika.PlainCredentials(self.user, self.password)
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(host=self.host, credentials=credentials)
            )
            channel = connection.channel()

            # Declaram Exchange-ul si Queue-ul
            channel.exchange_declare(exchange='events', exchange_type='topic', durable=True)
            channel.queue_declare(queue='match_events', durable=True)
            channel.queue_bind(exchange='events', queue='match_events', routing_key='match.event')

            # Publicam mesajul in Exchange
            channel.basic_publish(
                exchange='events',
                routing_key='match.event',
                body=json.dumps(event_data),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                )
            )

            connection.close()
            return True

        except Exception as e:
            print(f"Error publishing to RabbitMQ: {str(e)}")
            return False

# Instanta globala a publisher-ului RabbitMQ
rabbitmq_publisher = RabbitMQPublisher()
