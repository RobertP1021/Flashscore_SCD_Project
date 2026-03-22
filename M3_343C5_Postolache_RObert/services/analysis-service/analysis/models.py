from django.db import models

class MatchStats(models.Model):
    match_id = models.IntegerField(unique=True)
    home_team = models.CharField(max_length=200)
    away_team = models.CharField(max_length=200)
    home_score = models.IntegerField(default=0)
    away_score = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'match_stats'
        verbose_name_plural = 'Match Stats'

    def __str__(self):
        return f"{self.home_team} vs {self.away_team} ({self.home_score}-{self.away_score})"


class Event(models.Model):
    match_stats = models.ForeignKey(MatchStats, on_delete=models.CASCADE, related_name='events')
    event_type = models.CharField(max_length=50)
    team = models.CharField(max_length=10)
    minute = models.IntegerField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'events'
        ordering = ['minute']

    def __str__(self):
        return f"{self.event_type} - {self.team} (min {self.minute})"
