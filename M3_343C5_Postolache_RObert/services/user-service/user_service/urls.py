from django.urls import path
from .views import login, subscribe_match, get_user_subscriptions, get_match_subscribers

urlpatterns = [
    path('login/', login, name='login'),
    path('subscriptions/<int:match_id>/', subscribe_match, name='subscribe'),
    path('subscriptions/add/', subscribe_match, name='subscribe_match'),
    path('subscriptions/list/', get_user_subscriptions, name='my_subscriptions'),
    path('matches/<int:match_id>/subscribers/', get_match_subscribers, name='match_subscribers'),
]