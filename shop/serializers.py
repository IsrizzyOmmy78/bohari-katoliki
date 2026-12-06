from decimal import Decimal

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.db.models import Q
from rest_framework import serializers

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

User = get_user_model()


def _file_url(obj, field_name, request=None):
    field = getattr(obj, field_name, None)
    if not field:
        return ""
    try:
        url = field.url
    except ValueError:
        return ""
    if request is not None:
        return request.build_absolute_uri(url)
    return url


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "name_en", "slug", "sort_order", "show_in_menu"]


class SubCategorySerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = SubCategory
        fields = ["id", "name", "name_en", "category", "sort_order"]


class ProductSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="legacy_id", read_only=True)
    category = serializers.CharField(source="category.name", read_only=True)
    sub = serializers.SerializerMethodField()
    also = serializers.SerializerMethodField()
    type = serializers.CharField(source="product_type", read_only=True)
    price = serializers.SerializerMethodField()
    old = serializers.SerializerMethodField()
    desc = serializers.CharField(source="description", read_only=True)
    descEn = serializers.CharField(source="description_en", read_only=True)
    short = serializers.CharField(source="short_description", read_only=True)
    shortEn = serializers.CharField(source="short_description_en", read_only=True)
    tagEn = serializers.CharField(source="tag_en", read_only=True)
    en = serializers.CharField(source="name_en", read_only=True)
    image = serializers.SerializerMethodField()
    images = serializers.SerializerMethodField()
    hidden = serializers.BooleanField(read_only=True)
    from_price = serializers.BooleanField(read_only=True)
    statue = serializers.BooleanField(source="is_statue", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "name_en",
            "en",
            "price",
            "old",
            "category",
            "also",
            "type",
            "image",
            "images",
            "tag",
            "tagEn",
            "desc",
            "descEn",
            "short",
            "shortEn",
            "hidden",
            "sub",
            "from_price",
            "statue",
        ]
        extra_kwargs = {"name_en": {"read_only": True}}

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["from"] = data.get("from_price", False)
        return data

    def get_sub(self, obj):
        return obj.subcategory.name if obj.subcategory_id else ""

    def get_also(self, obj):
        return [c.name for c in obj.also_categories.all()]

    def get_price(self, obj):
        return int(obj.price) if obj.price is not None else 0

    def get_old(self, obj):
        return int(obj.old_price) if obj.old_price is not None else None

    def get_image(self, obj):
        return _file_url(obj, "image", self.context.get("request"))

    def get_images(self, obj):
        request = self.context.get("request")
        result = []
        primary = _file_url(obj, "image", request)
        if primary:
            result.append(primary)
        for item in obj.gallery.all():
            url = _file_url(item, "image", request)
            if url:
                result.append(url)
        return result


class ProductAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"


class TeamSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = ["id", "sort_order", "cls", "sw", "en", "rel", "image"]

    def get_image(self, obj):
        return _file_url(obj, "image", self.context.get("request"))


class BundleItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BundleItem
        fields = ["id", "product", "quantity", "label_sw", "label_en"]


class BundleSerializer(serializers.ModelSerializer):
    sw = serializers.CharField(source="title_sw")
    en = serializers.CharField(source="title_en")
    dsw = serializers.CharField(source="description_sw")
    den = serializers.CharField(source="description_en")
    it = serializers.SerializerMethodField()

    class Meta:
        model = Bundle
        fields = ["id", "sw", "en", "dsw", "den", "it"]

    def get_it(self, obj):
        rows = []
        for item in obj.items.select_related("product").all():
            rows.append(
                [
                    item.product.legacy_id,
                    item.quantity,
                    item.label_sw,
                    item.label_en,
                ]
            )
        return rows


class NewsletterSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterSubscriber
        fields = ["id", "email", "is_active", "created_at"]
        read_only_fields = ["id", "is_active", "created_at"]

    def validate_email(self, value):
        value = value.strip().lower()
        if NewsletterSubscriber.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Barua pepe hii tayari imesajiliwa.")
        return value


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=30)
    password = serializers.CharField(write_only=True, min_length=6)
    password2 = serializers.CharField(write_only=True, min_length=6)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(Q(username__iexact=value) | Q(email__iexact=value)).exists():
            raise serializers.ValidationError("Barua pepe hii tayari imetumika.")
        return value

    def validate_phone(self, value):
        value = value.strip()
        if Profile.objects.filter(phone=value).exists():
            raise serializers.ValidationError("Namba hii ya simu tayari imetumika.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Nenosiri hazifanani."})
        validate_password(attrs["password"])
        return attrs

    def create(self, validated_data):
        name = validated_data["name"].strip()
        parts = name.split(" ", 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""
        user = User.objects.create_user(
            username=validated_data["email"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=first_name,
            last_name=last_name,
        )
        Profile.objects.create(user=user, phone=validated_data["phone"])
        return user


class LoginSerializer(serializers.Serializer):
    login = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        login = attrs["login"].strip()
        user = User.objects.filter(
            Q(username__iexact=login) | Q(email__iexact=login)
        ).first()
        if user is None:
            profile = Profile.objects.filter(phone=login).select_related("user").first()
            if profile:
                user = profile.user
        if user is None:
            raise serializers.ValidationError("Taarifa za kuingia si sahihi.")
        authenticated = authenticate(
            request=self.context.get("request"),
            username=user.username,
            password=attrs["password"],
        )
        if authenticated is None:
            raise serializers.ValidationError("Taarifa za kuingia si sahihi.")
        attrs["user"] = authenticated
        return attrs


class ProfileSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(read_only=True)
    name = serializers.CharField()
    email = serializers.EmailField()
    phone = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)

    def to_representation(self, instance):
        user = instance.user
        return {
            "id": user.id,
            "username": user.username,
            "name": user.get_full_name() or user.first_name or user.username,
            "email": user.email,
            "phone": instance.phone,
            "city": instance.city,
            "address": instance.address,
        }

    def update(self, instance, validated_data):
        user = instance.user
        email = validated_data.get("email", user.email).strip().lower()
        if email and email != user.email:
            if User.objects.filter(
                Q(username__iexact=email) | Q(email__iexact=email)
            ).exclude(pk=user.pk).exists():
                raise serializers.ValidationError(
                    {"email": "Barua pepe hii tayari imetumika."}
                )
            user.email = email
            user.username = email
        name = validated_data.get("name")
        if name is not None:
            parts = name.strip().split(" ", 1)
            user.first_name = parts[0] if parts else ""
            user.last_name = parts[1] if len(parts) > 1 else ""
        user.save()

        phone = validated_data.get("phone")
        if phone is not None:
            phone = phone.strip()
            if (
                phone
                and Profile.objects.filter(phone=phone)
                .exclude(pk=instance.pk)
                .exists()
            ):
                raise serializers.ValidationError(
                    {"phone": "Namba hii ya simu tayari imetumika."}
                )
            instance.phone = phone
        instance.city = validated_data.get("city", instance.city)
        instance.address = validated_data.get("address", instance.address)
        instance.save()
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6)
    new_password2 = serializers.CharField(write_only=True, min_length=6)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["old_password"]):
            raise serializers.ValidationError(
                {"old_password": "Nenosiri la sasa si sahihi."}
            )
        if attrs["new_password"] != attrs["new_password2"]:
            raise serializers.ValidationError(
                {"new_password2": "Nenosiri mpya hazifanani."}
            )
        validate_password(attrs["new_password"], user=user)
        return attrs

    def save(self):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class OrderItemInputSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    qty = serializers.IntegerField(min_value=1, max_value=999)


class OrderCreateSerializer(serializers.Serializer):
    customer_name = serializers.CharField(max_length=200)
    phone = serializers.CharField(max_length=30)
    city = serializers.CharField(max_length=120)
    address = serializers.CharField(max_length=255)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = OrderItemInputSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Kikapu hakiwezi kuwa tupu.")
        ids = [row["id"] for row in value]
        products = Product.objects.filter(legacy_id__in=ids, is_active=True)
        found = {p.legacy_id for p in products}
        missing = [i for i in ids if i not in found]
        if missing:
            raise serializers.ValidationError(
                f"Bidhaa zifuatazo hazipatikani: {missing}"
            )
        return value

    def create(self, validated_data):
        request = self.context.get("request")
        rows = validated_data["items"]
        products = {
            p.legacy_id: p
            for p in Product.objects.filter(
                legacy_id__in=[r["id"] for r in rows], is_active=True
            )
        }
        subtotal = Decimal("0")
        total_qty = 0
        for row in rows:
            product = products[row["id"]]
            subtotal += product.price * row["qty"]
            total_qty += row["qty"]
        discount = Decimal("0")
        if total_qty >= 10:
            discount = (subtotal * Decimal("0.10")).quantize(Decimal("1"))
        total = subtotal - discount

        user = request.user if request and request.user.is_authenticated else None
        with transaction.atomic():
            order = Order.objects.create(
                user=user,
                customer_name=validated_data["customer_name"],
                phone=validated_data["phone"],
                city=validated_data["city"],
                address=validated_data["address"],
                notes=validated_data.get("notes", ""),
                subtotal=subtotal,
                discount=discount,
                total=total,
            )
            for row in rows:
                product = products[row["id"]]
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=row["qty"],
                    line_total=product.price * row["qty"],
                )
            Notification.objects.create(
                title=f"Oda mpya {order.number}",
                message=f"{order.customer_name} ({order.phone}) - TZS {total:,.0f}",
            )
        return order


class OrderItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(
        source="product.legacy_id", read_only=True, default=None
    )

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product_id",
            "product_name",
            "unit_price",
            "quantity",
            "line_total",
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    item_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "number",
            "customer_name",
            "phone",
            "city",
            "address",
            "notes",
            "subtotal",
            "discount",
            "total",
            "status",
            "item_count",
            "items",
            "created_at",
        ]
class ProductAdminWriteSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category"
    )
    category_name = serializers.CharField(source="category.name", read_only=True)
    subcategory_id = serializers.PrimaryKeyRelatedField(
        queryset=SubCategory.objects.all(),
        source="subcategory",
        required=False,
        allow_null=True,
    )
    subcategory_name = serializers.CharField(source="subcategory.name", read_only=True, default="")
    also_category_ids = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), many=True, required=False, source="also_categories"
    )
    remove_gallery = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False
    )
    gallery_images = serializers.ListField(
        child=serializers.ImageField(), write_only=True, required=False
    )
    gallery = serializers.SerializerMethodField(read_only=True)
    image = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Product
        fields = [
            "id", "legacy_id", "name", "name_en", "category_id", "category_name",
            "subcategory_id", "subcategory_name", "also_category_ids", "product_type",
            "price", "old_price", "from_price", "description", "description_en",
            "short_description", "short_description_en", "tag", "tag_en", "image",
            "gallery", "hidden", "is_statue", "in_stock", "stock_quantity", "is_active",
            "remove_gallery", "gallery_images",
        ]

    def get_gallery(self, obj):
        request = self.context.get("request")
        result = []
        for item in obj.gallery.all():
            url = item.image.url if item.image else ""
            if url and request is not None:
                url = request.build_absolute_uri(url)
            result.append({"id": item.id, "url": url})
        return result

    def create(self, validated_data):
        also = validated_data.pop("also_categories", [])
        gallery_images = validated_data.pop("gallery_images", [])
        validated_data.pop("remove_gallery", None)
        product = Product.objects.create(**validated_data)
        product.also_categories.set(also)
        for i, image in enumerate(gallery_images, start=1):
            ProductImage.objects.create(product=product, image=image, sort_order=i)
        return product

    def update(self, instance, validated_data):
        also = validated_data.pop("also_categories", None)
        gallery_images = validated_data.pop("gallery_images", [])
        remove_gallery = validated_data.pop("remove_gallery", [])
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if also is not None:
            instance.also_categories.set(also)
        if remove_gallery:
            instance.gallery.filter(id__in=remove_gallery).delete()
        start = (instance.gallery.order_by("-sort_order").first().sort_order + 1) if instance.gallery.exists() else 1
        for i, image in enumerate(gallery_images, start=start):
            ProductImage.objects.create(product=instance, image=image, sort_order=i)
        return instance


class CategoryAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "name_en", "slug", "sort_order", "show_in_menu"]


class SubCategoryAdminSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category"
    )
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = SubCategory
        fields = ["id", "name", "name_en", "category_id", "category_name", "sort_order"]


class TeamAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ["id", "sort_order", "cls", "sw", "en", "rel", "image"]


class BundleItemAdminSerializer(serializers.ModelSerializer):
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(), source="product"
    )
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = BundleItem
        fields = ["id", "product_id", "product_name", "quantity", "label_sw", "label_en"]


class BundleAdminSerializer(serializers.ModelSerializer):
    items = BundleItemAdminSerializer(many=True, required=False)

    class Meta:
        model = Bundle
        fields = ["id", "title_sw", "title_en", "description_sw", "description_en", "sort_order", "is_active", "items"]

    def create(self, validated_data):
        items = validated_data.pop("items", [])
        bundle = Bundle.objects.create(**validated_data)
        for item in items:
            BundleItem.objects.create(bundle=bundle, **item)
        return bundle

    def update(self, instance, validated_data):
        items = validated_data.pop("items", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if items is not None:
            instance.items.all().delete()
            for item in items:
                BundleItem.objects.create(bundle=instance, **item)
        return instance


class OrderAdminSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    item_count = serializers.IntegerField(read_only=True)
    user_display = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id", "number", "user", "user_display", "customer_name", "phone", "city",
            "address", "notes", "subtotal", "discount", "total", "status",
            "whatsapp_sent", "item_count", "items", "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "number", "user", "user_display", "customer_name", "phone", "city",
            "address", "notes", "subtotal", "discount", "total", "item_count", "items",
            "created_at", "updated_at",
        ]

    def get_user_display(self, obj):
        if not obj.user_id:
            return ""
        return obj.user.get_full_name() or obj.user.username


class NewsletterAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterSubscriber
        fields = ["id", "email", "is_active", "source", "created_at"]
        read_only_fields = ["id", "created_at"]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "is_read", "created_at"]


class UserAdminSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    order_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "name", "email", "phone", "city",
            "is_staff", "is_active", "date_joined", "last_login", "order_count",
        ]

    def get_name(self, obj):
        return obj.get_full_name() or obj.first_name or ""

    def get_phone(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.phone if profile else ""

    def get_city(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.city if profile else ""

    def get_order_count(self, obj):
        return getattr(obj, "orders_count", obj.orders.count())

