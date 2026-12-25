from django import forms

from apps.accounts.forms import StyledFormMixin

from .models import ExhibitionStall, Order, Partnership, Product, Quotation, Requirement


class ProductForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'name', 'industry', 'listing_type', 'sku',
            'channel_b2b', 'channel_b2c', 'channel_b2d',
            'short_description', 'description', 'specifications',
            'unit', 'retail_price', 'bulk_price', 'moq', 'bulk_tier_note',
            'stock_quantity', 'lead_time_days', 'weight_kg',
            'location_city', 'location_state', 'is_active',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'specifications': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Material: SS 304\nVoltage: 415V 3-Phase\nWarranty: 24 Months'}),
            'short_description': forms.TextInput(attrs={'placeholder': 'Concise one-line industrial summary'}),
        }

    def clean(self):
        cleaned = super().clean()
        retail = cleaned.get('retail_price')
        bulk = cleaned.get('bulk_price')
        if retail is not None and bulk is not None and bulk > retail:
            self.add_error('bulk_price', 'Bulk (B2B) price should not exceed single-unit retail (B2C) price.')
        return cleaned


class ExhibitionStallForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = ExhibitionStall
        fields = ['stall_number', 'pavilion', 'tagline', 'theme_color', 'highlights', 'banner_image']
        widgets = {
            'highlights': forms.Textarea(attrs={'rows': 3, 'placeholder': 'ISO 9001:2015 Certified\nPan-India Freight Dispatch\nCustom OEM Machining'}),
        }


class RequirementForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Requirement
        fields = ['title', 'industry', 'description', 'quantity', 'unit', 'target_budget_per_unit', 'preferred_state', 'delivery_deadline_days']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class QuotationRequestForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Quotation
        fields = ['quantity', 'requested_price', 'message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Specify delivery city, GST billing, certifications, or custom sizing...'}),
        }


class QuotationReplyForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Quotation
        fields = ['quoted_price', 'transport_cost_estimate', 'lead_time_days', 'seller_reply', 'status']
        widgets = {
            'seller_reply': forms.Textarea(attrs={'rows': 3}),
        }


class OrderCreateForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Order
        fields = ['channel', 'quantity', 'shipping_address']
        widgets = {
            'shipping_address': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Full factory / warehouse address with pincode'}),
        }


class PartnershipForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Partnership
        fields = ['territory', 'proposed_volume', 'message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Share your dealer network size, warehousing capacity, and target districts...'}),
        }
