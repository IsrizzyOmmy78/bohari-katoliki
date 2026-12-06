import json

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db import connection
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.generic import TemplateView
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (Bundle, Category, NewsletterSubscriber, Notification, Order, Product, Profile, SubCategory, Team)
from .serializers import (
    BundleAdminSerializer,
    BundleSerializer,
    CategoryAdminSerializer,
    CategorySerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    NewsletterAdminSerializer,
    NewsletterSerializer,
    NotificationSerializer,
    OrderAdminSerializer,
    OrderCreateSerializer,
    OrderSerializer,
    ProductAdminWriteSerializer,
    ProductSerializer,
    ProfileSerializer,
    RegisterSerializer,
    SubCategoryAdminSerializer,
    TeamAdminSerializer,
    TeamSerializer,
    UserAdminSerializer,
)

User = get_user_model()


def safe_json(data):
    """Serialize to JSON safely for inline <script> injection."""
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


class IndexView(TemplateView):
    template_name = "index.html"

    @method_decorator(ensure_csrf_cookie)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        request = self.request

        products = (
            Product.objects.filter(is_active=True)
            .select_related("category", "subcategory")
            .prefetch_related("also_categories", "gallery")
            .order_by("legacy_id")
        )
        product_data = ProductSerializer(
            products, many=True, context={"request": request}
        ).data

        teams = Team.objects.all()
        team_data = TeamSerializer(
            teams, many=True, context={"request": request}
        ).data
        teams_legacy = [
            {
                "cls": t.get("cls", ""),
                "sw": t.get("sw") or {},
                "en": t.get("en") or {},
                "rel": t.get("rel", ""),
            }
            for t in team_data
        ]
        team_images = [t.get("image", "") for t in team_data]

        bundles = Bundle.objects.filter(is_active=True).prefetch_related(
            "items__product"
        )
        bundle_data = BundleSerializer(bundles, many=True).data

        context.update(
            {
                "products_json": safe_json(product_data),
                "teams_json": safe_json(teams_legacy),
                "team_images_json": safe_json(team_images),
                "bundles_json": safe_json(bundle_data),
                "whatsapp_number": getattr(
                    settings, "BOHARI_WHATSAPP_NUMBER", "255714840566"
                ),
            }
        )
        return context


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    lookup_field = "legacy_id"
    lookup_value_regex = "[0-9]+"
    search_fields = ["name", "name_en", "description", "description_en", "tag", "tag_en"]
    ordering_fields = ["price", "legacy_id", "created_at", "name"]

    def get_queryset(self):
        qs = (
            Product.objects.filter(is_active=True)
            .select_related("category", "subcategory")
            .prefetch_related("also_categories", "gallery")
        )
        params = self.request.query_params
        category = params.get("category")
        sub = params.get("sub")
        product_type = params.get("type")
        search = params.get("q") or params.get("search")
        hidden = params.get("hidden")
        in_stock = params.get("in_stock")

        if category and category != "All":
            qs = qs.filter(category__name=category)
        if sub:
            qs = qs.filter(subcategory__name=sub)
        if product_type:
            qs = qs.filter(product_type=product_type)
        if hidden is None:
            qs = qs.filter(hidden=False)
        elif hidden.lower() in {"0", "false", "no"}:
            qs = qs.filter(hidden=False)
        elif hidden.lower() in {"1", "true", "yes"}:
            qs = qs.filter(hidden=True)
        if in_stock in {"1", "true", "yes"}:
            qs = qs.filter(in_stock=True)
        if search:
            from django.db.models import Q

            qs = qs.filter(
                Q(name__icontains=search)
                | Q(name_en__icontains=search)
                | Q(description__icontains=search)
                | Q(description_en__icontains=search)
                | Q(tag__icontains=search)
                | Q(tag_en__icontains=search)
                | Q(category__name__icontains=search)
            )
        return qs.order_by("legacy_id")


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"


class TeamViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Team.objects.all()
    serializer_class = TeamSerializer
    permission_classes = [AllowAny]


class BundleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Bundle.objects.filter(is_active=True).prefetch_related("items__product")
    serializer_class = BundleSerializer
    permission_classes = [AllowAny]


