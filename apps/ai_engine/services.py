"""Explainable AI supplier & buyer matching engine for UdyogLink.

Uses ONLY real database records — never invents prices, stock, or supplier metrics.
"""
import re
from decimal import Decimal

from django.db.models import Q

from apps.marketplace.models import Product, Requirement

# Approximate road-freight distance tiers between Indian industrial state hubs (km)
STATE_ZONES = {
    'Maharashtra': 'west',
    'Gujarat': 'west',
    'Rajasthan': 'west',
    'Madhya Pradesh': 'central',
    'Delhi NCR': 'north',
    'Haryana': 'north',
    'Punjab': 'north',
    'Uttar Pradesh': 'north',
    'Karnataka': 'south',
    'Tamil Nadu': 'south',
    'Telangana': 'south',
    'Andhra Pradesh': 'south',
    'Kerala': 'south',
    'West Bengal': 'east',
    'Odisha': 'east',
}

ZONE_DISTANCE_KM = {
    ('west', 'west'): 320,
    ('north', 'north'): 280,
    ('south', 'south'): 350,
    ('east', 'east'): 300,
    ('central', 'central'): 250,
    ('west', 'central'): 650,
    ('west', 'north'): 1150,
    ('west', 'south'): 920,
    ('west', 'east'): 1750,
    ('north', 'central'): 700,
    ('north', 'south'): 1850,
    ('north', 'east'): 1350,
    ('south', 'central'): 980,
    ('south', 'east'): 1450,
    ('central', 'east'): 920,
}

STOP_WORDS = {
    'find', 'me', 'best', 'need', 'want', 'for', 'with', 'under', 'below', 'from',
    'in', 'at', 'of', 'the', 'a', 'an', 'and', 'or', 'to', 'buy', 'supplier',
    'suppliers', 'manufacturer', 'manufacturers', 'industrial', 'units', 'unit',
    'pcs', 'pieces', 'qty', 'quantity', 'price', 'rs', 'inr', 'cheap', 'top',
}


def estimate_transport_cost(origin_state, dest_state, weight_kg, quantity):
    """Estimate road freight cost in INR from real weight, quantity, and Indian state zone."""
    if not dest_state:
        distance_km = 550
    elif origin_state == dest_state:
        distance_km = 140
    else:
        z1 = STATE_ZONES.get(origin_state, 'central')
        z2 = STATE_ZONES.get(dest_state, 'central')
        distance_km = ZONE_DISTANCE_KM.get((z1, z2)) or ZONE_DISTANCE_KM.get((z2, z1)) or 1000

    total_weight_kg = max(float(weight_kg or 5) * int(quantity or 1), 10.0)
    # ₹0.012 per kg-km for bulk surface freight (₹12 per ton-km), minimum ₹650 dispatch
    rate_per_kg_km = 0.012
    raw = total_weight_kg * distance_km * rate_per_kg_km
    # Slight FTL economy of scale for shipments over 1000 kg
    if total_weight_kg > 1000:
        raw *= 0.72
    cost = max(round(raw, -1), 650.0)
    return Decimal(str(cost)), distance_km


def parse_natural_language_query(query_text):
    """Extract structured intent (keywords, quantity, max_price, state) from NL query."""
    text = (query_text or '').strip()
    lower = text.lower()

    qty = None
    m_qty = re.search(r'(\d{1,6})\s*(?:units?|pcs?|pieces?|nos?|sets?|motors?|valves?|machines?)', lower)
    if m_qty:
        qty = int(m_qty.group(1))

    max_price = None
    m_price = re.search(r'(?:under|below|max|less than|<=?)\s*(?:rs\.?|₹|inr)?\s*(\d[\d,]*)', lower)
    if m_price:
        max_price = Decimal(m_price.group(1).replace(',', ''))

    state = ''
    for st in STATE_ZONES.keys():
        if st.lower() in lower:
            state = st
            break

    # Tokenize meaningful keywords
    tokens = [
        t for t in re.findall(r'[a-zA-Z0-9]+', lower)
        if len(t) > 1 and t not in STOP_WORDS and not t.isdigit()
    ]
    return {
        'raw': text,
        'tokens': tokens,
        'quantity': qty,
        'max_price': max_price,
        'state': state,
    }


