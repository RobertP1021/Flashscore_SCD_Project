from django.db import models

class UserProfile(models.Model):
    ROLES = [
        ('administrator', 'Administrator'),
        ('utilizator', 'Utilizator'),
    ]
    
    keycloak_id = models.CharField(max_length=255, unique=True)
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=100)
    role = models.CharField(max_length=20, choices=ROLES, default='utilizator')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.username
    
class Subscription(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='subscriptions')
    # Stocam doar ID-ul meciului
    match_id = models.IntegerField()
    subscribed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'match_id') # Previne dubla abonare
        ordering = ['-subscribed_at']

    def __str__(self):
        return f"{self.user.username} -> Match {self.match_id}"
