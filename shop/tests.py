from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import (
    Bundle,
    BundleItem,
    Category,
    NewsletterSubscriber,
    Order,
    Product,
    Profile,
    SubCategory,
    Team,
)

User = get_user_model()


class ShopAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Ekaristi", name_en="Eucharist", slug="ekaristi", sort_order=1
        )
        cls.subcategory = SubCategory.objects.create(
            name="Kalisi", name_en="Chalice", category=cls.category
        )
        cls.product = Product.objects.create(
            legacy_id=13,
            name="Kombe la Ekaristi",
            name_en="Eucharistic Chalice",
            category=cls.category,
            subcategory=cls.subcategory,
            product_type="Vifaa vya altare",
            price=Decimal("95000"),
            old_price=Decimal("110000"),
            tag="Mpya",
            tag_en="New",
            description="Kombe la dhahabu",
            description_en="Gold chalice",
        )
        cls.cheap_product = Product.objects.create(
            legacy_id=140,
            name="Chetezo",
            name_en="Censer",
            category=cls.category,
            price=Decimal("25000"),
            from_price=True,
        )
        cls.hidden_product = Product.objects.create(
            legacy_id=999,
            name="Bidhaa ya siri",
            name_en="Hidden item",
            category=cls.category,
            price=Decimal("1000"),
            hidden=True,
        )
        cls.team = Team.objects.create(
            sort_order=1,
            cls="t1",
            rel="t1",
            sw={"t": "Timu ya Vijana"},
            en={"t": "Youth Team"},
        )
        cls.bundle = Bundle.objects.create(
            title_sw="Kifurushi cha Ekaristi",
            title_en="Eucharist bundle",
            description_sw="Set kamili",
            description_en="Full set",
        )
        BundleItem.objects.create(
            bundle=cls.bundle, product=cls.product, quantity=1,
            label_sw="Kombe", label_en="Chalice",
        )

        cls.user = User.objects.create_user(
            username="mteja@example.com",
            email="mteja@example.com",
            password="Test@1234",
            first_name="Mteja",
        )
        Profile.objects.create(user=cls.user, phone="0712345678", city="Dar")
        cls.token = Token.objects.create(user=cls.user)

    def setUp(self):
        self.client = APIClient()

    def auth(self, user=None):
        token = self.token if user is None else Token.objects.get(user=user)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)

    def test_health(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")
        self.assertEqual(response.data["engine"], "mysql")
        self.assertEqual(response.data["products"], 3)

    def test_product_list_excludes_hidden(self):
        response = self.client.get("/api/products/")
        self.assertEqual(response.status_code, 200)
        ids = [row["id"] for row in response.data]
        self.assertIn(13, ids)
        self.assertNotIn(999, ids)

    def test_product_list_can_include_hidden(self):
        response = self.client.get("/api/products/?hidden=1")
        ids = [row["id"] for row in response.data]
        self.assertIn(999, ids)

    def test_product_detail_legacy_shape(self):
        response = self.client.get("/api/products/13/")
        self.assertEqual(response.status_code, 200)
        data = response.data
        self.assertEqual(data["id"], 13)
        self.assertEqual(data["price"], 95000)
        self.assertEqual(data["old"], 110000)
        self.assertEqual(data["category"], "Ekaristi")
        self.assertEqual(data["type"], "Vifaa vya altare")
        self.assertEqual(data["sub"], "Kalisi")
        self.assertFalse(data["from"])
        self.assertEqual(data["tagEn"], "New")

    def test_product_search(self):
        response = self.client.get("/api/products/?q=chetezo")
        self.assertEqual([row["id"] for row in response.data], [140])

    def test_register_and_profile(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "name": "Jina Jipya",
                "email": "mpya@example.com",
                "phone": "0755000111",
                "password": "Test@1234",
                "password2": "Test@1234",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["token"])
        self.auth(User.objects.get(email="mpya@example.com"))

        profile = self.client.get(reverse("auth-profile"))
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.data["phone"], "0755000111")

        updated = self.client.patch(
            reverse("auth-profile"),
            {"name": "Jina Lililobadilika", "city": "Dodoma"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["name"], "Jina Lililobadilika")
        self.assertEqual(updated.data["city"], "Dodoma")

    def test_login_by_email_and_phone(self):
        by_email = self.client.post(
            reverse("auth-login"),
            {"login": "mteja@example.com", "password": "Test@1234"},
            format="json",
        )
        self.assertEqual(by_email.status_code, 200)
        self.assertIn("token", by_email.data)

        by_phone = self.client.post(
            reverse("auth-login"),
            {"login": "0712345678", "password": "Test@1234"},
            format="json",
        )
        self.assertEqual(by_phone.status_code, 200)

        bad = self.client.post(
            reverse("auth-login"),
            {"login": "mteja@example.com", "password": "wrong"},
            format="json",
        )
        self.assertEqual(bad.status_code, 400)

    def test_profile_requires_auth(self):
        self.assertEqual(self.client.get(reverse("auth-profile")).status_code, 401)

    def test_newsletter_create_and_duplicate(self):
        first = self.client.post(
            reverse("newsletter"), {"email": "habari@example.com"}, format="json"
        )
        self.assertEqual(first.status_code, 201)
        self.assertTrue(NewsletterSubscriber.objects.filter(email="habari@example.com").exists())

        second = self.client.post(
            reverse("newsletter"), {"email": "habari@example.com"}, format="json"
        )
        self.assertEqual(second.status_code, 400)

    def test_guest_order_applies_bulk_discount(self):
        response = self.client.post(
            reverse("orders"),
            {
                "customer_name": "Mgeni",
                "phone": "0700000000",
                "city": "Mwanza",
                "address": "Karibu na kanisa",
                "items": [{"id": 140, "qty": 10}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        order = Order.objects.get(number=response.data["order"]["number"])
        self.assertIsNone(order.user)
        self.assertEqual(order.subtotal, Decimal("250000"))
        self.assertEqual(order.discount, Decimal("25000"))
        self.assertEqual(order.total, Decimal("225000"))
        self.assertEqual(order.item_count, 10)
        self.assertEqual(order.items.count(), 1)

    def test_authenticated_order_and_detail_scope(self):
        self.auth()
        response = self.client.post(
            reverse("orders"),
            {
                "customer_name": "Mteja",
                "phone": "0712345678",
                "city": "Dar",
                "address": "Mtaa wa kanisa",
                "items": [{"id": 13, "qty": 1}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        number = response.data["order"]["number"]
        self.assertEqual(Order.objects.get(number=number).user, self.user)

        listing = self.client.get(reverse("orders"))
        self.assertEqual(len(listing.data), 1)

        detail = self.client.get(reverse("order-detail", args=[number]))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["number"], number)

        other = User.objects.create_user(
            username="other@example.com", email="other@example.com", password="Test@1234"
        )
        Token.objects.create(user=other)
        self.auth(other)
        self.assertEqual(
            self.client.get(reverse("order-detail", args=[number])).status_code, 404
        )

    def test_order_rejects_unknown_product(self):
        response = self.client.post(
            reverse("orders"),
            {
                "customer_name": "X",
                "phone": "0700",
                "city": "X",
                "address": "X",
                "items": [{"id": 123456, "qty": 1}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_index_injects_database_content(self):
        response = self.client.get(reverse("index"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn("const products = [", html)
        self.assertIn("Kombe la Ekaristi", html)
        self.assertIn("Timu ya Vijana", html)
        self.assertIn("Kifurushi cha Ekaristi", html)
        self.assertIn("255714840566", html)
        self.assertNotIn("{{ products_json", html)
        self.assertNotIn("{{ whatsapp_number", html)

class AdminDashboardTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="dashadmin", password="pass12345", is_staff=True
        )
        self.plain = User.objects.create_user(username="plain", password="pass12345")
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def test_dashboard_requires_staff(self):
        client = Client()
        client.force_login(self.plain)
        response = client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_dashboard_renders_for_staff(self):
        client = Client()
        client.force_login(self.admin)
        response = client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn("Admin Dashboard", html)
        self.assertIn('data-view="products"', html)

    def test_admin_stats(self):
        Category.objects.create(name="Cat", name_en="Cat")
        response = self.client.get(reverse("admin-stats"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["categories"], 1)
        self.assertIn("revenue", response.data)

    def test_admin_category_crud(self):
        response = self.client.post(
            reverse("admin-category-list"),
            {"name": "Kundi", "name_en": "Group", "slug": "kundi", "sort_order": 3, "show_in_menu": True},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        cat_id = response.data["id"]
        response = self.client.patch(
            reverse("admin-category-detail", args=[cat_id]), {"name": "Kundi 2"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Kundi 2")
        response = self.client.delete(reverse("admin-category-detail", args=[cat_id]))
        self.assertEqual(response.status_code, 204)

    def test_admin_product_crud(self):
        cat = Category.objects.create(name="Cat", name_en="Cat")
        response = self.client.post(
            reverse("admin-product-list"),
            {
                "legacy_id": 7777,
                "name": "Jaribio",
                "name_en": "Test",
                "category_id": cat.id,
                "price": "1000",
                "hidden": False,
                "in_stock": True,
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        pid = response.data["id"]
        response = self.client.get(reverse("admin-product-detail", args=[pid]))
        self.assertEqual(response.data["category_name"], "Cat")
        self.assertIn("gallery", response.data)
        response = self.client.patch(
            reverse("admin-product-detail", args=[pid]), {"price": "2000"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(str(response.data["price"]), "2000.00")
        response = self.client.delete(reverse("admin-product-detail", args=[pid]))
        self.assertEqual(response.status_code, 204)

    def test_non_staff_cannot_access_admin_api(self):
        self.client.force_authenticate(self.plain)
        self.assertEqual(self.client.get(reverse("admin-product-list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin-stats")).status_code, 403)

class AdminLoginTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="loginadmin", password="strongpass123", is_staff=True
        )
        self.plain = User.objects.create_user(username="loginplain", password="strongpass123")

    def test_anonymous_redirected_to_dashboard_login(self):
        response = Client().get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("dashboard-login")))

    def test_login_page_renders(self):
        response = Client().get(reverse("dashboard-login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="username"')

    def test_staff_can_log_in_and_reach_dashboard(self):
        client = Client()
        response = client.post(
            reverse("dashboard-login"),
            {"username": "loginadmin", "password": "strongpass123"},
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(client.get(reverse("dashboard")).status_code, 200)

    def test_wrong_password_rejected(self):
        response = Client().post(
            reverse("dashboard-login"), {"username": "loginadmin", "password": "nope"}
        )
        self.assertEqual(response.status_code, 400)

    def test_non_staff_cannot_log_in(self):
        client = Client()
        response = client.post(
            reverse("dashboard-login"),
            {"username": "loginplain", "password": "strongpass123"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(client.get(reverse("dashboard")).status_code, 302)

    def test_logout_ends_session(self):
        client = Client()
        client.force_login(self.admin)
        self.assertEqual(client.get(reverse("dashboard")).status_code, 200)
        response = client.get(reverse("dashboard-logout"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(client.get(reverse("dashboard")).status_code, 302)

class AdminEmailLoginTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username="mailadmin", email="mailadmin@bohari.local",
            password="strongpass123", is_staff=True,
        )

    def test_login_with_email(self):
        client = Client()
        response = client.post(
            reverse("dashboard-login"),
            {"username": "mailadmin@bohari.local", "password": "strongpass123"},
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_login_with_username_still_works(self):
        client = Client()
        response = client.post(
            reverse("dashboard-login"),
            {"username": "mailadmin", "password": "strongpass123"},
        )
        self.assertRedirects(response, reverse("dashboard"))

class AdminUnlockTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="gateadmin", password="gatepass123", is_staff=True
        )
        self.plain = User.objects.create_user(username="gateplain", password="gatepass123")

    def test_wrong_password_rejected(self):
        client = Client()
        response = client.post(reverse("dashboard-unlock"), {"password": "nope"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["ok"])
        self.assertEqual(client.get(reverse("dashboard")).status_code, 302)

    def test_staff_password_unlocks_dashboard(self):
        client = Client()
        response = client.post(reverse("dashboard-unlock"), {"password": "gatepass123"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertEqual(response.json()["redirect"], reverse("dashboard"))
        self.assertEqual(client.get(reverse("dashboard")).status_code, 200)

    def test_non_staff_password_does_not_unlock(self):
        User = get_user_model()
        User.objects.filter(is_staff=True).update(is_staff=False)
        client = Client()
        response = client.post(reverse("dashboard-unlock"), {"password": "gatepass123"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(client.get(reverse("dashboard")).status_code, 302)