def score_products(query_text='', quantity=25, dest_state='', industry_id=None, max_price=None, limit=8):
    """Score & rank actual approved products with explainable cost/reliability breakdown."""
    parsed = parse_natural_language_query(query_text)
    effective_qty = int(quantity or parsed['quantity'] or 25)
    effective_state = dest_state or parsed['state'] or ''
    effective_max_price = max_price if max_price is not None else parsed['max_price']
    tokens = parsed['tokens']

    qs = Product.objects.filter(is_approved=True, is_active=True).select_related('company', 'industry').prefetch_related('images')
    if industry_id:
        qs = qs.filter(industry_id=industry_id)

    products = list(qs)
    if not products:
        return [], parsed

    # Pre-filter by token relevance if query provided, else score all
    if tokens:
        matched = []
        for p in products:
            hay = f'{p.name} {p.short_description} {p.description} {p.specifications} {p.industry.name} {p.company.name} {p.location_city} {p.location_state}'.lower()
            hits = sum(1 for t in tokens if t in hay)
            if hits > 0:
                matched.append((p, hits))
        if matched:
            products = [p for p, _ in matched]
            hit_map = {p.pk: h for p, h in matched}
        else:
            hit_map = {p.pk: 0 for p in products}
    else:
        hit_map = {p.pk: 0 for p in products}

    if effective_max_price:
        filtered = [
            p for p in products
            if (p.bulk_price if effective_qty >= p.moq else p.retail_price) <= effective_max_price
        ]
        if filtered:
            products = filtered

    # Compute peer price benchmark from actual DB results for savings calculation
    unit_prices = [
        float(p.bulk_price if effective_qty >= p.moq else p.retail_price)
        for p in products
    ]
    max_peer_unit = max(unit_prices) if unit_prices else 0
    min_peer_unit = min(unit_prices) if unit_prices else 0
    max_lead = max((p.lead_time_days for p in products), default=14) or 14

    results = []
    for p in products:
        is_bulk = effective_qty >= p.moq
        unit_price = p.bulk_price if is_bulk else p.retail_price
        transport_cost, distance_km = estimate_transport_cost(
            p.location_state, effective_state, p.weight_kg, effective_qty
        )
        subtotal = unit_price * effective_qty
        total_landed = subtotal + transport_cost
        benchmark_total = Decimal(str(round(max_peer_unit, 2))) * effective_qty + transport_cost
        potential_savings = max(benchmark_total - total_landed, Decimal('0.00'))

        # 1. Spec/token match (30 pts)
        if tokens:
            spec_score = (hit_map.get(p.pk, 0) / len(tokens)) * 30.0
        else:
            spec_score = 22.0

        # 2. Price competitiveness (20 pts)
        if max_peer_unit > min_peer_unit:
            price_ratio = (max_peer_unit - float(unit_price)) / (max_peer_unit - min_peer_unit)
            price_score = 6.0 + price_ratio * 14.0
        else:
            price_score = 16.0

        # 3. Location / transport (15 pts)
        if effective_state and p.location_state == effective_state:
            loc_score = 15.0
        elif distance_km <= 400:
            loc_score = 12.5
        elif distance_km <= 1000:
            loc_score = 9.0
        else:
            loc_score = 5.5

        # 4. Availability & MOQ fit (15 pts)
        if p.stock_quantity >= effective_qty and is_bulk:
            avail_score = 15.0
        elif p.stock_quantity >= effective_qty:
            avail_score = 12.0
        elif p.stock_quantity > 0:
            avail_score = 8.0
        else:
            avail_score = 3.0

        # 5. Delivery lead time (10 pts)
        lead_score = max(2.0, 10.0 * (1.0 - (p.lead_time_days / (max_lead * 1.3))))

        # 6. Supplier reliability & verification (10 pts)
        rel_score = (float(p.company.reliability_score) / 100.0) * 7.5 + (2.5 if p.company.is_verified else 0.0)

        total_score = round(min(spec_score + price_score + loc_score + avail_score + lead_score + rel_score, 99.0), 1)

        reasons = []
        if tokens and hit_map.get(p.pk, 0) > 0:
            reasons.append(f'Matches {hit_map[p.pk]}/{len(tokens)} specification keywords')
        if is_bulk:
            reasons.append(f'Qualifies for B2B bulk pricing (₹{p.bulk_price:,.0f}/{p.unit} vs ₹{p.retail_price:,.0f} retail)')
        else:
            reasons.append(f'Below MOQ ({p.moq}); quoted at retail rate (order {p.moq}+ for {p.bulk_discount_pct}% bulk discount)')
        if effective_state and p.location_state == effective_state:
            reasons.append(f'Same-state supplier in {p.location_city}, {p.location_state} (~{distance_km} km)')
        else:
            reasons.append(f'Estimated road freight ~{distance_km} km from {p.location_state} (₹{transport_cost:,.0f})')
        reasons.append(f'Stock: {p.stock_quantity} {p.unit} • Dispatch in {p.lead_time_days} days • Reliability {p.company.reliability_score}%')

        results.append({
            'product': p,
            'score': total_score,
            'unit_price': unit_price,
            'is_bulk': is_bulk,
            'quantity': effective_qty,
            'subtotal': subtotal,
            'transport_cost': transport_cost,
            'distance_km': distance_km,
            'total_landed': total_landed,
            'potential_savings': potential_savings,
            'breakdown': {
                'spec': round(spec_score, 1),
                'price': round(price_score, 1),
                'location': round(loc_score, 1),
                'availability': round(avail_score, 1),
                'delivery': round(lead_score, 1),
                'reliability': round(rel_score, 1),
            },
            'reasons': reasons,
            'explanation': ' • '.join(reasons),
        })

    results.sort(key=lambda r: r['score'], reverse=True)
    return results[:limit], parsed


