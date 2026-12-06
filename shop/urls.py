from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("products", views.ProductViewSet, basename="product")
router.register("categories", views.CategoryViewSet, basename="category")
router.register("teams", views.TeamViewSet, basename="team")
router.register("bundles", views.BundleViewSet, basename="bundle")
router.register("admin/products", views.ProductAdminViewSet, basename="admin-product")
router.register("admin/categories", views.CategoryAdminViewSet, basename="admin-category")
router.register("admin/subcategories", views.SubCategoryAdminViewSet, basename="admin-subcategory")
router.register("admin/teams", views.TeamAdminViewSet, basename="admin-team")
router.register("admin/bundles", views.BundleAdminViewSet, basename="admin-bundle")
router.register("admin/orders", views.OrderAdminViewSet, basename="admin-order")
router.register("admin/newsletter", views.NewsletterAdminViewSet, basename="admin-newsletter")
router.register("admin/notifications", views.NotificationAdminViewSet, basename="admin-notification")
router.register("admin/users", views.UserAdminViewSet, basename="admin-user")

urlpatterns = [
    path("", views.IndexView.as_view(), name="index"),
    path("api/", include(router.urls)),
    path("api/auth/register/", views.RegisterView.as_view(), name="auth-register"),
    path("api/auth/login/", views.LoginView.as_view(), name="auth-login"),
    path("api/auth/logout/", views.LogoutView.as_view(), name="auth-logout"),
    path("api/auth/profile/", views.ProfileView.as_view(), name="auth-profile"),
    path(
        "api/auth/change-password/",
        views.ChangePasswordView.as_view(),
        name="auth-change-password",
    ),
    path("api/newsletter/", views.NewsletterCreateView.as_view(), name="newsletter"),
    path("api/orders/", views.OrderListCreateView.as_view(), name="orders"),
    path(
        "api/orders/<str:number>/",
        views.OrderDetailView.as_view(),
        name="order-detail",
    ),
    path("api/health/", views.HealthView.as_view(), name="health"),
    path("api/admin/stats/", views.AdminStatsView.as_view(), name="admin-stats"),
    path("dashboard/login/", views.AdminLoginView.as_view(), name="dashboard-login"),
    path("dashboard/logout/", views.AdminLogoutView.as_view(), name="dashboard-logout"),
    path("dashboard/unlock/", views.AdminUnlockView.as_view(), name="dashboard-unlock"),
    path("dashboard/", views.AdminDashboardView.as_view(), name="dashboard"),
]
