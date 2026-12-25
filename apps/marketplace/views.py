from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import INDIAN_STATES, Company
from apps.ai_engine.services import estimate_transport_cost, score_products

from .forms import OrderCreateForm, PartnershipForm, QuotationRequestForm
from .models import (
    ExhibitionStall,
    Favourite,
    Industry,
    Notification,
    Order,
    Partnership,
    Product,
    Quotation,
    Requirement,
)


def landing(request):
    industries = Industry.objects.annotate(product_count=Count('products', filter=Q(products__is_approved=True, products__is_active=True)))
    featured_products = (
        Product.objects.filter(is_approved=True, is_active=True)
        .select_related('company', 'industry')
        .prefetch_related('images')[:8]
    )
    featured_stalls = (
        ExhibitionStall.objects.filter(company__is_approved=True)
        .select_related('company')
        .order_by('-is_featured', '-views_count')[:6]
    )
    stats = {
        'manufacturers': Company.objects.filter(is_approved=True).count(),
        'products': Product.objects.filter(is_approved=True, is_active=True).count(),
        'industries': industries.count(),
        'stalls': ExhibitionStall.objects.count(),
    }
    ai_preview, _ = score_products('CNC motor valve', quantity=25, limit=3)
    context = {
        'industries': industries,
        'featured_products': featured_products,
        'featured_stalls': featured_stalls,
        'stats': stats,
        'ai_preview': ai_preview,
        'states': [s[0] for s in INDIAN_STATES],
    }
    return render(request, 'marketplace/landing.html', context)


def product_list(request):
    qs = (
        Product.objects.filter(is_approved=True, is_active=True)
        .select_related('company', 'industry')
        .prefetch_related('images')
    )
    q = request.GET.get('q', '').strip()
    industry_slug = request.GET.get('industry', '').strip()
    channel = request.GET.get('channel', '').strip()
    listing_type = request.GET.get('type', '').strip()
    state = request.GET.get('state', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    sort = request.GET.get('sort', 'featured').strip()

    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(short_description__icontains=q)
            | Q(description__icontains=q)
            | Q(specifications__icontains=q)
            | Q(company__name__icontains=q)
            | Q(location_city__icontains=q)
        )
    if industry_slug:
        qs = qs.filter(industry__slug=industry_slug)
    if channel == 'b2b':
        qs = qs.filter(channel_b2b=True)
    elif channel == 'b2c':
        qs = qs.filter(channel_b2c=True)
    elif channel == 'b2d':
        qs = qs.filter(channel_b2d=True)
    if listing_type in ('product', 'service'):
        qs = qs.filter(listing_type=listing_type)
    if state:
        qs = qs.filter(location_state=state)
    if min_price:
        try:
            qs = qs.filter(bulk_price__gte=Decimal(min_price))
        except Exception:
            pass
    if max_price:
        try:
            qs = qs.filter(bulk_price__lte=Decimal(max_price))
        except Exception:
            pass

    if sort == 'price_asc':
        qs = qs.order_by('bulk_price')
    elif sort == 'price_desc':
        qs = qs.order_by('-bulk_price')
    elif sort == 'lead_time':
        qs = qs.order_by('lead_time_days')
    elif sort == 'reliability':
        qs = qs.order_by('-company__reliability_score')
    else:
        qs = qs.order_by('-is_featured', '-created_at')

    fav_ids = set()
    if request.user.is_authenticated:
        fav_ids = set(Favourite.objects.filter(user=request.user).values_list('product_id', flat=True))

    context = {
        'products': qs,
        'industries': Industry.objects.all(),
        'states': [s[0] for s in INDIAN_STATES],
        'fav_ids': fav_ids,
        'filters': {
            'q': q,
            'industry': industry_slug,
            'channel': channel,
            'type': listing_type,
            'state': state,
            'min_price': min_price,
            'max_price': max_price,
            'sort': sort,
        },
    }
    return render(request, 'marketplace/product_list.html', context)


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related('company', 'industry').prefetch_related('images', 'company__gallery_images'),
        slug=slug,
    )
    if not product.is_approved and (not request.user.is_authenticated or (request.user != product.company.owner and not request.user.is_admin_role)):
        messages.error(request, 'This listing is awaiting admin approval.')
        return redirect('marketplace:product_list')

    product.views_count += 1
    product.save(update_fields=['views_count'])

    is_favourite = False
    if request.user.is_authenticated:
        is_favourite = Favourite.objects.filter(user=request.user, product=product).exists()

    dest_state = request.GET.get('dest_state') or (request.user.state if request.user.is_authenticated else '') or 'Maharashtra'
    calc_qty = max(1, int(request.GET.get('calc_qty', product.moq or 10) if request.GET.get('calc_qty', '').isdigit() else (product.moq or 10)))
    transport_cost, distance_km = estimate_transport_cost(product.location_state, dest_state, product.weight_kg, calc_qty)
    calc_unit = product.bulk_price if calc_qty >= product.moq else product.retail_price
    calc_total = calc_unit * calc_qty + transport_cost

    related = (
        Product.objects.filter(industry=product.industry, is_approved=True, is_active=True)
        .exclude(pk=product.pk)
        .select_related('company')[:4]
    )

    rfq_form = QuotationRequestForm(initial={'quantity': product.moq, 'requested_price': product.bulk_price})
    order_form = OrderCreateForm(initial={'channel': 'b2c', 'quantity': 1, 'shipping_address': f'{request.user.city}, {request.user.state}' if request.user.is_authenticated and request.user.city else ''})
    partnership_form = PartnershipForm()

    context = {
        'product': product,
        'is_favourite': is_favourite,
        'related_products': related,
        'rfq_form': rfq_form,
        'order_form': order_form,
        'partnership_form': partnership_form,
        'states': [s[0] for s in INDIAN_STATES],
        'dest_state': dest_state,
        'calc_qty': calc_qty,
        'calc_unit': calc_unit,
        'transport_cost': transport_cost,
        'distance_km': distance_km,
        'calc_total': calc_total,
    }
    return render(request, 'marketplace/product_detail.html', context)


