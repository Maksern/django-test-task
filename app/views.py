from datetime import timedelta, datetime

from django.contrib import messages
from django.core import serializers
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt
from db.models import *


def index(request):
    return render(request, "index.html")


@csrf_exempt
def booking(request):
    if request.method == "GET":
        if request.GET.get("date") is not None:
            str_target_datetime = request.GET.get("date")
            target_datetime = parse_datetime(str_target_datetime)
            lt_datetime = target_datetime + timedelta(hours=2)
            gt_datetime = target_datetime - timedelta(hours=2)

            booked_tables = (Booking.objects.filter(date__lt=lt_datetime, date__gt=gt_datetime)
                             .values_list("table", flat=True))
            tables = Table.objects.all().exclude(id__in=booked_tables)
            return render(request, "booking.html", {'tables': tables, 'selected_date': str_target_datetime})
        return render(request, "booking.html")

    if request.method == "POST":
        client_name = request.POST.get("client_name")
        client_phone = request.POST.get("client_phone")
        str_date = request.POST.get("date")
        date = parse_datetime(str_date)
        table = request.POST.get("table_id")
        action = request.POST.get("action")
        existing = Booking.objects.filter(client_phone=client_phone, date__date=date.date()).first()

        if existing and action is None:
            return render(request, "booking.html", {
                "selected_date": str_date,
                "conflict": True,
                "existing": existing,
                "client_name": client_name,
                "client_phone": client_phone,
                "table": table,
            })

        if existing and action == "replace":
            existing.client_name = client_name
            existing.date = str_date
            existing.table_id = table
            existing.save()
            messages.success(request, "Бронювання успішно оновлено")
            return redirect("/")

        if not existing or action == "new":
            booking = Booking.objects.create(
                client_name=client_name,
                client_phone=client_phone,
                date=str_date,
                table_id=table
            )
            booking.save()
            messages.success(request, "Бронювання створено успішно")
            return redirect("/")

        return redirect("/")

        # return JsonResponse({
        #     "client_name": client_name,
        #     "client_phone": client_phone,
        #     "date": date,
        #     "table": table
        # })
