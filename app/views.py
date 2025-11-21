import json
from datetime import timedelta, datetime
from decouple import config

from django.contrib import messages
from django.core import serializers
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt
from db.models import *


def respond(request, html_template, context, json_data):
    if config("ANSWER_TYPE") == "json":
        return JsonResponse(json_data)
    return render(request, html_template, context)


def respond_redirect(json_data):
    if config("ANSWER_TYPE") == "html":
        return redirect("/")
    if config("ANSWER_TYPE") == "json":
        return JsonResponse(json_data)


def get_free_tables_for_time(time):
    lt_time = time + timedelta(hours=2)
    gt_time = time - timedelta(hours=2)
    booked_tables = (Booking.objects.filter(date__lt=lt_time, date__gt=gt_time)
                     .values_list("table", flat=True))
    return Table.objects.all().exclude(id__in=booked_tables)


def check_date(date):
    now = timezone.now()
    limit = now + timedelta(days=2)
    return date >= limit


def index(request):
    return respond(request, "index.html", {},
                   {"tables": [{"id": i.id, "name": i.name} for i in Table.objects.all()]})


@csrf_exempt
def booking(request):
    if request.method == "GET":
        if request.GET.get("date") is not None:

            str_target_datetime = request.GET.get("date")
            target_datetime = datetime.strptime(str_target_datetime, "%Y-%m-%dT%H:%M")
            if not check_date(target_datetime):
                return JsonResponse({'message': 'Invalid date'}, status=400)

            tables = get_free_tables_for_time(target_datetime)
            return respond(request, "booking.html", {'tables': tables, 'selected_date': str_target_datetime},
                           {"tables": [{"id": i.id, "name": i.name} for i in tables]})

        return respond(request, "booking.html", {},
                       {"tables": [{"id": i.id, "name": i.name} for i in Table.objects.all()]})

    if request.method == "POST":
        client_name = request.POST.get("client_name")
        client_phone = request.POST.get("client_phone")

        str_date = request.POST.get("date")
        date = datetime.strptime(str_date, "%Y-%m-%dT%H:%M")
        if not check_date(date):
            return JsonResponse({'message': 'Invalid date'}, status=400)

        free_tables = get_free_tables_for_time(date)
        free_tables = list(free_tables.values_list('id', flat=True))
        table = request.POST.get("table_id")
        if int(table) not in free_tables:
            return JsonResponse({'message': 'Table already booked'}, status=400)

        action = request.POST.get("action")
        existing = Booking.objects.filter(client_phone=client_phone, date__date=date.date()).first()

        if existing and action is None:
            return respond(request, "booking.html", {
                "selected_date": str_date,
                "conflict": True,
                "existing": existing,
                "client_name": client_name,
                "client_phone": client_phone,
                "table": table,
            }, {'message': "Incorrect data"})

        if existing and action == "replace":
            existing.client_name = client_name
            existing.date = date
            existing.table_id = table
            existing.save()
            existing_json = serializers.serialize("json", [existing])
            existing_data = json.loads(existing_json)[0]["fields"]
            existing_data["id"] = existing.id
            messages.success(request, "Бронювання успішно оновлено")
            return respond_redirect({"message": "Booking update succesfully", 'booking': existing_data})

        if not existing or action == "new":
            booking = Booking.objects.create(
                client_name=client_name,
                client_phone=client_phone,
                date=date,
                table_id=table
            )
            booking.save()
            booking_json = serializers.serialize("json", [booking])
            booking_data = json.loads(booking_json)[0]["fields"]
            booking_data["id"] = booking.id
            messages.success(request, "Бронювання створено успішно")
            return respond_redirect({"message": "Booking create succesfully", 'booking': booking_data})

        return redirect("/")
