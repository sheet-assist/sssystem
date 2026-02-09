from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

# Scrapper Views
from scrapper import views as scraper_views

# Accounts Views
from accounts.views import (
    UserLoginView,
    UserLogoutView,
    register_view,
    dashboard
)

urlpatterns = [

    # Root Redirect
    path('', RedirectView.as_view(url='login/', permanent=False)),

    # Django Admin
    path('admin/', admin.site.urls),

    # ================= SCRAPPER =================
    path("scraper/", scraper_views.scraper_page, name="scraper-page"),
    path("run-miami-scraper/", scraper_views.start_miami_scraper, name="start_miami_scraper"),

    path("miami-auctions/", scraper_views.MiamiAuctionListView.as_view(), name="miami_auction_list"),
    path("miami-auctions/<int:pk>/edit/", scraper_views.MiamiAuctionUpdateView.as_view(), name="miami_auction_edit"),
    path("miami-auctions/<int:pk>/delete/", scraper_views.MiamiAuctionDeleteView.as_view(), name="miami_auction_delete"),

    path("ajax/counties/", scraper_views.get_counties_by_state, name='get_counties_by_state'),
    path("ajax/counties_url/", scraper_views.get_counties_url, name='get_counties_url'),

    path("counties/", scraper_views.county_manage, name="county_manage"),
    path("sync-miami-csv/", scraper_views.sync_miami_csv, name="sync_miami_csv"),
    path("download-miami-csv/", scraper_views.download_miami_csv, name="download_miami_csv"),
    path("assign-miami-auction/", scraper_views.assign_miami_auction, name="assign_miami_auction"),

    # ================= ACCOUNTS =================
    path("login/", UserLoginView.as_view(), name="login"),
    path("logout/", UserLogoutView.as_view(), name="logout"),
    path("register/", register_view, name="register"),
    path("dashboard/", dashboard, name="dashboard"),

    # Accounts Sub URLs (Manage Users etc.)
    path("accounts/", include("accounts.urls")),
]
