from django.conf import settings
from django.db import models

from apps.marketplace.models import Product


class RecommendationLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_recommendations'
    )
    query = models.CharField(max_length=255)
    recommended_product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='recommendation_logs')
    score = models.DecimalField(max_digits=5, decimal_places=2)
    quantity = models.PositiveIntegerField(default=10)
    total_cost_estimate = models.DecimalField(max_digits=14, decimal_places=2)
    potential_savings = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    explanation = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.query} -> {self.recommended_product.name} ({self.score}%)'
