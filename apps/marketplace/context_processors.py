from .models import Industry, Notification


def global_marketplace_context(request):
    unread_count = 0
    if request.user.is_authenticated:
        unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    return {
        'nav_industries': Industry.objects.all()[:8],
        'unread_notifications': unread_count,
    }
