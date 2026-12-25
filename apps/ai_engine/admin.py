from django.contrib import admin

from .models import RecommendationLog


@admin.register(RecommendationLog)
class RecommendationLogAdmin(admin.ModelAdmin):
    list_display = ('query', 'recommended_product', 'score', 'quantity', 'total_cost_estimate', 'potential_savings', 'created_at')
    list_filter = ('created_at',)
