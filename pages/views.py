from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from clinic.models import Review, Service

from .forms import ContactMessageForm
from .models import PublicInteraction


def _record_public_interaction(request, event_type):
    if not request.session.session_key:
        request.session.create()
    PublicInteraction.objects.create(
        event_type=event_type,
        path=request.path,
        session_key=request.session.session_key or '',
    )


def home(request):
    _record_public_interaction(request, PublicInteraction.EventType.PAGE_VIEW)
    reviews = list(
        Review.objects.filter(is_public=True)
        .select_related('patient')[:3]
    )
    return render(request, 'pages/home.html', {
        'services': Service.objects.filter(is_active=True)[:6],
        'reviews': reviews,
        'review_column_class': 'col-md-4' if len(reviews) == 3 else 'col-md-6',
    })


def about(request):
    return render(request, 'pages/about.html')


def services(request):
    _record_public_interaction(request, PublicInteraction.EventType.PAGE_VIEW)
    services_list = list(Service.objects.filter(is_active=True))
    categories = {}
    for service in services_list:
        service_name = service.name.casefold()
        if 'consult' in service_name:
            category = 'Consultations'
        elif any(term in service_name for term in ('brace', 'whiten', 'cosmetic')):
            category = 'Cosmetic'
        elif 'extract' in service_name or 'surgery' in service_name:
            category = 'Surgery'
        elif any(term in service_name for term in ('clean', 'scal', 'prevent')):
            category = 'Preventive'
        else:
            category = 'Restorative'
        service.display_category = category
        categories[category] = None
    category_order = ('Consultations', 'Preventive', 'Restorative', 'Cosmetic', 'Surgery')
    return render(request, 'pages/services.html', {
        'services': services_list,
        'service_categories': [
            category for category in category_order if category in categories
        ],
    })


def contact(request):
    _record_public_interaction(request, PublicInteraction.EventType.PAGE_VIEW)
    if request.method == 'POST':
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('pages:contact_sent')
    else:
        form = ContactMessageForm()
    return render(request, 'pages/contact.html', {'form': form})


def contact_sent(request):
    return render(request, 'pages/contact.html', {
        'form': ContactMessageForm(),
        'sent': True,
    })


@require_POST
def public_interaction(request):
    event_type = request.POST.get('event_type')
    allowed_types = {
        PublicInteraction.EventType.FAQ_OPEN,
        PublicInteraction.EventType.CTA_CLICK,
        PublicInteraction.EventType.CHATBOT_OPEN,
    }
    if event_type not in allowed_types:
        return JsonResponse({'ok': False}, status=400)
    _record_public_interaction(request, event_type)
    return JsonResponse({'ok': True})
