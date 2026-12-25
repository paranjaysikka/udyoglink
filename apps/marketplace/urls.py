from django.urls import path

from . import views

app_name = 'marketplace'

urlpatterns = [
    path('', views.landing, name='landing'),
    path('marketplace/', views.product_list, name='product_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('stalls/', views.stall_list, name='stall_list'),
    path('stall/<slug:slug>/', views.stall_detail, name='stall_detail'),
    path('compare/', views.compare_suppliers, name='compare'),
    path('requirements/', views.requirement_list, name='requirements'),
    path('favourite/<int:product_id>/', views.toggle_favourite, name='toggle_favourite'),
    path('rfq/<int:product_id>/', views.request_quotation, name='request_quotation'),
    path('order/<int:product_id>/', views.place_order, name='place_order'),
    path('partnership/<int:company_id>/', views.request_partnership, name='request_partnership'),
]