def stall_list(request):
    stalls = (
        ExhibitionStall.objects.filter(company__is_approved=True)
        .select_related('company')
        .prefetch_related('company__products')
        .order_by('-is_featured', 'stall_number')
    )
    q = request.GET.get('q', '').strip()
    state = request.GET.get('state', '').strip()
    if q:
        stalls = stalls.filter(Q(company__name__icontains=q) | Q(pavilion__icontains=q) | Q(tagline__icontains=q))
    if state:
        stalls = stalls.filter(company__state=state)
    return render(request, 'marketplace/stall_list.html', {
        'stalls': stalls,
        'states': [s[0] for s in INDIAN_STATES],
        'q': q,
        'state': state,
    })


def stall_detail(request, slug):
    company = get_object_or_404(Company.objects.prefetch_related('gallery_images'), slug=slug)
    stall = getattr(company, 'stall', None)
    if stall:
        stall.views_count += 1
        stall.save(update_fields=['views_count'])
    products = company.products.filter(is_approved=True, is_active=True).prefetch_related('images')
    partnership_form = PartnershipForm()
    return render(request, 'marketplace/stall_detail.html', {
        'company': company,
        'stall': stall,
        'products': products,
        'partnership_form': partnership_form,
    })


def compare_suppliers(request):
    ids = [i for i in request.GET.getlist('p') if i.isdigit()]
    products = Product.objects.filter(is_approved=True, is_active=True).select_related('company', 'industry')
    if ids:
        selected = list(products.filter(pk__in=ids))
    else:
        selected = list(products[:3])
    all_products = list(products[:20])
    return render(request, 'marketplace/compare.html', {
        'selected_products': selected,
        'all_products': all_products,
        'selected_ids': [p.pk for p in selected],
    })


