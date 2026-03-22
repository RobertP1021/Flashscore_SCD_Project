from django.urls import path
from . import views

urlpatterns = [
    path('<int:match_id>/', views.get_match_stats, name='get_match_stats'),
]
