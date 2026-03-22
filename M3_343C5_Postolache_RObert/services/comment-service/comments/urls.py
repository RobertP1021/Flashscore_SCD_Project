from django.urls import path
from . import views

urlpatterns = [
    path('<int:match_id>/', views.get_comments, name='get_comments'),
    path('<int:match_id>/create/', views.create_comment, name='create_comment'),
]
