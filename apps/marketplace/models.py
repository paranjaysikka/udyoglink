import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.text import slugify

from apps.accounts.models import INDIAN_STATES, Company


class Industry(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    icon = models.CharField(max_length=60, default='bi-gear-wide-connected')
    description = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Industries'
        ordering = ['display_order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ExhibitionStall(models.Model):
    company = models.OneToOneField(Company, on_delete=models.CASCADE, related_name='stall')
    stall_number = models.CharField(max_length=20, unique=True)
    pavilion = models.CharField(max_length=80, default='Hall A — Precision Engineering')
    tagline = models.CharField(max_length=180, blank=True)
    theme_color = models.CharField(max_length=20, default='#0B1F3A')
    banner_image = models.ImageField(upload_to='stall_banners/', blank=True, null=True)
    banner_static = models.CharField(max_length=140, blank=True)
    highlights = models.TextField(blank=True, help_text='Key exhibition highlights separated by new lines')
    is_featured = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def banner_url(self):
        if self.banner_image:
            return self.banner_image.url
        if self.banner_static:
            return f'/static/{self.banner_static}'
        return '/static/img/hero_industrial.jpg'

    @property
    def highlight_list(self):
        return [h.strip() for h in self.highlights.splitlines() if h.strip()]

    def __str__(self):
        return f'Stall {self.stall_number} — {self.company.name}'


class Product(models.Model):
    LISTING_TYPES = [
        ('product', 'Physical Product / Machinery'),
        ('service', 'Industrial Service'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='products')
    industry = models.ForeignKey(Industry, on_delete=models.PROTECT, related_name='products')
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    sku = models.CharField(max_length=40, blank=True)
    listing_type = models.CharField(max_length=20, choices=LISTING_TYPES, default='product')
    channel_b2b = models.BooleanField(default=True, verbose_name='B2B Bulk')
    channel_b2c = models.BooleanField(default=True, verbose_name='B2C Retail')
    channel_b2d = models.BooleanField(default=False, verbose_name='B2D Distribution')
    short_description = models.CharField(max_length=260)
    description = models.TextField()
    specifications = models.TextField(blank=True, help_text='Key: Value pairs, one per line')
    unit = models.CharField(max_length=30, default='unit')
    retail_price = models.DecimalField(max_digits=12, decimal_places=2, help_text='B2C price per single unit (INR)')
    bulk_price = models.DecimalField(max_digits=12, decimal_places=2, help_text='B2B wholesale/bulk price per unit (INR)')
    moq = models.PositiveIntegerField(default=10, verbose_name='Minimum Order Quantity (B2B)')
    bulk_tier_note = models.CharField(max_length=180, blank=True)
    stock_quantity = models.PositiveIntegerField(default=50)
    lead_time_days = models.PositiveIntegerField(default=7)
    weight_kg = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('5.00'))
    location_city = models.CharField(max_length=80)
    location_state = models.CharField(max_length=60, choices=INDIAN_STATES)
    is_approved = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_featured', '-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or 'item'
            slug = base
            idx = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{idx}'
                idx += 1
            self.slug = slug
        if not self.location_city and self.company_id:
            self.location_city = self.company.city
        if not self.location_state and self.company_id:
            self.location_state = self.company.state
        super().save(*args, **kwargs)

    @property
    def primary_image_url(self):
        img = self.images.filter(is_primary=True).first() or self.images.first()
        if img:
            return img.url
        return '/static/img/prod_cnc_machinery.jpg'

    @property
    def specs_dict(self):
        data = {}
        for line in self.specifications.splitlines():
            line = line.strip()
            if ':' in line:
                k, v = line.split(':', 1)
                data[k.strip()] = v.strip()
        return data

    @property
    def bulk_discount_pct(self):
        if self.retail_price and self.retail_price > self.bulk_price:
            return round(((self.retail_price - self.bulk_price) / self.retail_price) * 100)
        return 0

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    static_path = models.CharField(max_length=140, blank=True)
    caption = models.CharField(max_length=140, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def url(self):
        if self.image:
            return self.image.url
        if self.static_path:
            return f'/static/{self.static_path}'
        return '/static/img/prod_cnc_machinery.jpg'

    def __str__(self):
        return f'Image for {self.product.name}'


class Requirement(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('quoted', 'Quotes Received'),
        ('closed', 'Closed'),
    ]

    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='requirements')
    industry = models.ForeignKey(Industry, on_delete=models.PROTECT, related_name='requirements')
    title = models.CharField(max_length=180)
    description = models.TextField()
    quantity = models.PositiveIntegerField(default=50)
    unit = models.CharField(max_length=30, default='units')
    target_budget_per_unit = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    preferred_state = models.CharField(max_length=60, choices=INDIAN_STATES, blank=True)
    delivery_deadline_days = models.PositiveIntegerField(default=21)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Quotation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Reply'),
        ('quoted', 'Seller Quoted'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]

    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='quotations')
    requirement = models.ForeignKey(Requirement, on_delete=models.SET_NULL, null=True, blank=True, related_name='quotations')
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_quotations')
    seller_company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='received_quotations')
    quantity = models.PositiveIntegerField(default=10)
    requested_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    quoted_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    transport_cost_estimate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    lead_time_days = models.PositiveIntegerField(null=True, blank=True)
    message = models.TextField(blank=True)
    seller_reply = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def effective_unit_price(self):
        if self.quoted_price is not None:
            return self.quoted_price
        if self.product:
            return self.product.bulk_price if self.quantity >= self.product.moq else self.product.retail_price
        return self.requested_price or Decimal('0.00')

    @property
    def total_estimate(self):
        return (self.effective_unit_price * self.quantity) + (self.transport_cost_estimate or Decimal('0.00'))

    def __str__(self):
        target = self.product.name if self.product else (self.requirement.title if self.requirement else 'RFQ')
        return f'RFQ #{self.pk} — {target}'


class Order(models.Model):
    CHANNEL_CHOICES = [
        ('b2b', 'B2B Bulk Order'),
        ('b2c', 'B2C Retail Order'),
    ]
    STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('processing', 'In Production / Packing'),
        ('shipped', 'Dispatched'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    order_number = models.CharField(max_length=28, unique=True, blank=True)
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    seller_company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='orders')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='orders')
    quotation = models.OneToOneField(Quotation, on_delete=models.SET_NULL, null=True, blank=True, related_name='order')
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES, default='b2b')
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    transport_cost = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    shipping_address = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f'UL-{uuid.uuid4().hex[:8].upper()}'
        self.total_amount = (Decimal(self.unit_price) * self.quantity) + Decimal(self.transport_cost or 0)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_number


class Partnership(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved Partner'),
        ('rejected', 'Declined'),
    ]

    distributor_company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='outgoing_partnerships')
    manufacturer_company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='incoming_partnerships')
    territory = models.CharField(max_length=160)
    proposed_volume = models.CharField(max_length=120, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('distributor_company', 'manufacturer_company', 'territory')

    def __str__(self):
        return f'{self.distributor_company} ↔ {self.manufacturer_company} ({self.territory})'


class Favourite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favourites')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='favourited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} ♥ {self.product}'


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=140)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
