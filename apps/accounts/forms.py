from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Company, CompanyImage, Role, User


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxSelectMultiple):
                widget.attrs.setdefault('class', 'role-checkbox-group')
            elif isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            else:
                widget.attrs.setdefault('class', 'form-control')


class LoginForm(StyledFormMixin, AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'placeholder': 'Username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Password'}))


class RegisterForm(StyledFormMixin, UserCreationForm):
    first_name = forms.CharField(max_length=60, required=True)
    last_name = forms.CharField(max_length=60, required=False)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)
    company_name = forms.CharField(max_length=180, required=False, help_text='Required for Seller, Wholesaler, Distributor, or Service Provider')
    roles = forms.ModelMultipleChoiceField(
        queryset=Role.objects.exclude(code=Role.ADMIN),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        help_text='Select one or more business roles for your account.',
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone', 'city', 'state', 'roles', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['roles'].queryset = Role.objects.exclude(code=Role.ADMIN)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.phone = self.cleaned_data.get('phone', '')
        if commit:
            user.save()
            selected_roles = self.cleaned_data['roles']
            user.roles.set(selected_roles)
            first_role = selected_roles.first()
            if first_role:
                user.active_role = first_role
                user.save(update_fields=['active_role'])

            company_name = self.cleaned_data.get('company_name', '').strip()
            role_codes = set(selected_roles.values_list('code', flat=True))
            needs_company = bool(role_codes & {Role.SELLER, Role.WHOLESALER, Role.DISTRIBUTOR, Role.SERVICE_PROVIDER})
            if company_name or needs_company:
                btype = 'manufacturer'
                if Role.SELLER in role_codes:
                    btype = 'manufacturer'
                elif Role.WHOLESALER in role_codes:
                    btype = 'wholesaler'
                elif Role.DISTRIBUTOR in role_codes:
                    btype = 'distributor'
                elif Role.SERVICE_PROVIDER in role_codes:
                    btype = 'service_provider'
                else:
                    btype = 'buyer'
                Company.objects.create(
                    owner=user,
                    name=company_name or f"{user.get_full_name() or user.username} Enterprises",
                    business_type=btype,
                    city=user.city or 'Pune',
                    state=user.state or 'Maharashtra',
                    is_approved=True,
                )
        return user


class CompanyForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Company
        fields = [
            'name', 'business_type', 'gst_number', 'udyam_number',
            'city', 'state', 'address', 'pincode', 'established_year',
            'employee_count', 'description', 'capabilities', 'target_territories',
            'website', 'logo',
        ]
        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
            'description': forms.Textarea(attrs={'rows': 3}),
            'capabilities': forms.Textarea(attrs={'rows': 2}),
        }


class CompanyImageForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = CompanyImage
        fields = ['image', 'caption']
