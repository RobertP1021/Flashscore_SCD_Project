#!/bin/bash

echo "=========================================="
echo "Flashscore - Start"
echo "=========================================="

# Initializeaza daca nu este deja un swarm Docker activ
docker info | grep -q "Swarm: active" || docker swarm init

# Build imagini Docker
echo "Building imagini Docker..."
docker build -t flashscore-user-service ./services/user-service
docker build -t flashscore-ingestion-service ./services/ingestion-service
docker build -t flashscore-analysis-service ./services/analysis-service
docker build -t flashscore-comment-service ./services/comment-service
docker build -t flashscore-notification-service ./services/notification-service

# Deploy stack
echo "Deploying stack..."
docker stack deploy -c docker-compose.yml flashscore

echo ""
echo "Astept serviciile sa porneasca..."
sleep 15

echo ""
echo "Status servicii:"
docker service ls

echo ""
echo "=========================================="
echo "Aplicatia a pornit!"
echo "=========================================="
echo ""
echo "Servicii disponibile:"
echo "   User Service:         http://localhost:8001"
echo "   Ingestion Service:    http://localhost:8002"
echo "   Analysis Service:     http://localhost:8003"
echo "   Comment Service:      http://localhost:8004"
echo "   Notification Service: http://localhost:8005"
echo "   Keycloak:             http://localhost:8080"
echo "   RabbitMQ:             http://localhost:15672"
echo ""