def requirement_list(request):
    reqs = Requirement.objects.filter(status__in=['open', 'quoted']).select_related('buyer', 'industry')
    industry_slug = request.GET.get('industry', '').strip()
    if industry_slug:
        reqs = reqs.filter(industry__slug=industry_slug)
    return render(request, 'marketplace/requirements.html', {
        'requirements': reqs,
        'industries': Industry.objects.all(),
        'industry_slug': industry_slug,
    })


@login_required
def toggle_favourite(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    fav, created = Favourite.objects.get_or_create(user=request.user, product=product)
    if not created:
        fav.delete()
        messages.info(request, f'Removed {product.name} from favourites.')
    else:
        messages.success(request, f'Saved {product.name} to favourites.')
    return redirect(request.META.get('HTTP_REFERER') or 'marketplace:product_detail', slug=product.slug)


@login_required
def request_quotation(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if request.method == 'POST':
        form = QuotationRequestForm(request.POST)
        if form.is_valid():
            q = form.save(commit=False)
            q.product = product
            q.buyer = request.user
            q.seller_company = product.company
            transport, _ = estimate_transport_cost(
                product.location_state, request.user.state or product.location_state, product.weight_kg, q.quantity
            )
            q.transport_cost_estimate = transport
            q.save()
            Notification.objects.create(
                user=product.company.owner,
                title=f'New RFQ for {product.name}',
                message=f'{request.user.get_full_name() or request.user.username} requested a quote for {q.quantity} {product.unit}.',
                link='/dashboard/quotations/',
            )
            messages.success(request, f'Quotation request #{q.pk} sent to {product.company.name}!')
        else:
            messages.error(request, 'Please check the quotation fields and try again.')
    return redirect('marketplace:product_detail', slug=product.slug)


@login_required
def place_order(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.buyer = request.user
            order.seller_company = product.company
            order.product = product
            if order.channel == 'b2b' and order.quantity < product.moq:
                order.quantity = product.moq
            order.unit_price = product.bulk_price if order.channel == 'b2b' else product.retail_price
            transport, _ = estimate_transport_cost(
                product.location_state, request.user.state or product.location_state, product.weight_kg, order.quantity
            )
            order.transport_cost = transport
            order.save()
            if product.stock_quantity >= order.quantity:
                product.stock_quantity -= order.quantity
                product.save(update_fields=['stock_quantity'])
            Notification.objects.create(
                user=product.company.owner,
                title=f'New {order.channel.upper()} Order {order.order_number}',
                message=f'Ordered {order.quantity} {product.unit} of {product.name} (₹{order.total_amount:,.0f}).',
                link='/dashboard/orders/',
            )
            messages.success(request, f'Order {order.order_number} placed successfully (Total: ₹{order.total_amount:,.0f}).')
            return redirect('dashboard:orders')
    messages.error(request, 'Could not place order. Please review your address and quantity.')
    return redirect('marketplace:product_detail', slug=product.slug)


@login_required
def request_partnership(request, company_id):
    manufacturer = get_object_or_404(Company, pk=company_id)
    dist_company = request.user.primary_company
    if not dist_company:
        dist_company = Company.objects.create(
            owner=request.user,
            name=f'{request.user.get_full_name() or request.user.username} Distribution',
            business_type='distributor',
            city=request.user.city or 'Mumbai',
            state=request.user.state or 'Maharashtra',
            is_approved=True,
        )
    if request.method == 'POST':
        form = PartnershipForm(request.POST)
        if form.is_valid():
            territory = form.cleaned_data['territory']
            if Partnership.objects.filter(distributor_company=dist_company, manufacturer_company=manufacturer, territory=territory).exists():
                messages.warning(request, 'You already have a partnership request for this territory.')
            else:
                p = form.save(commit=False)
                p.distributor_company = dist_company
                p.manufacturer_company = manufacturer
                p.save()
                Notification.objects.create(
                    user=manufacturer.owner,
                    title=f'New B2D Partnership Request',
                    message=f'{dist_company.name} requested distribution rights for {territory}.',
                    link='/dashboard/partnerships/',
                )
                messages.success(request, f'Partnership request sent to {manufacturer.name}!')
    return redirect('marketplace:stall_detail', slug=manufacturer.slug)