class NewsletterCreateView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = NewsletterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        subscriber = serializer.save()
        return Response(
            {
                "id": subscriber.id,
                "email": subscriber.email,
                "message": "Asante! Umefanikiwa kujiandikisha kupata taarifa.",
            },
            status=status.HTTP_201_CREATED,
        )


def _user_payload(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return {
        "id": user.id,
        "username": user.username,
        "name": user.get_full_name() or user.first_name or user.username,
        "email": user.email,
        "phone": profile.phone,
        "city": profile.city,
        "address": profile.address,
    }


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user": _user_payload(user),
                "message": "Akaunti yako imefunguliwa kwa mafanikio.",
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user": _user_payload(user),
                "message": "Umeingia kwa mafanikio.",
            }
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({"message": "Umetoka kwa mafanikio."})


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        return profile

    def get(self, request):
        profile = self.get_object(request)
        return Response(ProfileSerializer(profile).data)

    def patch(self, request):
        profile = self.get_object(request)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def put(self, request):
        return self.patch(request)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"message": "Nenosiri limebadilishwa kwa mafanikio."})


class OrderListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request):
        qs = Order.objects.prefetch_related("items")
        if not request.user.is_staff:
            qs = qs.filter(user=request.user)
        serializer = OrderSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = OrderCreateSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(
            {
                "order": OrderSerializer(order).data,
                "message": "Oda yako imepokelewa. Tafadhali thibitisha kupitia WhatsApp.",
            },
            status=status.HTTP_201_CREATED,
        )


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, number):
        qs = Order.objects.prefetch_related("items")
        if not request.user.is_staff:
            qs = qs.filter(user=request.user)
        order = get_object_or_404(qs, number=number)
        return Response(OrderSerializer(order).data)


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception as exc:  # pragma: no cover
            db_ok = False
            return JsonResponse(
                {"status": "error", "database": str(exc)}, status=500
            )
        return Response(
            {
                "status": "ok",
                "database": "connected",
                "engine": connection.vendor,
                "products": Product.objects.count(),
            }
        )

# ---------------------------------------------------------------------------
# Admin panel API (staff only)
# ---------------------------------------------------------------------------


class ProductAdminViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all().select_related("category", "subcategory").prefetch_related("also_categories", "gallery")
    serializer_class = ProductAdminWriteSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "name_en", "legacy_id", "tag"]

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx


class CategoryAdminViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategoryAdminSerializer
    permission_classes = [IsAdminUser]


class SubCategoryAdminViewSet(viewsets.ModelViewSet):
    queryset = SubCategory.objects.all().select_related("category")
    serializer_class = SubCategoryAdminSerializer
    permission_classes = [IsAdminUser]


class TeamAdminViewSet(viewsets.ModelViewSet):
    queryset = Team.objects.all()
    serializer_class = TeamAdminSerializer
    permission_classes = [IsAdminUser]

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx


class BundleAdminViewSet(viewsets.ModelViewSet):
    queryset = Bundle.objects.all().prefetch_related("items__product")
    serializer_class = BundleAdminSerializer
    permission_classes = [IsAdminUser]


class OrderAdminViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Order.objects.all().prefetch_related("items").select_related("user")
    serializer_class = OrderAdminSerializer
    permission_classes = [IsAdminUser]

    @action(detail=True, methods=["patch"], url_path="status")
    def update_status(self, request, pk=None):
        order = self.get_object()
        status_value = request.data.get("status")
        if status_value not in dict(Order.STATUS_CHOICES):
            return Response({"status": "Invalid status."}, status=status.HTTP_400_BAD_REQUEST)
        order.status = status_value
        order.save(update_fields=["status"])
        return Response(OrderAdminSerializer(order).data)

    @action(detail=True, methods=["patch"], url_path="whatsapp")
    def toggle_whatsapp(self, request, pk=None):
        order = self.get_object()
        value = request.data.get("whatsapp_sent")
        order.whatsapp_sent = str(value).lower() in {"1", "true", "yes", "on"}
        order.save(update_fields=["whatsapp_sent"])
        return Response(OrderAdminSerializer(order).data)


