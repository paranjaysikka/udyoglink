from django.urls import path

from . import views

app_name = 'ai_engine'

urlpatterns = [
    path('finder/', views.finder, name='finder'),
    path('assistant/api/', views.assistant_api, name='assistant_api'),
]
