from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.text import slugify


INDIAN_STATES = [
    ('Maharashtra', 'Maharashtra'),
    ('Gujarat', 'Gujarat'),
    ('Tamil Nadu', 'Tamil Nadu'),
    ('Karnataka', 'Karnataka'),
    ('Delhi NCR', 'Delhi NCR'),
    ('Uttar Pradesh', 'Uttar Pradesh'),
    ('Punjab', 'Punjab'),
    ('Haryana', 'Haryana'),
    ('Rajasthan', 'Rajasthan'),
    ('Telangana', 'Telangana'),
    ('Andhra Pradesh', 'Andhra Pradesh'),
    ('West Bengal', 'West Bengal'),
    ('Madhya Pradesh', 'Madhya Pradesh'),
    ('Kerala', 'Kerala'),
    ('Odisha', 'Odisha'),
]


class Role(models.Model):
    BUYER = 'buyer'
    SELLER = 'seller'
    WHOLESALER = 'wholesaler'
    DISTRIBUTOR = 'distributor'
    SERVICE_PROVIDER = 'service_provider'
    ADMIN = 'admin'

    ROLE_CHOICES = [
        (BUYER, 'Buyer'),
        (SELLER, 'Seller / Manufacturer'),
        (WHOLESALER, 'Wholesaler'),
        (DISTRIBUTOR, 'Distributor'),
        (SERVICE_PROVIDER, 'Industrial Service Provider'),
        (ADMIN, 'Admin'),
    ]

    code = models.CharField(max_length=32, unique=True, choices=ROLE_CHOICES)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=60, default='bi-briefcase')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class User(AbstractUser):
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=60, choices=INDIAN_STATES, blank=True)
    roles = models.ManyToManyField(Role, blank=True, related_name='users')
    active_role = models.ForeignKey(
        Role, on_delete=models.SET_NULL, null=True, blank=True, related_name='active_users'
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    is_email_verified = models.BooleanField(default=True)

    def has_role(self, code):
        if code == Role.ADMIN and (self.is_superuser or self.is_staff):
            return True
        return self.roles.filter(code=code).exists()

    @property
    def role_codes(self):
        codes = list(self.roles.values_list('code', flat=True))
        if (self.is_superuser or self.is_staff) and Role.ADMIN not in codes:
            codes.append(Role.ADMIN)
        return codes

    @property
    def is_admin_role(self):
        return self.has_role(Role.ADMIN)

    @property
    def primary_company(self):
        return self.companies.first()

    def get_active_role_code(self):
        if self.active_role:
            return self.active_role.code
        codes = self.role_codes
        if Role.ADMIN in codes:
            return Role.ADMIN
        return codes[0] if codes else Role.BUYER

    def __str__(self):
        return self.get_full_name() or self.username


class Company(models.Model):
    BUSINESS_TYPES = [
        ('manufacturer', 'Manufacturer / MSME Factory'),
        ('wholesaler', 'Wholesaler / Bulk Trader'),
        ('distributor', 'Authorized Distributor'),
        ('service_provider', 'Industrial Service Provider'),
        ('buyer', 'Industrial Buyer / Enterprise'),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='companies')
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    business_type = models.CharField(max_length=32, choices=BUSINESS_TYPES, default='manufacturer')
    gst_number = models.CharField(max_length=20, blank=True)
    udyam_number = models.CharField(max_length=30, blank=True)
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=60, choices=INDIAN_STATES)
    address = models.TextField(blank=True)
    pincode = models.CharField(max_length=12, blank=True)
    established_year = models.PositiveIntegerField(null=True, blank=True)
    employee_count = models.CharField(max_length=40, blank=True, default='10–50')
    description = models.TextField(blank=True)
    capabilities = models.TextField(blank=True, help_text='Service capabilities, certifications, machinery list')
    target_territories = models.CharField(max_length=255, blank=True, help_text='States/regions for distribution')
    website = models.URLField(blank=True)
    logo = models.ImageField(upload_to='company_logos/', blank=True, null=True)
    banner_static = models.CharField(max_length=120, blank=True, help_text='Optional static image path for seeded demos')
    reliability_score = models.DecimalField(max_digits=5, decimal_places=2, default=88.00)
    response_rate = models.PositiveIntegerField(default=92)
    is_verified = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Companies'
        ordering = ['-is_verified', '-reliability_score', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or 'company'
            slug = base
            idx = 1
            while Company.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{idx}'
                idx += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def location_display(self):
        return f'{self.city}, {self.state}'

    def __str__(self):
        return self.name


class CompanyImage(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='gallery_images')
    image = models.ImageField(upload_to='factory_gallery/', blank=True, null=True)
    static_path = models.CharField(max_length=140, blank=True)
    caption = models.CharField(max_length=160, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    @property
    def url(self):
        if self.image:
            return self.image.url
        if self.static_path:
            return f'/static/{self.static_path}'
        return '/static/img/hero_industrial.jpg'

    def __str__(self):
        return f'{self.company.name} — {self.caption or "Factory photo"}'
