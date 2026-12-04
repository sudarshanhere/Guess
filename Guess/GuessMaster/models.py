from django.db import models


class GameResult(models.Model):
    player_name = models.CharField(max_length=50, default='Anonymous')
    target_number = models.PositiveIntegerField()
    attempts = models.PositiveSmallIntegerField()
    won = models.BooleanField(default=False)
    played_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-won', 'attempts', 'played_at']

    def __str__(self):
        result = 'Won' if self.won else 'Lost'
        return f'{self.player_name} - {result} in {self.attempts} attempts'