def recommend_buyers_for_company(company, limit=6):
    """Recommend open purchase requirements relevant to a seller company's industries."""
    industry_ids = list(company.products.values_list('industry_id', flat=True).distinct())
    qs = Requirement.objects.filter(status__in=['open', 'quoted']).select_related('buyer', 'industry')
    if industry_ids:
        qs = qs.filter(Q(industry_id__in=industry_ids) | Q(preferred_state=company.state))
    reqs = []
    for r in qs[:limit]:
        match_reasons = []
        score = 62
        if r.industry_id in industry_ids:
            score += 24
            match_reasons.append(f'Matches your {r.industry.name} catalog')
        if r.preferred_state and r.preferred_state == company.state:
            score += 11
            match_reasons.append(f'Buyer prefers {company.state} suppliers')
        if not match_reasons:
            match_reasons.append('Open industrial requirement')
        reqs.append({
            'requirement': r,
            'score': min(score, 98),
            'reason': ' • '.join(match_reasons),
        })
    reqs.sort(key=lambda x: x['score'], reverse=True)
    return reqs


def assistant_answer(prompt_text, dest_state=''):
    """Rule-based grounded AI assistant answering strictly from live DB records."""
    results, parsed = score_products(prompt_text, quantity=parsed_qty_or_default(prompt_text), dest_state=dest_state, limit=4)
    if not results:
        return {
            'summary': 'No approved listings currently match your exact query. Try broader industrial keywords like "CNC", "motor", "valve", "solar", or "packaging".',
            'results': [],
            'parsed': parsed,
        }
    top = results[0]
    summary = (
        f"Based on {len(results)} live verified listings, the top match is "
        f"{top['product'].name} from {top['product'].company.name} ({top['product'].location_city}, {top['product'].location_state}) "
        f"with a {top['score']}% fit score. For {top['quantity']} {top['product'].unit}, "
        f"unit price is ₹{top['unit_price']:,.0f} and estimated landed cost including freight is ₹{top['total_landed']:,.0f}."
    )
    if top['potential_savings'] > 0:
        summary += f" Choosing this option saves approximately ₹{top['potential_savings']:,.0f} compared to the highest-priced peer listing in the database."
    return {
        'summary': summary,
        'results': results,
        'parsed': parsed,
    }


def parsed_qty_or_default(text):
    p = parse_natural_language_query(text)
    return p['quantity'] or 25
