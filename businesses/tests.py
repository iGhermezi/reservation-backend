from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from PIL import Image
from io import BytesIO
from decimal import Decimal
from rest_framework.test import APITestCase

from businesses.models import Business, BusinessImage, Membership
from catalog.models import (
    CustomFieldDefinition,
    Provider,
    Service,
    ServiceAddon,
)


class BusinessSlugTests(TestCase):
    def setUp(self):
        self.business = Business.objects.create(
            name="Test Business",
            slug="test-business",
            city="Tehran",
        )

    def test_slug_cannot_be_changed(self):
        self.business.slug = "new-slug"
        with self.assertRaisesMessage(ValueError, "slug قابل تغییر نیست"):
            self.business.save()

    def test_business_can_be_saved_without_changing_slug(self):
        self.business.name = "Updated Business"
        self.business.save()

        self.business.refresh_from_db()
        self.assertEqual(self.business.name, "Updated Business")
        self.assertEqual(self.business.slug, "test-business")


class PublicBusinessPageTests(APITestCase):
    def setUp(self):
        self.business = Business.objects.create(
            name="Public clinic",
            slug="public-clinic",
            description="A public description",
            city="Kerman",
            is_active=True,
        )
        self.provider = Provider.objects.create(
            business=self.business,
            display_name="Active provider",
            specialty="General",
        )
        self.inactive_provider = Provider.objects.create(
            business=self.business,
            display_name="Inactive provider",
            specialty="Hidden",
            is_active=False,
        )
        self.service = Service.objects.create(
            business=self.business,
            name="Active service",
            description="Visible service",
            price=500000,
            duration_type=Service.DurationType.FIXED,
            duration_minutes=20,
            deposit_amount=100000,
            capacity=1,
            is_active=True,
        )
        self.service.providers.add(self.provider, self.inactive_provider)
        self.inactive_service = Service.objects.create(
            business=self.business,
            name="Inactive service",
            price=200000,
            duration_type=Service.DurationType.FIXED,
            duration_minutes=30,
            is_active=False,
        )
        self.inactive_service.providers.add(self.provider)
        CustomFieldDefinition.objects.create(
            service=self.service,
            key="symptoms",
            label="Symptoms",
            field_type=CustomFieldDefinition.FieldType.TEXT,
            is_required=False,
        )
        ServiceAddon.objects.create(
            service=self.service,
            name="Active add-on",
            price=50000,
            is_active=True,
        )
        ServiceAddon.objects.create(
            service=self.service,
            name="Inactive add-on",
            price=25000,
            is_active=False,
        )

    def test_public_page_is_available_without_login_and_hides_inactive_items(self):
        response = self.client.get(
            f"/api/v1/public/businesses/{self.business.slug}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["business"],
            {
                "id": self.business.pk,
                "name": self.business.name,
                "slug": self.business.slug,
                "description": self.business.description,
                "city": self.business.city,
                "category": "",
                "category_other": "",
                "theme_color": "#e8b04b",
                "short_description": "",
                "province": "",
                "address": "",
                "latitude": None,
                "longitude": None,
                "service_mode": "onsite",
                "contacts": {},
                "owner_profile": {},
                "banner": None,
                "avatar": None,
                "gallery_images": [],
            },
        )
        self.assertEqual(len(response.data["services"]), 1)
        service = response.data["services"][0]
        self.assertEqual(service["name"], "Active service")
        self.assertEqual(service["provider_ids"], [self.provider.pk])
        self.assertEqual(
            [field["key"] for field in service["custom_fields"]],
            ["symptoms"],
        )
        self.assertEqual(
            [addon["name"] for addon in service["addons"]],
            ["Active add-on"],
        )
        self.assertEqual(
            [provider["display_name"] for provider in response.data["providers"]],
            ["Active provider"],
        )
        self.assertNotIn("is_active", response.data["business"])
        self.assertNotIn("memberships", response.data["business"])
        self.assertNotIn("owner_photo", response.data["business"])

    def test_inactive_business_is_not_public(self):
        self.business.is_active = False
        self.business.save(update_fields=["is_active"])

        response = self.client.get(
            f"/api/v1/public/businesses/{self.business.slug}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_unknown_business_slug_returns_not_found(self):
        response = self.client.get("/api/v1/public/businesses/unknown-clinic/")

        self.assertEqual(response.status_code, 404)


class PublicBusinessListTests(APITestCase):
    def setUp(self):
        self.active = Business.objects.create(
            name="Active Clinic",
            slug="active-clinic",
            category="clinic",
            short_description="Specialist care",
            city="Kerman",
            province="Kerman",
            theme_color="#123456",
            is_active=True,
        )
        self.inactive = Business.objects.create(
            name="Inactive Garage",
            slug="inactive-garage",
            category="garage",
            short_description="Hidden garage",
            city="Tehran",
            province="Tehran",
            is_active=False,
        )

    def test_anonymous_access_and_private_fields_absent(self):
        response = self.client.get("/api/v1/public/businesses/")

        self.assertEqual(response.status_code, 200)
        results = response.data["results"]
        self.assertEqual([item["slug"] for item in results], ["active-clinic"])
        private_fields = {
            "address",
            "latitude",
            "longitude",
            "contacts",
            "owner_profile",
            "owner_photo",
            "memberships",
        }
        self.assertTrue(private_fields.isdisjoint(results[0]))

    def test_inactive_business_is_excluded(self):
        response = self.client.get("/api/v1/public/businesses/")

        slugs = [item["slug"] for item in response.data["results"]]
        self.assertNotIn("inactive-garage", slugs)

    def test_city_filter(self):
        response = self.client.get(
            "/api/v1/public/businesses/",
            {"city": "Kerman"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["slug"] for item in response.data["results"]],
            ["active-clinic"],
        )

    def test_province_filter(self):
        response = self.client.get(
            "/api/v1/public/businesses/",
            {"province": "Kerman"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["slug"] for item in response.data["results"]],
            ["active-clinic"],
        )

    def test_category_filter(self):
        response = self.client.get(
            "/api/v1/public/businesses/",
            {"category": "clinic"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["slug"] for item in response.data["results"]],
            ["active-clinic"],
        )

    def test_search_filter_matches_name_and_short_description_case_insensitive(self):
        name_response = self.client.get(
            "/api/v1/public/businesses/",
            {"search": "active"},
        )
        description_response = self.client.get(
            "/api/v1/public/businesses/",
            {"search": "SPECIALIST"},
        )
        self.assertEqual(name_response.status_code, 200)
        self.assertEqual(description_response.status_code, 200)
        self.assertEqual(
            [item["slug"] for item in name_response.data["results"]],
            ["active-clinic"],
        )
        self.assertEqual(
            [item["slug"] for item in description_response.data["results"]],
            ["active-clinic"],
        )

    def test_empty_result_is_paginated_empty_list(self):
        response = self.client.get(
            "/api/v1/public/businesses/",
            {"city": "Nowhere"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])


def image_upload(name="image.jpg", size=(10, 10), image_format="JPEG"):
    output = BytesIO()
    Image.new("RGB", size, "white").save(output, format=image_format)
    return SimpleUploadedFile(
        name,
        output.getvalue(),
        content_type=f"image/{image_format.lower()}",
    )


class BusinessProfileRoundTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            phone_number="+989120000101",
            password="x",
        )
        self.staff = User.objects.create_user(
            phone_number="+989120000102",
            password="x",
        )
        self.other = User.objects.create_user(
            phone_number="+989120000103",
            password="x",
        )
        self.business = Business.objects.create(
            name="Profile business",
            slug="profile-business",
            city="Kerman",
            category="clinic",
        )
        Membership.objects.create(
            user=self.owner,
            business=self.business,
            role=Membership.Role.OWNER,
            permissions=[],
            is_active=True,
        )
        Membership.objects.create(
            user=self.staff,
            business=self.business,
            role=Membership.Role.STAFF,
            permissions=[],
            is_active=True,
        )

    def test_multipart_create_without_is_active_is_active(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/v1/businesses/",
            {
                "name": "Multipart",
                "slug": "multipart",
                "city": "Tehran",
                "banner": image_upload("banner.jpg"),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["is_active"])
        business = Business.objects.get(slug="multipart")
        public = self.client.get(
            "/api/v1/public/businesses/multipart/"
        )
        self.assertEqual(public.status_code, 200)

    def test_staff_list_privacy(self):
        self.business.owner_profile = {
            "name": {"on": True, "v": "Private name"},
            "bio": {"on": False, "v": "Hidden"},
        }
        self.business.contacts = {"phone": "123"}
        self.business.owner_photo_visible = True
        self.business.save()

        self.client.force_authenticate(self.owner)
        owner_response = self.client.get("/api/v1/businesses/")
        self.client.force_authenticate(self.staff)
        staff_response = self.client.get("/api/v1/businesses/")

        owner_item = next(item for item in owner_response.data["results"] if item["id"] == self.business.id)
        staff_item = next(item for item in staff_response.data["results"] if item["id"] == self.business.id)
        self.assertIn("owner_profile", owner_item)
        for key in ("owner_profile", "owner_photo", "owner_photo_visible", "contacts"):
            self.assertNotIn(key, staff_item)

    def test_public_owner_profile_and_photo_visibility(self):
        self.business.owner_profile = {
            "name": {"on": True, "v": "Visible"},
            "bio": {"on": False, "v": "Hidden"},
        }
        self.business.owner_photo = image_upload("owner.jpg")
        self.business.owner_photo_visible = False
        self.business.save()

        response = self.client.get(
            "/api/v1/public/businesses/profile-business/"
        )
        public_business = response.data["business"]
        self.assertEqual(public_business["owner_profile"], {"name": "Visible"})
        self.assertNotIn("owner_photo", public_business)

        self.business.owner_photo_visible = True
        self.business.save(update_fields=["owner_photo_visible"])
        response = self.client.get(
            "/api/v1/public/businesses/profile-business/"
        )
        self.assertIn("owner_photo", response.data["business"])

    def test_remote_public_page_strips_location(self):
        self.business.service_mode = "remote"
        self.business.address = "Secret address"
        self.business.latitude = Decimal("35.000000")
        self.business.longitude = Decimal("51.000000")
        self.business.save()
        response = self.client.get(
            "/api/v1/public/businesses/profile-business/"
        )
        public_business = response.data["business"]
        self.assertNotIn("address", public_business)
        self.assertNotIn("latitude", public_business)
        self.assertNotIn("longitude", public_business)

    def test_malformed_public_json_is_tolerated(self):
        Business.objects.filter(pk=self.business.pk).update(
            contacts=["bad"],
            owner_profile="bad",
        )
        response = self.client.get(
            "/api/v1/public/businesses/profile-business/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["business"]["contacts"], {})
        self.assertEqual(response.data["business"]["owner_profile"], {})

    def test_theme_category_location_and_contacts_validation(self):
        self.client.force_authenticate(self.owner)
        url = f"/api/v1/businesses/{self.business.pk}/"
        cases = [
            {"theme_color": "red"},
            {"latitude": "91", "longitude": "51"},
            {"latitude": "35"},
            {"category": "other", "category_other": ""},
            {"contacts": {"phone": "javascript:alert(1)"}},
            {"contacts": {"website": "http://example.com"}},
            {"contacts": {"phone": "abc"}},
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                response = self.client.patch(url, payload, format="json")
                self.assertEqual(response.status_code, 400)

    def test_gallery_permissions_and_eight_image_cap(self):
        for status, user in (
            (401, None),
            (403, self.other),
        ):
            if user is not None:
                self.client.force_authenticate(user)
            else:
                self.client.force_authenticate(None)
            response = self.client.get(
                f"/api/v1/businesses/{self.business.pk}/gallery/"
            )
            self.assertEqual(response.status_code, status)

        self.client.force_authenticate(self.owner)
        for index in range(8):
            response = self.client.post(
                f"/api/v1/businesses/{self.business.pk}/gallery/",
                {"image": image_upload(f"{index}.jpg")},
                format="multipart",
            )
            self.assertEqual(response.status_code, 201)
        response = self.client.post(
            f"/api/v1/businesses/{self.business.pk}/gallery/",
            {"image": image_upload("ninth.jpg")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_staff_without_page_edit_cannot_use_gallery(self):
        self.client.force_authenticate(self.staff)
        response = self.client.get(
            f"/api/v1/businesses/{self.business.pk}/gallery/"
        )
        self.assertEqual(response.status_code, 403)

    def test_business_and_gallery_image_size_and_format_caps(self):
        self.client.force_authenticate(self.owner)
        output = BytesIO()
        Image.new("RGB", (100, 100), "white").save(output, format="JPEG")
        padded = output.getvalue() + (b"\0" * (5 * 1024 * 1024 + 1 - len(output.getvalue())))
        oversized = SimpleUploadedFile(
            "large.jpg",
            padded,
            content_type="image/jpeg",
        )
        response = self.client.patch(
            f"/api/v1/businesses/{self.business.pk}/",
            {"banner": oversized},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

        gif = BytesIO()
        Image.new("P", (10, 10), 0).save(gif, format="GIF")
        invalid = SimpleUploadedFile(
            "valid.gif",
            gif.getvalue(),
            content_type="image/gif",
        )
        response = self.client.post(
            f"/api/v1/businesses/{self.business.pk}/gallery/",
            {"image": invalid},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_public_media_url_is_relative_and_randomized(self):
        self.business.banner = image_upload("original-name.jpg")
        self.business.save()
        response = self.client.get(
            "/api/v1/public/businesses/profile-business/"
        )
        url = response.data["business"]["banner"]
        self.assertTrue(url.startswith("/media/"))
        self.assertNotIn("original-name", url)

    def test_put_omitted_is_active_preserves_owner_deactivation(self):
        self.business.is_active = False
        self.business.deactivated_by = Business.DeactivatedBy.OWNER
        self.business.save()
        self.client.force_authenticate(self.owner)
        response = self.client.put(
            f"/api/v1/businesses/{self.business.pk}/",
            {"name": self.business.name, "slug": self.business.slug},
            format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertFalse(self.business.is_active)
        self.assertEqual(
            self.business.deactivated_by,
            Business.DeactivatedBy.OWNER,
        )

    def test_put_omitted_is_active_preserves_support_suspension(self):
        self.business.is_active = False
        self.business.deactivated_by = Business.DeactivatedBy.SUPPORT
        self.business.save()
        self.client.force_authenticate(self.owner)
        response = self.client.put(
            f"/api/v1/businesses/{self.business.pk}/",
            {"name": self.business.name, "slug": self.business.slug},
            format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertFalse(self.business.is_active)
        self.assertEqual(
            self.business.deactivated_by,
            Business.DeactivatedBy.SUPPORT,
        )

    def test_patch_omitted_is_active_preserves_states(self):
        self.client.force_authenticate(self.owner)
        for deactivated_by in (
            Business.DeactivatedBy.OWNER,
            Business.DeactivatedBy.SUPPORT,
        ):
            self.business.is_active = False
            self.business.deactivated_by = deactivated_by
            self.business.save()
            response = self.client.patch(
                f"/api/v1/businesses/{self.business.pk}/",
                {"name": "Updated"},
                format="multipart",
            )
            self.assertEqual(response.status_code, 200)
            self.business.refresh_from_db()
            self.assertFalse(self.business.is_active)
            self.assertEqual(self.business.deactivated_by, deactivated_by)

    def test_put_preserves_profile_choices_and_remote_location_privacy(self):
        self.business.theme_color = "#123456"
        self.business.category = "clinic"
        self.business.service_mode = "remote"
        self.business.owner_photo_visible = True
        self.business.address = "Private"
        self.business.latitude = Decimal("35.000000")
        self.business.longitude = Decimal("51.000000")
        self.business.save()
        self.client.force_authenticate(self.owner)
        response = self.client.put(
            f"/api/v1/businesses/{self.business.pk}/",
            {"name": self.business.name, "slug": self.business.slug},
            format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertEqual(self.business.theme_color, "#123456")
        self.assertEqual(self.business.category, "clinic")
        self.assertEqual(self.business.service_mode, "remote")
        self.assertTrue(self.business.owner_photo_visible)
        public = self.client.get(
            "/api/v1/public/businesses/profile-business/"
        )
        self.assertNotIn("address", public.data["business"])
        self.assertNotIn("latitude", public.data["business"])
        self.assertNotIn("longitude", public.data["business"])

    def test_category_and_service_mode_choices_validation(self):
        self.client.force_authenticate(self.owner)
        url = f"/api/v1/businesses/{self.business.pk}/"

        response = self.client.patch(
            url,
            {"category": "banana"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

        response = self.client.patch(
            url,
            {"service_mode": "banana"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

        response = self.client.patch(
            url,
            {"category": "beauty", "service_mode": "both"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertEqual(self.business.category, "beauty")
        self.assertEqual(self.business.service_mode, "both")

    def test_put_omitting_category_and_service_mode_preserves_them(self):
        self.business.category = "garage"
        self.business.service_mode = "remote"
        self.business.save(update_fields=["category", "service_mode"])
        self.client.force_authenticate(self.owner)

        response = self.client.put(
            f"/api/v1/businesses/{self.business.pk}/",
            {"name": self.business.name, "slug": self.business.slug},
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertEqual(self.business.category, "garage")
        self.assertEqual(self.business.service_mode, "remote")

    def test_city_and_province_max_length_validation(self):
        self.client.force_authenticate(self.owner)
        url = f"/api/v1/businesses/{self.business.pk}/"

        response = self.client.patch(
            url,
            {"city": "x" * 101},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

        response = self.client.patch(
            url,
            {"province": "x" * 101},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

        response = self.client.patch(
            url,
            {"city": "x" * 100, "province": "y" * 100},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertEqual(self.business.city, "x" * 100)
        self.assertEqual(self.business.province, "y" * 100)

    def test_declared_oversized_png_is_rejected(self):
        png_header = (
            b"\x89PNG\r\n\x1a\n"
            + (13).to_bytes(4, "big")
            + b"IHDR"
            + (9000).to_bytes(4, "big")
            + (9000).to_bytes(4, "big")
            + b"\x08\x02\x00\x00\x00"
        )
        upload = SimpleUploadedFile(
            "declared-large.png",
            png_header,
            content_type="image/png",
        )
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/v1/businesses/{self.business.pk}/",
            {"banner": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)