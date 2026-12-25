from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.forms import CompanyForm, CompanyImageForm
from apps.accounts.models import Company, CompanyImage, Role, User
from apps.ai_engine.services import recommend_buyers_for_company, score_products
from apps.marketplace.forms import (
    ExhibitionStallForm,
    ProductForm,
    QuotationReplyForm,
    RequirementForm,
)
from apps.marketplace.models import (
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


def _ensure_company(user, default_type='manufacturer'):
    company = user.primary_company
    if not company:
        company = Company.objects.create(
            owner=user,
            name=f'{user.get_full_name() or user.username} Enterprises',
            business_type=default_type,
            city=user.city or 'Pune',
            state=user.state or 'Maharashtra',
            is_approved=True,
        )
    return company


@login_required
def home(request):
    user = request.user
    role_code = user.get_active_role_code()
    company = user.primary_company
    notifications = Notification.objects.filter(user=user)[:6]

    context = {
        'role_code': role_code,
        'company': company,
        'notifications': notifications,
        'all_roles': Role.objects.exclude(code=Role.ADMIN),
    }

    if role_code == Role.ADMIN and user.is_admin_role:
        return redirect('dashboard:admin_panel')

    if role_code in (Role.SELLER, Role.WHOLESALER, Role.SERVICE_PROVIDER):
        company = _ensure_company(user, 'service_provider' if role_code == Role.SERVICE_PROVIDER else ('wholesaler' if role_code == Role.WHOLESALER else 'manufacturer'))
        products = company.products.all()
        received_quotes = Quotation.objects.filter(seller_company=company)
        orders = Order.objects.filter(seller_company=company)
        revenue = orders.exclude(status='cancelled').aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
        recommended_buyers = recommend_buyers_for_company(company, limit=5)
        context.update({
            'company': company,
            'product_count': products.count(),
            'active_products': products.filter(is_active=True, is_approved=True).count(),
            'pending_quotes': received_quotes.filter(status='pending').count(),
            'order_count': orders.count(),
            'total_revenue': revenue,
            'total_views': sum(p.views_count for p in products),
            'recent_quotes': received_quotes[:5],
            'recent_orders': orders[:5],
            'recommended_buyers': recommended_buyers,
            'stall': getattr(company, 'stall', None),
        })
        return render(request, 'dashboard/seller_home.html', context)

    if role_code == Role.DISTRIBUTOR:
        company = _ensure_company(user, 'distributor')
        outgoing = Partnership.objects.filter(distributor_company=company).select_related('manufacturer_company')
        manufacturers = Company.objects.filter(business_type='manufacturer', is_approved=True).exclude(pk=company.pk)[:6]
        context.update({
            'company': company,
            'partnerships': outgoing,
            'approved_partners': outgoing.filter(status='approved').count(),
            'pending_partners': outgoing.filter(status='pending').count(),
            'manufacturers': manufacturers,
            'b2d_products': Product.objects.filter(channel_b2d=True, is_approved=True, is_active=True).select_related('company')[:6],
        })
        return render(request, 'dashboard/distributor_home.html', context)

    # Buyer dashboard (default)
    sent_quotes = Quotation.objects.filter(buyer=user).select_related('product', 'seller_company')
    orders = Order.objects.filter(buyer=user).select_related('product', 'seller_company')
    reqs = Requirement.objects.filter(buyer=user)
    favs = Favourite.objects.filter(user=user).select_related('product', 'product__company')
    ai_recs, _ = score_products('', quantity=25, dest_state=user.state or 'Maharashtra', limit=4)
    context.update({
        'quote_count': sent_quotes.count(),
        'order_count': orders.count(),
        'req_count': reqs.count(),
        'fav_count': favs.count(),
        'recent_quotes': sent_quotes[:5],
        'recent_orders': orders[:5],
        'favourites': favs[:4],
        'ai_recs': ai_recs,
    })
    return render(request, 'dashboard/buyer_home.html', context)


@login_required
def company_profile(request):
    company = _ensure_company(request.user)
    form = CompanyForm(request.POST or None, request.FILES or None, instance=company)
    img_form = CompanyImageForm()
    if request.method == 'POST':
        if 'upload_gallery' in request.POST:
            img_form = CompanyImageForm(request.POST, request.FILES)
            if img_form.is_valid() and img_form.cleaned_data.get('image'):
                img = img_form.save(commit=False)
                img.company = company
                img.save()
                messages.success(request, 'Factory gallery image uploaded!')
                return redirect('dashboard:company_profile')
        elif form.is_valid():
            form.save()
            messages.success(request, 'Company profile saved.')
            return redirect('dashboard:company_profile')
    return render(request, 'dashboard/company_profile.html', {
        'company': company,
        'form': form,
        'img_form': img_form,
        'gallery': company.gallery_images.all(),
    })


@login_required
def delete_gallery_image(request, pk):
    img = get_object_or_404(CompanyImage, pk=pk, company__owner=request.user)
    img.delete()
    messages.info(request, 'Gallery image removed.')
    return redirect('dashboard:company_profile')


@login_required
def stall_editor(request):
    company = _ensure_company(request.user)
    stall = getattr(company, 'stall', None)
    initial = {'stall_number': f'UL-{company.pk:03d}'} if not stall else None
    form = ExhibitionStallForm(request.POST or None, request.FILES or None, instance=stall, initial=initial)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.company = company
        obj.save()
        messages.success(request, 'Digital Exhibition Stall updated!')
        return redirect('dashboard:stall_editor')
    return render(request, 'dashboard/stall_editor.html', {'company': company, 'stall': stall, 'form': form})


@login_required
def my_products(request):
    company = _ensure_company(request.user)
    products = company.products.select_related('industry').prefetch_related('images')
    return render(request, 'dashboard/products.html', {'company': company, 'products': products})


@login_required
def product_create(request):
    company = _ensure_company(request.user)
    form = ProductForm(
        request.POST or None,
        initial={'location_city': company.city, 'location_state': company.state},
    )
    if request.method == 'POST' and form.is_valid():
        product = form.save(commit=False)
        product.company = company
        product.is_approved = True if (company.is_approved or request.user.is_admin_role) else False
        product.save()
        files = request.FILES.getlist('images')
        for idx, f in enumerate(files):
            ProductImage.objects.create(product=product, image=f, is_primary=(idx == 0))
        messages.success(request, f'Listing "{product.name}" published successfully!')
        return redirect('dashboard:products')
    return render(request, 'dashboard/product_form.html', {'form': form, 'mode': 'Create', 'company': company})


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if product.company.owner != request.user and not request.user.is_admin_role:
        messages.error(request, 'You do not have permission to edit this listing.')
        return redirect('dashboard:products')
    form = ProductForm(request.POST or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        form.save()
        files = request.FILES.getlist('images')
        has_primary = product.images.filter(is_primary=True).exists()
        for idx, f in enumerate(files):
            ProductImage.objects.create(product=product, image=f, is_primary=(not has_primary and idx == 0))
        messages.success(request, f'Updated "{product.name}".')
        return redirect('dashboard:products')
    return render(request, 'dashboard/product_form.html', {
        'form': form,
        'mode': 'Edit',
        'product': product,
        'company': product.company,
    })


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if product.company.owner != request.user and not request.user.is_admin_role:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:products')
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.info(request, f'Deleted listing "{name}".')
    return redirect('dashboard:products')


@login_required
def requirements_view(request):
    form = RequirementForm(request.POST or None, initial={'preferred_state': request.user.state})
    if request.method == 'POST' and form.is_valid():
        req = form.save(commit=False)
        req.buyer = request.user
        req.save()
        messages.success(request, 'Purchase requirement posted! Matching suppliers will see it.')
        return redirect('dashboard:requirements')
    my_reqs = Requirement.objects.filter(buyer=request.user).select_related('industry')
    return render(request, 'dashboard/requirements.html', {'form': form, 'requirements': my_reqs})


@login_required
def quotations_view(request):
    user = request.user
    company = user.primary_company
    sent = Quotation.objects.filter(buyer=user).select_related('product', 'seller_company')
    received = Quotation.objects.filter(seller_company=company).select_related('product', 'buyer') if company else Quotation.objects.none()
    return render(request, 'dashboard/quotations.html', {
        'sent_quotes': sent,
        'received_quotes': received,
        'reply_form': QuotationReplyForm(),
    })


@login_required
def quotation_reply(request, pk):
    quote = get_object_or_404(Quotation, pk=pk)
    if quote.seller_company.owner != request.user and not request.user.is_admin_role:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:quotations')
    if request.method == 'POST':
        form = QuotationReplyForm(request.POST, instance=quote)
        if form.is_valid():
            q = form.save()
            Notification.objects.create(
                user=q.buyer,
                title=f'Quote Reply for RFQ #{q.pk}',
                message=f'{q.seller_company.name} replied with ₹{q.quoted_price or q.effective_unit_price:,.0f}/unit.',
                link='/dashboard/quotations/',
            )
            messages.success(request, f'Reply sent for RFQ #{q.pk}.')
    return redirect('dashboard:quotations')


@login_required
def quotation_accept(request, pk):
    quote = get_object_or_404(Quotation, pk=pk, buyer=request.user)
    if quote.status == 'quoted' and quote.product:
        quote.status = 'accepted'
        quote.save(update_fields=['status'])
        unit_price = quote.quoted_price or quote.effective_unit_price
        order = Order.objects.create(
            buyer=request.user,
            seller_company=quote.seller_company,
            product=quote.product,
            quotation=quote,
            channel='b2b' if quote.quantity >= quote.product.moq else 'b2c',
            quantity=quote.quantity,
            unit_price=unit_price,
            transport_cost=quote.transport_cost_estimate or Decimal('0.00'),
            total_amount=(unit_price * quote.quantity) + (quote.transport_cost_estimate or Decimal('0.00')),
            shipping_address=f'{request.user.city or "Mumbai"}, {request.user.state or "Maharashtra"}',
        )
        Notification.objects.create(
            user=quote.seller_company.owner,
            title=f'RFQ #{quote.pk} Accepted → Order {order.order_number}',
            message=f'Buyer accepted your quote for {quote.quantity} units.',
            link='/dashboard/orders/',
        )
        messages.success(request, f'Quote accepted! Order {order.order_number} created.')
        return redirect('dashboard:orders')
    messages.warning(request, 'This quotation cannot be converted to an order yet.')
    return redirect('dashboard:quotations')


@login_required
def orders_view(request):
    user = request.user
    company = user.primary_company
    buyer_orders = Order.objects.filter(buyer=user).select_related('product', 'seller_company')
    seller_orders = Order.objects.filter(seller_company=company).select_related('product', 'buyer') if company else Order.objects.none()
    return render(request, 'dashboard/orders.html', {
        'buyer_orders': buyer_orders,
        'seller_orders': seller_orders,
        'status_choices': Order.STATUS_CHOICES,
    })


@login_required
def order_update_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.seller_company.owner != request.user and not request.user.is_admin_role:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:orders')
    new_status = request.POST.get('status')
    if new_status in dict(Order.STATUS_CHOICES):
        order.status = new_status
        order.save(update_fields=['status'])
        Notification.objects.create(
            user=order.buyer,
            title=f'Order {order.order_number} Updated',
            message=f'Status is now: {order.get_status_display()}.',
            link='/dashboard/orders/',
        )
        messages.success(request, f'Order {order.order_number} marked as {order.get_status_display()}.')
    return redirect('dashboard:orders')


@login_required
def partnerships_view(request):
    company = _ensure_company(request.user, 'distributor')
    outgoing = Partnership.objects.filter(distributor_company=company).select_related('manufacturer_company')
    incoming = Partnership.objects.filter(manufacturer_company=company).select_related('distributor_company')
    return render(request, 'dashboard/partnerships.html', {
        'outgoing': outgoing,
        'incoming': incoming,
        'company': company,
    })


@login_required
def partnership_update(request, pk):
    p = get_object_or_404(Partnership, pk=pk)
    if p.manufacturer_company.owner != request.user and not request.user.is_admin_role:
        messages.error(request, 'Permission denied.')
        return redirect('dashboard:partnerships')
    status = request.POST.get('status')
    if status in ('approved', 'rejected'):
        p.status = status
        p.save(update_fields=['status'])
        Notification.objects.create(
            user=p.distributor_company.owner,
            title=f'Partnership {status.title()}',
            message=f'{p.manufacturer_company.name} {status} your {p.territory} distribution request.',
            link='/dashboard/partnerships/',
        )
        messages.success(request, f'Partnership request {status}.')
    return redirect('dashboard:partnerships')


@login_required
def favourites_view(request):
    favs = Favourite.objects.filter(user=request.user).select_related('product', 'product__company', 'product__industry')
    return render(request, 'dashboard/favourites.html', {'favourites': favs})


@login_required
def notifications_view(request):
    if request.method == 'POST':
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        messages.success(request, 'All notifications marked as read.')
        return redirect('dashboard:notifications')
    items = Notification.objects.filter(user=request.user)
    return render(request, 'dashboard/notifications.html', {'notifications': items})


@login_required
def admin_panel(request):
    if not request.user.is_admin_role:
        messages.error(request, 'Admin role required.')
        return redirect('dashboard:home')

    companies = Company.objects.all().order_by('is_approved', '-created_at')
    products = Product.objects.select_related('company', 'industry').order_by('is_approved', '-created_at')
    users = User.objects.prefetch_related('roles').order_by('-date_joined')[:25]
    industries = Industry.objects.annotate(product_count=Count('products'))
    orders = Order.objects.select_related('buyer', 'seller_company', 'product')[:15]
    gmv = Order.objects.exclude(status='cancelled').aggregate(total=Sum('total_amount'))['total'] or Decimal('0')

    return render(request, 'dashboard/admin_panel.html', {
        'companies': companies,
        'products': products,
        'users': users,
        'industries': industries,
        'orders': orders,
        'stats': {
            'users': User.objects.count(),
            'companies': companies.count(),
            'pending_companies': companies.filter(is_approved=False).count(),
            'products': products.count(),
            'pending_products': products.filter(is_approved=False).count(),
            'orders': Order.objects.count(),
            'quotes': Quotation.objects.count(),
            'gmv': gmv,
        },
    })


@login_required
def admin_toggle_company(request, pk):
    if not request.user.is_admin_role:
        return redirect('dashboard:home')
    company = get_object_or_404(Company, pk=pk)
    action = request.POST.get('action')
    if action == 'approve':
        company.is_approved = True
        company.is_verified = True
        company.save(update_fields=['is_approved', 'is_verified'])
        messages.success(request, f'Approved & verified {company.name}.')
    elif action == 'suspend':
        company.is_approved = False
        company.save(update_fields=['is_approved'])
        messages.warning(request, f'Suspended {company.name}.')
    return redirect('dashboard:admin_panel')


@login_required
def admin_toggle_product(request, pk):
    if not request.user.is_admin_role:
        return redirect('dashboard:home')
    product = get_object_or_404(Product, pk=pk)
    action = request.POST.get('action')
    if action == 'approve':
        product.is_approved = True
        product.save(update_fields=['is_approved'])
        messages.success(request, f'Approved "{product.name}".')
    elif action == 'reject':
        product.is_approved = False
        product.save(update_fields=['is_approved'])
        messages.warning(request, f'Unpublished "{product.name}".')
    elif action == 'feature':
        product.is_featured = not product.is_featured
        product.save(update_fields=['is_featured'])
        messages.info(request, f'Toggled featured flag for "{product.name}".')
    return redirect('dashboard:admin_panel')
