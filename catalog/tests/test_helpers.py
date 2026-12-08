from datetime import datetime, time, timedelta

from django.utils import timezone

from accounts.models import User
from appointments.models import Appointment
from businesses.models import Business, Membership
from catalog.models import Provider, Service


class CatalogGuardTestMixin:
    def setUp(self):
        self.user = User.objects.create_user(
            "+989120000001",
            password="SecurePassword!123",
            account_state=User.AccountState.VERIFIED,
        )
        self.business = Business.objects.create(
            name="Test business",
            slug="catalog-guard-test",
            city="Tehran",
        )
        Membership.objects.create(
            user=self.user,
            business=self.business,
            role=Membership.Role.OWNER,
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Test provider",
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Test service",
            price=100000,
            duration_minutes=30,
            step_minutes=30,
            capacity=2,
        )
        self.service.providers.add(self.provider)

    def future_day(self):
        return timezone.localdate() + timedelta(days=7)

    def make_appointment(
        self,
        *,
        service=None,
        provider=None,
        day=None,
        start_time=time(10),
        duration=30,
        status=Appointment.Status.CONFIRMED,
        hold_expiry=True,
    ):
        service = service or self.service
        provider = provider or self.provider
        day = day or self.future_day()
        start_at = timezone.make_aware(datetime.combine(day, start_time))
        end_at = start_at + timedelta(minutes=duration)
        return Appointment.objects.create(
            business=self.business,
            customer=self.user,
            provider=provider,
            service=service,
            start_at=start_at,
            end_at=end_at,
            duration_minutes=duration,
            price_final=100000,
            deposit_amount=0,
            status=status,
            occupies_until=(
                timezone.now() + timedelta(minutes=10)
                if status == Appointment.Status.HELD and hold_expiry
                else None
            ),
        )
