from django.db import models

# Create your models here.
class Match(models.Model):
    STATUS_CHOICES = [
        ('SCHEDULED', 'Scheduled'),
        ('LIVE', 'Live'),
        ('FINISHED', 'Finished'),
    ]

    home_team = models.CharField(max_length=100)
    away_team = models.CharField(max_length=100)
    home_score = models.IntegerField(default=0)
    away_score = models.IntegerField(default=0)
    match_date = models.DateTimeField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='SCHEDULED')

    def __str__(self):
        return f"{self.home_team} vs {self.away_team} ({self.status})"


class Event(models.Model):
    EVENT_TYPES = [
        ('GOL', 'Gol'),
        ('FAULT', 'Fault'),
        ('SCHIMBARE', 'Schimbare'),
    ]

    TEAM_CHOICES = [
        ('HOME', 'Home'),
        ('AWAY', 'Away'),
    ]

    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='events')
    event_type = models.CharField(max_length=10, choices=EVENT_TYPES)
    team = models.CharField(max_length=4, choices=TEAM_CHOICES)
    minute = models.IntegerField()
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['minute']

    def __str__(self):
        return f"{self.event_type} - {self.match} (min {self.minute})"


