from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Bundle,
    BundleItem,
    Category,
    NewsletterSubscriber,
    Notification,
    Order,
    OrderItem,
    Product,
    ProductImage,
    Profile,
    SubCategory,
    Team,
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "legacy_id",
        "name",
        "category",
        "subcategory",
        "price",
        "hidden",
        "in_stock",
        "is_active",
        "thumb",
    )
    list_filter = (
        "category",
        "subcategory",
        "product_type",
        "hidden",
        "in_stock",
        "is_active",
        "is_statue",
    )
    search_fields = ("name", "name_en", "description", "legacy_id")
    list_editable = ("hidden", "in_stock", "is_active")
    readonly_fields = ("created_at", "updated_at", "preview")
    inlines = [ProductImageInline]
    filter_horizontal = ("also_categories",)
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "legacy_id",
                    "name",
                    "name_en",
                    "category",
                    "subcategory",
                    "also_categories",
                    "product_type",
                )
            },
        ),
        (
            "Pricing",
            {"fields": ("price", "old_price", "from_price")},
        ),
        (
            "Content",
            {
                "fields": (
                    "description",
                    "description_en",
                    "short_description",
                    "short_description_en",
                    "tag",
                    "tag_en",
                )
            },
        ),
        (
            "Media",
            {"fields": ("image", "preview")},
        ),
        (
            "Visibility",
            {
                "fields": (
                    "hidden",
                    "is_statue",
                    "in_stock",
                    "stock_quantity",
                    "is_active",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    @admin.display(description="Preview")
    def thumb(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="height:40px;border-radius:4px" />',
                obj.image.url,
            )
        return "-"

    @admin.display(description="Preview")
    def preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height:220px;border-radius:8px" />',
                obj.image.url,
            )
        return "-"


class SubCategoryInline(admin.TabularInline):
    model = SubCategory
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "name_en", "slug", "sort_order", "show_in_menu")
    list_editable = ("sort_order", "show_in_menu")
    search_fields = ("name", "name_en")
    prepopulated_fields = {"slug": ("name_en",)}
    inlines = [SubCategoryInline]


@admin.register(SubCategory)
class SubCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "name_en", "category", "sort_order")
    list_filter = ("category",)
    search_fields = ("name", "name_en")


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("display_title", "sort_order", "rel", "thumb")
    list_editable = ("sort_order",)
    search_fields = ("rel",)

    @admin.display(description="Title")
    def display_title(self, obj):
        if isinstance(obj.sw, dict):
            return obj.sw.get("t", "")
        return str(obj)

    @admin.display(description="Image")
    def thumb(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="height:40px;border-radius:4px" />',
                obj.image.url,
            )
        return "-"


class BundleItemInline(admin.TabularInline):
    model = BundleItem
    extra = 1
    autocomplete_fields = ("product",)


@admin.register(Bundle)
class BundleAdmin(admin.ModelAdmin):
    list_display = ("title_sw", "title_en", "sort_order", "is_active")
    list_editable = ("sort_order", "is_active")
    search_fields = ("title_sw", "title_en")
    inlines = [BundleItemInline]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "unit_price", "quantity", "line_total")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "number",
        "customer_name",
        "phone",
        "city",
        "total",
        "status",
        "whatsapp_sent",
        "created_at",
    )
    list_filter = ("status", "whatsapp_sent", "created_at")
    search_fields = ("number", "customer_name", "phone", "city", "address")
    readonly_fields = (
        "number",
        "subtotal",
        "discount",
        "total",
        "created_at",
        "updated_at",
    )
    inlines = [OrderItemInline]
    date_hierarchy = "created_at"
    actions = ["mark_confirmed", "mark_shipped", "mark_completed"]

    @admin.action(description="Mark selected orders as confirmed")
    def mark_confirmed(self, request, queryset):
        queryset.update(status=Order.STATUS_CONFIRMED)

    @admin.action(description="Mark selected orders as shipped")
    def mark_shipped(self, request, queryset):
        queryset.update(status=Order.STATUS_SHIPPED)

    @admin.action(description="Mark selected orders as completed")
    def mark_completed(self, request, queryset):
        queryset.update(status=Order.STATUS_COMPLETED)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "city", "newsletter_opt_in", "created_at")
    search_fields = ("user__username", "user__email", "phone", "city")


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "is_active", "source", "created_at")
    list_filter = ("is_active", "source")
    search_fields = ("email",)
    list_editable = ("is_active",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "is_read", "created_at")
    list_filter = ("is_read",)
    search_fields = ("title", "message")
    list_editable = ("is_read",)
