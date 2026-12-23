from datetime import datetime, time, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from appointments.models import Appointment
from businesses.models import (
    PERMISSIONS,
    STAFF_PERMISSION_TEMPLATES,
    Business,
    Membership,
)
from catalog.models import (
    CustomFieldDefinition,
    Provider,
    Service,
    ServiceAddon,
    WorkingHour,
)


DEMO_PASSWORD = "Demo1234!"


class Command(BaseCommand):
    help = "Create or update local demo users, businesses, services, and bookings."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo can only run when DEBUG=True.")

        User = get_user_model()
        owner = self._user(
            User,
            "+989120000001",
            "Demo",
            "Owner",
        )
        secretary = self._user(
            User,
            "+989120000002",
            "Demo",
            "Secretary",
        )
        customer = self._user(
            User,
            "+989120000003",
            "Demo",
            "Customer",
        )

        clinic = self._business(
            "demo-clinic",
            "کلینیک دمو",
            "کرمان",
            "صفحه نمایشی کلینیک",
        )
        music = self._business(
            "demo-music",
            "کلاس موسیقی دمو",
            "کرمان",
            "صفحه نمایشی کلاس موسیقی",
        )
        self._membership(owner, clinic, Membership.Role.OWNER, list(PERMISSIONS))
        secretary_permissions = STAFF_PERMISSION_TEMPLATES.get(
            "secretary",
            [
                "appointments.view",
                "appointments.manage",
                "appointments.record_attendance",
                "appointments.view_log",
                "receipts.review",
                "customers.view",
            ],
        )
        self._membership(
            owner,
            music,
            Membership.Role.OWNER,
            list(PERMISSIONS),
        )
        self._membership(
            secretary,
            clinic,
            Membership.Role.STAFF,
            list(secretary_permissions),
            created_by=owner,
        )

        clinic_providers = [
            self._provider(clinic, "دکتر سارا احمدی", "پزشک عمومی"),
            self._provider(clinic, "دکتر علی رضایی", "مشاوره تخصصی"),
        ]
        music_provider = self._provider(music, "استاد نیما", "موسیقی")

        clinic_fixed = self._service(
            clinic,
            "ویزیت پزشک عمومی",
            "ویزیت پزشک عمومی",
            price=500000,
            duration_type=Service.DurationType.FIXED,
            duration_minutes=20,
            min_minutes=None,
            max_minutes=None,
            step_minutes=15,
            deposit_amount=100000,
            capacity=1,
        )
        clinic_flexible = self._service(
            clinic,
            "مشاوره تخصصی",
            "مشاوره تخصصی با زمان قابل انتخاب",
            price=800000,
            duration_type=Service.DurationType.FLEXIBLE,
            duration_minutes=None,
            min_minutes=30,
            max_minutes=60,
            step_minutes=15,
            deposit_amount=200000,
            capacity=1,
        )
        music_group = self._service(
            music,
            "کلاس پیانو گروهی",
            "کلاس گروهی پیانو",
            price=300000,
            duration_type=Service.DurationType.FIXED,
            duration_minutes=60,
            min_minutes=None,
            max_minutes=None,
            step_minutes=15,
            deposit_amount=50000,
            capacity=5,
        )
        music_private = self._service(
            music,
            "کلاس خصوصی گیتار",
            "کلاس خصوصی گیتار",
            price=400000,
            duration_type=Service.DurationType.FIXED,
            duration_minutes=45,
            min_minutes=None,
            max_minutes=None,
            step_minutes=15,
            deposit_amount=100000,
            capacity=1,
        )
        clinic_fixed.providers.set(clinic_providers)
        clinic_flexible.providers.set(clinic_providers)
        music_group.providers.set([music_provider])
        music_private.providers.set([music_provider])

        self._custom_field(
            clinic_flexible,
            "symptoms",
            "شرح حال",
            CustomFieldDefinition.FieldType.TEXT,
            is_required=False,
        )
        self._custom_field(
            clinic_flexible,
            "urgent",
            "اورژانسی",
            CustomFieldDefinition.FieldType.BOOLEAN,
            is_required=False,
            unit_price=50000,
        )
        ServiceAddon.objects.update_or_create(
            service=clinic_flexible,
            name="آزمایش خون",
            defaults={"price": Decimal("150000"), "is_active": True},
        )

        self._working_hours(clinic_providers, time(9), time(17))
        self._working_hours([music_provider], time(10), time(20))

        appointments = self._appointments(
            customer,
            clinic,
            clinic_providers[0],
            clinic_fixed,
        )
        self.stdout.write(
            self.style.SUCCESS(
                "\nDemo data is ready.\n"
                "Business slugs: demo-clinic, demo-music\n"
                "Phones: owner +989120000001; secretary +989120000002; "
                "customer +989120000003\n"
                f"Password: {DEMO_PASSWORD}\n"
                "Public pages: http://localhost:8000/api/v1/public/businesses/"
                "demo-clinic/ and "
                "http://localhost:8000/api/v1/public/businesses/demo-music/\n"
                "Customer bookings: http://localhost:8000/api/v1/bookings/mine/\n"
                "Sample booking details: "
                + ", ".join(
                    "http://localhost:8000/api/v1/bookings/"
                    f"{appointment.public_id}/"
                    for appointment in appointments
                )
            )
        )

    @staticmethod
    def _user(User, phone_number, first_name, last_name):
        user, _created = User.objects.update_or_create(
            phone_number=phone_number,
            defaults={
                "first_name": first_name,
                "last_name": last_name,
                "account_state": User.AccountState.VERIFIED,
            },
        )
        user.set_password(DEMO_PASSWORD)
        user.save(update_fields=["password", "first_name", "last_name", "account_state"])
        return user

    @staticmethod
    def _business(slug, name, city, description):
        business, _created = Business.objects.update_or_create(
            slug=slug,
            defaults={
                "name": name,
                "city": city,
                "description": description,
                "category": (
                    Business.Category.OTHER
                    if slug == "demo-music"
                    else Business.Category.CLINIC
                ),
                "category_other": (
                    "آموزشگاه موسیقی" if slug == "demo-music" else ""
                ),
                "theme_color": "#e8b04b",
                "short_description": (
                    "آموزش موسیقی در کلاس‌های گروهی و خصوصی"
                    if slug == "demo-music"
                    else "ارائه خدمات پزشکی و مشاوره تخصصی"
                ),
                "province": "کرمان",
                "contacts": (
                    {"phone": "+989120000001"}
                    if slug == "demo-clinic"
                    else {"phone": "+989120000004"}
                ),
                "is_active": True,
                "deactivated_by": None,
                "deactivated_reason": "",
                "deactivated_at": None,
            },
        )
        return business

    @staticmethod
    def _membership(user, business, role, permissions, created_by=None):
        Membership.objects.update_or_create(
            user=user,
            business=business,
            defaults={
                "role": role,
                "permissions": permissions,
                "is_active": True,
                "created_by": created_by,
            },
        )

    @staticmethod
    def _provider(business, display_name, specialty):
        provider, _created = Provider.objects.update_or_create(
            business=business,
            display_name=display_name,
            defaults={"specialty": specialty, "is_active": True, "user": None},
        )
        return provider

    @staticmethod
    def _service(business, name, description, **defaults):
        service, _created = Service.objects.update_or_create(
            business=business,
            name=name,
            defaults={
                **defaults,
                "description": description,
                "is_active": True,
            },
        )
        return service

    @staticmethod
    def _custom_field(
        service,
        key,
        label,
        field_type,
        *,
        is_required,
        unit_price=None,
    ):
        CustomFieldDefinition.objects.update_or_create(
            service=service,
            key=key,
            defaults={
                "label": label,
                "field_type": field_type,
                "is_required": is_required,
                "choices": [],
                "unit_price": unit_price,
            },
        )

    @staticmethod
    def _working_hours(providers, start_time, end_time):
        for provider in providers:
            for weekday in range(6):
                WorkingHour.objects.update_or_create(
                    provider=provider,
                    weekday=weekday,
                    defaults={
                        "start_time": start_time,
                        "end_time": end_time,
                    },
                )

    @staticmethod
    def _appointments(customer, business, provider, service):
        tomorrow = timezone.localdate() + timedelta(days=1)
        yesterday = timezone.localdate() - timedelta(days=1)
        cancelled_day = timezone.localdate() + timedelta(days=2)
        duration = service.duration_minutes
        starts = [
            timezone.make_aware(
                datetime.combine(day, time(11)),
                timezone.get_current_timezone(),
            )
            for day in (tomorrow, yesterday, cancelled_day)
        ]
        examples = [
            (
                "seed_demo_confirmed",
                starts[0],
                Appointment.Status.CONFIRMED,
                None,
                None,
            ),
            (
                "seed_demo_completed",
                starts[1],
                Appointment.Status.COMPLETED,
                None,
                None,
            ),
            (
                "seed_demo_cancelled",
                starts[2],
                Appointment.Status.CANCELLED,
                50000,
                Decimal("0.50"),
            ),
        ]
        appointments = []
        for marker, start_at, appointment_status, refund_amount, refund_rate in examples:
            lookup = {
                "customer": customer,
                "business": business,
                "provider": provider,
                "service": service,
                "name_snapshot": marker,
            }
            defaults = {
                "start_at": start_at,
                "end_at": start_at + timedelta(minutes=duration),
                "duration_minutes": duration,
                "price_final": service.price,
                "deposit_amount": service.deposit_amount,
                "status": appointment_status,
                "occupies_until": None,
                "refund_amount": refund_amount,
                "refund_rate": refund_rate,
                "custom_values": {},
            }
            appointment = Appointment.objects.filter(**lookup).first()
            if appointment is None:
                appointment = Appointment.objects.filter(
                    customer=customer,
                    business=business,
                    provider=provider,
                    service=service,
                    start_at=start_at,
                    status=appointment_status,
                    name_snapshot="",
                ).first()
            if appointment is None:
                appointment = Appointment.objects.create(
                    **lookup,
                    **defaults,
                )
            else:
                for field, value in defaults.items():
                    setattr(appointment, field, value)
                appointment.name_snapshot = marker
                appointment.save(
                    update_fields=[
                        *defaults.keys(),
                        "name_snapshot",
                        "updated_at",
                    ]
                )
            appointments.append(appointment)
        return appointments
