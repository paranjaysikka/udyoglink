from django.http import JsonResponse
from django.shortcuts import render

from apps.accounts.models import INDIAN_STATES
from apps.marketplace.models import Industry

from .models import RecommendationLog
from .services import assistant_answer, score_products


def finder(request):
    query = request.GET.get('q', '').strip()
    qty_raw = request.GET.get('qty', '25').strip()
    dest_state = request.GET.get('state', '').strip()
    industry_id = request.GET.get('industry', '').strip()
    max_price_raw = request.GET.get('max_price', '').strip()

    try:
        quantity = max(1, int(qty_raw))
    except ValueError:
        quantity = 25

    max_price = None
    if max_price_raw:
        try:
            max_price = float(max_price_raw)
        except ValueError:
            max_price = None

    if not dest_state and request.user.is_authenticated and request.user.state:
        dest_state = request.user.state

    results, parsed = score_products(
        query_text=query,
        quantity=quantity,
        dest_state=dest_state,
        industry_id=industry_id or None,
        max_price=max_price,
        limit=10,
    )

    if query and results and request.user.is_authenticated:
        top = results[0]
        RecommendationLog.objects.create(
            user=request.user,
            query=query[:255],
            recommended_product=top['product'],
            score=top['score'],
            quantity=top['quantity'],
            total_cost_estimate=top['total_landed'],
            potential_savings=top['potential_savings'],
            explanation=top['explanation'],
        )

    context = {
        'query': query,
        'quantity': quantity,
        'dest_state': dest_state,
        'industry_id': industry_id,
        'max_price': max_price_raw,
        'results': results,
        'parsed': parsed,
        'states': [s[0] for s in INDIAN_STATES],
        'industries': Industry.objects.all(),
        'recent_logs': RecommendationLog.objects.filter(user=request.user)[:5] if request.user.is_authenticated else [],
    }
    return render(request, 'ai_engine/finder.html', context)


def assistant_api(request):
    q = request.GET.get('q', '').strip()
    state = request.GET.get('state', '').strip()
    data = assistant_answer(q, dest_state=state)
    payload = {
        'summary': data['summary'],
        'results': [
            {
                'name': r['product'].name,
                'slug': r['product'].slug,
                'company': r['product'].company.name,
                'location': f"{r['product'].location_city}, {r['product'].location_state}",
                'score': r['score'],
                'unit_price': float(r['unit_price']),
                'total_landed': float(r['total_landed']),
                'savings': float(r['potential_savings']),
                'lead_time_days': r['product'].lead_time_days,
                'explanation': r['explanation'],
            }
            for r in data['results']
        ],
    }
    return JsonResponse(payload)
