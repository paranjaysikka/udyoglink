from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('company/', views.company_profile, name='company_profile'),
    path('company/gallery/<int:pk>/delete/', views.delete_gallery_image, name='delete_gallery_image'),
    path('stall/', views.stall_editor, name='stall_editor'),
    path('products/', views.my_products, name='products'),
    path('products/new/', views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('requirements/', views.requirements_view, name='requirements'),
    path('quotations/', views.quotations_view, name='quotations'),
    path('quotations/<int:pk>/reply/', views.quotation_reply, name='quotation_reply'),
    path('quotations/<int:pk>/accept/', views.quotation_accept, name='quotation_accept'),
    path('orders/', views.orders_view, name='orders'),
    path('orders/<int:pk>/status/', views.order_update_status, name='order_update_status'),
    path('partnerships/', views.partnerships_view, name='partnerships'),
    path('partnerships/<int:pk>/update/', views.partnership_update, name='partnership_update'),
    path('favourites/', views.favourites_view, name='favourites'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('admin-panel/', views.admin_panel, name='admin_panel'),
    path('admin-panel/company/<int:pk>/', views.admin_toggle_company, name='admin_toggle_company'),
    path('admin-panel/product/<int:pk>/', views.admin_toggle_product, name='admin_toggle_product'),
]
