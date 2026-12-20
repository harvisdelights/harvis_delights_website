from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import dashboard, views
router = DefaultRouter()
router.register("products", views.ProductViewSet, basename="api-product")
router.register("categories", views.CategoryViewSet, basename="api-category")
urlpatterns = [
    path("admin-dashboard/login/", dashboard.dashboard_login, name="admin_dashboard_login"),
    path("admin-dashboard/logout/", dashboard.dashboard_logout, name="admin_dashboard_logout"),
    path("admin-dashboard/", dashboard.dashboard_home, name="admin_dashboard_home"),
    path("admin-dashboard/upload/", dashboard.dashboard_upload, name="admin_dashboard_upload"),
    path("admin-dashboard/orders/", dashboard.dashboard_orders, name="admin_dashboard_orders"),
    path("admin-dashboard/returns/", dashboard.dashboard_returns, name="admin_dashboard_returns"),
    path("admin-dashboard/settlements/", dashboard.dashboard_settlements, name="admin_dashboard_settlements"),
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("login/", views.customer_login, name="login"),
    path("signup/", views.signup, name="signup"),
    path("logout/", views.customer_logout, name="logout"),
    path("account/", views.account, name="account"),
    path("password-recovery/", views.CustomerPasswordResetView.as_view(), name="password_recovery"),
    path("password-recovery/done/", views.CustomerPasswordResetDoneView.as_view(), name="password_reset_done"),
    path("password-reset/<uidb64>/<token>/", views.CustomerPasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("password-reset/complete/", views.CustomerPasswordResetCompleteView.as_view(), name="password_reset_complete"),
    path("password-change/", views.CustomerPasswordChangeView.as_view(), name="password_change"),
    path("checkout/", views.checkout, name="checkout"),
    path("cart/merge/", views.cart_merge, name="cart_merge"),
    path("cart/mutate/", views.cart_mutate, name="cart_mutate"),
    path("cart-review/", views.cart_review, name="cart_review"),
    path("shipping-estimate/", views.shipping_estimate, name="shipping_estimate"),
    path("orders/<str:number>/", views.order_confirmation, name="order_confirmation"),
    path("orders/<str:number>/payment/start/", views.payment_start, name="payment_start"),
    path("orders/<str:number>/payment/verify/", views.payment_verify, name="payment_verify"),
    path("payments/razorpay/webhook/", views.razorpay_webhook, name="razorpay_webhook"),
    path("products/", views.products, name="products"),
    path("orders/<str:number>/items/<int:item_id>/review/", views.order_item_review_create, name="order_item_review_create"),
    path("products/<slug:slug>/", views.product_detail, name="product_detail"),
    path("api/", include(router.urls)),
]
