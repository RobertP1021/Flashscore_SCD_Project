from django.urls import path
from . import views

urlpatterns = [
    path('stream/', views.notifications_stream, name='notifications_stream'),
    path('heartbeat/', views.heartbeat, name='heartbeat'),
]
