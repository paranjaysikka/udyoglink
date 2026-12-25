from django.contrib import admin

from .models import (
    ExhibitionStall,
    Favourite,
    Industry,
    Notification,
    Order,
    Partnership,
    Product,
    ProductImage,
    Quotation,
    Requirement,
)


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'display_order')
    prepopulated_fields = {'slug': ('name',)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'industry', 'listing_type', 'retail_price', 'bulk_price', 'moq', 'is_approved', 'is_featured')
    list_filter = ('listing_type', 'industry', 'is_approved', 'is_featured', 'channel_b2b', 'channel_b2c', 'channel_b2d')
    search_fields = ('name', 'company__name', 'specifications')
    inlines = [ProductImageInline]


@admin.register(ExhibitionStall)
class ExhibitionStallAdmin(admin.ModelAdmin):
    list_display = ('stall_number', 'company', 'pavilion', 'is_featured', 'views_count')


admin.site.register(Requirement)
admin.site.register(Quotation)
admin.site.register(Order)
admin.site.register(Partnership)
admin.site.register(Favourite)
admin.site.register(Notification)
