from django.db import models

class Comment(models.Model):
    match_id = models.IntegerField()
    user_id = models.CharField(max_length=255)
    username = models.CharField(max_length=100)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['match_id', '-created_at']),
        ]

    def __str__(self):
        return f"Comment by {self.username} on match {self.match_id}"
