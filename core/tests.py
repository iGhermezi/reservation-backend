from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings

from appointments.models import Appointment
from businesses.models import Business, Membership
from catalog.models import (
    CustomFieldDefinition,
    Provider,
    Service,
    ServiceAddon,
    WorkingHour,
)


class SeedDemoCommandTests(TestCase):
    @override_settings(DEBUG=False)
    def test_seed_command_is_refused_when_debug_is_disabled(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())

    @override_settings(DEBUG=True)
    def test_running_seed_twice_does_not_create_duplicates(self):
        call_command("seed_demo", stdout=StringIO())
        first_counts = self._counts()
        output = StringIO()

        call_command("seed_demo", stdout=output)

        self.assertEqual(self._counts(), first_counts)
        self.assertEqual(first_counts["users"], 3)
        self.assertEqual(first_counts["businesses"], 2)
        self.assertEqual(first_counts["memberships"], 3)
        self.assertEqual(first_counts["providers"], 3)
        self.assertEqual(first_counts["services"], 4)
        self.assertEqual(first_counts["working_hours"], 18)
        self.assertEqual(first_counts["appointments"], 3)
        self.assertEqual(first_counts["custom_fields"], 2)
        self.assertEqual(first_counts["addons"], 1)
        self.assertIn("demo-clinic", output.getvalue())
        self.assertIn("+989120000003", output.getvalue())

        user = get_user_model().objects.get(phone_number="+989120000001")
        self.assertTrue(user.check_password("Demo1234!"))
        self.assertEqual(
            user.account_state,
            get_user_model().AccountState.VERIFIED,
        )

    @staticmethod
    def _counts():
        return {
            "users": get_user_model()
            .objects.filter(
                phone_number__in=[
                    "+989120000001",
                    "+989120000002",
                    "+989120000003",
                ]
            )
            .count(),
            "businesses": Business.objects.filter(
                slug__in=["demo-clinic", "demo-music"]
            ).count(),
            "memberships": Membership.objects.filter(
                business__slug__in=["demo-clinic", "demo-music"]
            ).count(),
            "providers": Provider.objects.filter(
                business__slug__in=["demo-clinic", "demo-music"]
            ).count(),
            "services": Service.objects.filter(
                business__slug__in=["demo-clinic", "demo-music"]
            ).count(),
            "working_hours": WorkingHour.objects.filter(
                provider__business__slug__in=["demo-clinic", "demo-music"]
            ).count(),
            "appointments": Appointment.objects.filter(
                business__slug="demo-clinic",
                customer__phone_number="+989120000003",
            ).count(),
            "custom_fields": CustomFieldDefinition.objects.filter(
                service__business__slug="demo-clinic"
            ).count(),
            "addons": ServiceAddon.objects.filter(
                service__business__slug="demo-clinic"
            ).count(),
        }
