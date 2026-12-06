import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    name_en = models.CharField(max_length=120, blank=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    show_in_menu = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "Categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name_en or self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class SubCategory(models.Model):
    name = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120, blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="subcategories"
    )
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]
        unique_together = ("name", "category")
        verbose_name_plural = "Sub categories"

    def __str__(self):
        return f"{self.name} ({self.category.name})"


class Product(models.Model):
    legacy_id = models.PositiveIntegerField(unique=True, db_index=True)
    name = models.CharField(max_length=300)
    name_en = models.CharField(max_length=300, blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )
    subcategory = models.ForeignKey(
        SubCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    also_categories = models.ManyToManyField(
        Category, blank=True, related_name="also_products"
    )
    product_type = models.CharField(max_length=120, blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2)
    old_price = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    from_price = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    short_description = models.CharField(max_length=400, blank=True)
    short_description_en = models.CharField(max_length=400, blank=True)
    tag = models.CharField(max_length=120, blank=True)
    tag_en = models.CharField(max_length=120, blank=True)
    image = models.ImageField(upload_to="products/", blank=True)
    hidden = models.BooleanField(
        default=False,
        help_text="Hidden products are only shown in their special sections "
        "(clergy shirts, liturgical items, tabernacles).",
    )
    is_statue = models.BooleanField(default=False)
    in_stock = models.BooleanField(default=True)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-legacy_id"]
        indexes = [
            models.Index(fields=["category", "hidden"]),
            models.Index(fields=["product_type"]),
        ]

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="gallery"
    )
    image = models.ImageField(upload_to="products/gallery/")
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"Image for {self.product_id}"


class Team(models.Model):
    sort_order = models.PositiveIntegerField(default=0)
    cls = models.CharField(max_length=40, blank=True)
    sw = models.JSONField(default=dict, help_text="Swahili content: t, q, i, l, s, n")
    en = models.JSONField(default=dict, help_text="English content: t, q, i, l, s, n")
    rel = models.CharField(max_length=120, blank=True)
    image = models.ImageField(upload_to="teams/", blank=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        title = self.sw.get("t") if isinstance(self.sw, dict) else None
        return title or f"Team {self.pk}"


class Bundle(models.Model):
    title_sw = models.CharField(max_length=200)
    title_en = models.CharField(max_length=200, blank=True)
    description_sw = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.title_sw


class BundleItem(models.Model):
    bundle = models.ForeignKey(Bundle, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="bundle_items"
    )
    quantity = models.PositiveIntegerField(default=1)
    label_sw = models.CharField(max_length=200, blank=True)
    label_en = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    phone = models.CharField(max_length=30, blank=True, db_index=True)
    city = models.CharField(max_length=120, blank=True)
    address = models.CharField(max_length=255, blank=True)
    newsletter_opt_in = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    source = models.CharField(max_length=60, blank=True, default="website")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email


def generate_order_number():
    return "BK-" + timezone.now().strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:6].upper()


class Order(models.Model):
    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_SHIPPED = "shipped"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_CONFIRMED, "Confirmed"),
        (STATUS_SHIPPED, "Shipped"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    number = models.CharField(
        max_length=32, unique=True, default=generate_order_number, editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    customer_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=30)
    city = models.CharField(max_length=120)
    address = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    whatsapp_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["number"]), models.Index(fields=["status"])]

    def __str__(self):
        return f"{self.number} - {self.customer_name}"

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True
    )
    product_name = models.CharField(max_length=300)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.product_name}"


class Notification(models.Model):
    """Simple in-app notification for store administrators."""

    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
