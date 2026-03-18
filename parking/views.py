from django.shortcuts import render, redirect
from .models import Category, Vehicle
from .forms import CategoryForm, VehicleForm
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import date
from django.db.models import Q
from django.db.models import Count
import json
from django.db.models import Sum,Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
import math
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import get_template
from xhtml2pdf import pisa
from io import BytesIO
from django.core.mail import EmailMessage
@login_required
def dashboard(request):

    total = Vehicle.objects.count()
    parked = Vehicle.objects.filter(status=True).count()
    exited = Vehicle.objects.filter(status=False).count()

    # 📊 Category chart
    category_data = Category.objects.annotate(total=Count('vehicle'))
    category_names = [c.name for c in category_data]
    category_counts = [c.total for c in category_data]

    # 💰 Revenue per category
    revenue_data = Category.objects.annotate(
        revenue=Sum('vehicle__total_amount')
    )

    revenue_labels = [r.name for r in revenue_data]
    revenue_values = [r.revenue or 0 for r in revenue_data]

    # 💰 Total revenue
    total_revenue = Vehicle.objects.aggregate(
        total=Sum('total_amount')
    )['total'] or 0

    context = {
        'total': total,
        'parked': parked,
        'exited': exited,

        'category_names': json.dumps(category_names),
        'category_counts': json.dumps(category_counts),

        'revenue_labels': json.dumps(revenue_labels),
        'revenue_values': json.dumps(revenue_values),
        'total_revenue': total_revenue,
    }

    return render(request, 'dashboard.html', context)

@login_required
def dashboard_data(request):

    total = Vehicle.objects.count()
    parked = Vehicle.objects.filter(status=True).count()
    exited = Vehicle.objects.filter(status=False).count()

    # Category
    category_data = Category.objects.annotate(total=Count('vehicle'))
    category_names = [c.name for c in category_data]
    category_counts = [c.total for c in category_data]

    # Revenue
    revenue_data = Category.objects.annotate(
        revenue=Sum('vehicle__total_amount')
    )
    revenue_values = [r.revenue or 0 for r in revenue_data]

    total_revenue = Vehicle.objects.aggregate(
        total=Sum('total_amount')
    )['total'] or 0

    return JsonResponse({
        'total': total,
        'parked': parked,
        'exited': exited,
        'category_names': category_names,
        'category_counts': category_counts,
        'revenue_values': revenue_values,
        'total_revenue': total_revenue
    })
@login_required
def category_view(request):
    if request.method == "POST":
        name = request.POST.get('name')
        charge = request.POST.get('charge')

        Category.objects.create(name=name, charge=charge)
        return redirect('category')

    categories = Category.objects.all()
    return render(request, 'category.html', {'categories': categories})


@login_required
def vehicle_entry(request):
    categories = Category.objects.all()

    if request.method == "POST":
        number = request.POST.get('number')
        category_id = request.POST.get('category')
        email = request.POST.get('email')

        category = Category.objects.get(id=category_id)

        Vehicle.objects.create(
            number=number,
            category=category,
            email=email
        )

        return redirect('vehicle_list')

    return render(request, 'vehicle_entry.html', {'categories': categories})


@login_required
def vehicle_list(request):
    vehicles = Vehicle.objects.all()
    categories = Category.objects.all()

    search = request.GET.get('q')
    category = request.GET.get('category')
    status = request.GET.get('status')

    # 🔍 Search by vehicle number
    if search:
        vehicles = vehicles.filter(number__icontains=search)

    # 🎯 Filter by category
    if category:
        vehicles = vehicles.filter(category_id=category)

    # 🚗 Filter by status
    if status == 'parked':
        vehicles = vehicles.filter(status=True)
    elif status == 'exited':
        vehicles = vehicles.filter(status=False)

    return render(request, 'vehicle_list.html', {
        'vehicles': vehicles,
        'categories': categories
    })


def vehicle_exit(request, id):
    vehicle = Vehicle.objects.get(id=id)

    now = timezone.now()
    duration = now - vehicle.entry_time

    # 🔥 Convert to hours (FLOAT)
    hours_float = duration.total_seconds() / 3600

    # 🔥 ALWAYS ROUND UP
    hours = math.ceil(hours_float)

    charge_per_hour = vehicle.category.charge
    total_amount = hours * charge_per_hour

    if request.method == "POST":
        vehicle.exit_time = now
        vehicle.status = False
        vehicle.total_amount = total_amount
        vehicle.save()
         # 📄 Generate PDF
        pdf = generate_pdf(vehicle, hours)

        # 📧 Send Email with PDF
        email = EmailMessage(
            subject="Parking Invoice",
            body="Please find attached your invoice.",
            from_email=settings.EMAIL_HOST_USER,
            to=[request.user.email],
        )

        email.attach(
            f'invoice_{vehicle.id}.pdf',
            pdf,
            'application/pdf'
        )

        email.send()

        return redirect('invoice', id=vehicle.id)

    return render(request, 'vehicle_exit.html', {
        'vehicle': vehicle,
        'duration': duration,
        'hours': hours,
        'total_amount': total_amount,
        'charge_per_hour': charge_per_hour
    })

@login_required
def reports(request):
    vehicles = Vehicle.objects.all()

    from_date = request.GET.get('from')
    to_date = request.GET.get('to')

    if from_date and to_date:
        vehicles = vehicles.filter(entry_time__date__range=[from_date, to_date])

    return render(request, 'reports.html', {'vehicles': vehicles})


@login_required
def edit_category(request, id):
    category = get_object_or_404(Category, id=id)

    if request.method == "POST":
        category.name = request.POST.get('name')
        category.charge = request.POST.get('charge')
        category.save()

        return redirect('category')

    return render(request, 'edit_category.html', {'category': category})

@login_required
def delete_category(request, id):
    category = get_object_or_404(Category, id=id)
    category.delete()
    return redirect('category')


@login_required
def invoice(request, id):

    vehicle = get_object_or_404(Vehicle, id=id)

    duration = vehicle.exit_time - vehicle.entry_time
    hours = math.ceil(duration.total_seconds() / 3600)

    return render(request, 'invoice_pdf.html', {
        'vehicle': vehicle,
        'duration': duration,
        'hours': hours
    })



def generate_pdf(vehicle, hours):
    template = get_template('invoice_pdf.html')

    html = template.render({
        'vehicle': vehicle,
        'hours': hours
    })

    result = BytesIO()
    pisa.CreatePDF(html, dest=result)

    return result.getvalue()