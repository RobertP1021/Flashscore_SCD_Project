from django.urls import path
from . import views

urlpatterns = [
    # Match endpoints
    path('', views.get_matches, name='list_matches'),
    path('<int:match_id>/', views.get_match, name='get_match'),
    path('event/', views.create_match, name='create_match'),
    path('<int:match_id>/update/', views.update_match, name='update_match'),
    path('<int:match_id>/delete/', views.delete_match, name='delete_match'),

    # Event endpoints
    path('<int:match_id>/events/', views.get_events, name='list_events'),
    path('<int:match_id>/events/add/', views.create_event, name='create_event'),
]