class NewsletterAdminViewSet(viewsets.ModelViewSet):
    queryset = NewsletterSubscriber.objects.all()
    serializer_class = NewsletterAdminSerializer
    permission_classes = [IsAdminUser]


class NotificationAdminViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAdminUser]

    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        updated = Notification.objects.filter(is_read=False).update(is_read=True)
        return Response({"updated": updated})


class UserAdminViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "patch", "head", "options"]
    queryset = User.objects.all().annotate(orders_count=Count("orders"))
    serializer_class = UserAdminSerializer
    permission_classes = [IsAdminUser]

    def partial_update(self, request, *args, **kwargs):
        user = self.get_object()
        for field in ["is_staff", "is_active"]:
            if field in request.data:
                setattr(user, field, bool(request.data[field]))
        user.save(update_fields=[f for f in ["is_staff", "is_active"] if f in request.data])
        return Response(UserAdminSerializer(user).data)


class AdminStatsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        revenue = Order.objects.exclude(status=Order.STATUS_CANCELLED).aggregate(total=Sum("total"))["total"] or 0
        return Response({
            "products": Product.objects.count(),
            "categories": Category.objects.count(),
            "subcategories": SubCategory.objects.count(),
            "teams": Team.objects.count(),
            "bundles": Bundle.objects.count(),
            "orders": Order.objects.count(),
            "pending_orders": Order.objects.filter(status=Order.STATUS_PENDING).count(),
            "users": User.objects.count(),
            "newsletter": NewsletterSubscriber.objects.count(),
            "unread_notifications": Notification.objects.filter(is_read=False).count(),
            "revenue": revenue,
            "recent_orders": OrderSerializer(
                Order.objects.order_by("-created_at")[:8], many=True
            ).data,
        })

class AdminDashboardView(TemplateView):
    template_name = "dashboard.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('dashboard-login')}?next={request.get_full_path()}")
        if not request.user.is_staff:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["admin_name"] = self.request.user.get_full_name() or self.request.user.username
        return context


class AdminLoginView(View):
    template_name = "dashboard_login.html"

    def _safe_next(self, request):
        nxt = request.POST.get("next") or request.GET.get("next") or ""
        if nxt and nxt.startswith("/") and not nxt.startswith("//"):
            return nxt
        return reverse("dashboard")

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect(self._safe_next(request))
        return render(request, self.template_name, {"next": request.GET.get("next", "")})

    def post(self, request, *args, **kwargs):
        identifier = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        username = identifier
        if "@" in identifier:
            match = User.objects.filter(email__iexact=identifier).order_by("id").first()
            if match is not None:
                username = match.get_username()
        user = authenticate(request, username=username, password=password)
        if user is None:
            return render(
                request,
                self.template_name,
                {"next": request.POST.get("next", ""), "error": "Jina la mtumiaji/barua pepe au nenosiri si sahihi. Jaribu tena."},
                status=400,
            )
        if not user.is_staff:
            return render(
                request,
                self.template_name,
                {"next": request.POST.get("next", ""), "error": "Akaunti hii haina ruhusa ya kuingia dashibodi."},
                status=403,
            )
        login(request, user)
        return redirect(self._safe_next(request))


class AdminLogoutView(View):
    def _logout(self, request):
        logout(request)
        return redirect("dashboard-login")

    def get(self, request, *args, **kwargs):
        return self._logout(request)

    def post(self, request, *args, **kwargs):
        return self._logout(request)


class AdminUnlockView(View):
    """Password gate behind the storefront footer Admin link."""

    def post(self, request, *args, **kwargs):
        password = request.POST.get("password") or ""
        if not password:
            return JsonResponse({"ok": False, "error": "Weka nenosiri."}, status=400)
        for staff in User.objects.filter(is_staff=True, is_active=True)[:100]:
            user = authenticate(request, username=staff.get_username(), password=password)
            if user is not None and user.is_staff:
                login(request, user)
                return JsonResponse({"ok": True, "redirect": reverse("dashboard")})
        return JsonResponse({"ok": False, "error": "Nenosiri si sahihi."}, status=400)




