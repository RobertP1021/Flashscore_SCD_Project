from django.urls import path, include

urlpatterns = [
    path('stats/', include('analysis.urls')),
]
