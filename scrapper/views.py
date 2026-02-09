from django.http import JsonResponse, FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.conf import settings
import time
import threading
import os
from datetime import datetime
from django.db.models import Q
from services.import_auctions import import_miami_auctions_from_csv
from .scrape import run_auctions
from django.views.decorators.http import require_POST

from django.views.generic import ListView
from .models import MiamiAuction, County, State, AuctionNote, ActivityLog
from django.contrib import messages
from django.views.generic import UpdateView
from django.urls import reverse_lazy
from .forms import MiamiAuctionForm
from django.views.generic import DeleteView

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import get_user_model

User = get_user_model()


CSV_FILE = os.path.join(settings.BASE_DIR, "miami_auctions.csv")
CSV_WAIT_TIMEOUT = 900
CSV_POLL_INTERVAL = 3



class MiamiAuctionDeleteView(LoginRequiredMixin, DeleteView):
    model = MiamiAuction
    template_name = "miami_auction/auction_confirm_delete.html"
    success_url = reverse_lazy("miami_auction_list")

class MiamiAuctionUpdateView(LoginRequiredMixin, UpdateView):
    model = MiamiAuction
    form_class = MiamiAuctionForm
    template_name = "miami_auction/auction_edit.html"
    success_url = reverse_lazy("miami_auction_list")
class MiamiAuctionListView(LoginRequiredMixin, ListView):
    model = MiamiAuction
    template_name = "miami_auction/auction_list.html"
    context_object_name = "auctions"
    paginate_by = 10
    ordering = ["-auction_date", "-created_at"]

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .select_related("assigned_to")   # 🚀 performance
        )

        auction_date = self.request.GET.get("auction_date")
        status = self.request.GET.get("status")
        county = self.request.GET.get("county")

        if auction_date:
            try:
                qs = qs.filter(
                    auction_date=datetime.strptime(
                        auction_date, "%Y-%m-%d"
                    ).date()
                )
            except ValueError:
                pass

        if status:
            qs = qs.filter(auction_status__iexact=status)

        if county:
            qs = qs.filter(county__iexact=county)

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # -------------------------------
        # Filters (retain selected values)
        # -------------------------------
        context["selected_date"] = self.request.GET.get("auction_date", "")
        context["selected_status"] = self.request.GET.get("status", "")
        context["selected_county"] = self.request.GET.get("county", "")

        # -------------------------------
        # Dropdown data
        # -------------------------------
        context["status_list"] = (
            MiamiAuction.objects
            .exclude(auction_status="")
            .values_list("auction_status", flat=True)
            .distinct()
            .order_by("auction_status")
        )

        context["county_list"] = (
            MiamiAuction.objects
            .exclude(county="")
            .values_list("county", flat=True)
            .distinct()
            .order_by("county")
        )

        # -------------------------------
        # Users for assignment dropdown
        # -------------------------------
        context["users"] = User.objects.filter(is_active=True).order_by("username")

        # -------------------------------
        # Preserve filters during pagination
        # -------------------------------
        query_params = self.request.GET.copy()
        query_params.pop("page", None)
        context["query_string"] = query_params.urlencode()

        return context

def get_counties_by_state(request):
    state_id = request.GET.get('state_id')

    counties = County.objects.filter(
        state_id=state_id,
        is_active=True
    ).order_by('name')

    data = [
        {'id': c.id, 'name': c.name}
        for c in counties
    ]

    return JsonResponse(data, safe=False)


def get_counties_url(request):
    state_id = request.GET.get('state_id')

    counties = County.objects.filter(
        state_id=state_id,
        is_active=True,
        base_url__gt=''
    ).order_by('name')

    data = [
        {'id': c.id, 'name': c.name}
        for c in counties
    ]

    return JsonResponse(data, safe=False)

def scraper_page(request):
    states = (
        State.objects
        .filter(
            counties__is_active=True
        )
        .filter(
            counties__base_url__gt=''
        )
        .distinct()
        .order_by('name')
    )

    return render(request, "run_scraper.html", {"states": states})


# def start_miami_scraper(request):
#     if request.method != "POST":
#         return JsonResponse({"error": "POST only"}, status=405)

#     # try:
#         # ---------------------------
#         # 1️⃣ Read values from UI
#         # ---------------------------
#     print(request.POST)
#     state_id = request.POST.get("state")
#     county_id = request.POST.get("county")
#     start_date_str = request.POST.get("start_date")
#     end_date_str = request.POST.get("end_date")

#     if not all([state_id, county_id, start_date_str, end_date_str]):
#         return JsonResponse(
#             {"error": "Missing required fields"},
#             status=400
#         )

#     start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
#     end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()

#     # ---------------------------
#     # 2️⃣ Fetch county from DB
#     # ---------------------------
#     state = State.objects.filter(
#         id=state_id
#     ).first()
#     county = County.objects.filter(
#         id=county_id,
#         state_id=state_id,
#         is_active=True
#     ).first()

#     if not county:
#         return JsonResponse(
#             {"error": "Invalid county selection"},
#             status=400
#         )

#     base_url = county.base_url

#     # ---------------------------
#     # 3️⃣ Remove old CSV
#     # ---------------------------
#     if os.path.exists(CSV_FILE):
#         os.remove(CSV_FILE)

#     # ---------------------------
#     # 4️⃣ Start scraper thread
#     # ---------------------------
#     thread = threading.Thread(
#         target=run_auctions,
#         args=(start_date, end_date, base_url,  state.code,county.name),
#         daemon=True
#     )
#     thread.start()

#     # ---------------------------
#     # 5️⃣ Wait for CSV
#     # ---------------------------
#     start_time = time.time()
#     while not os.path.exists(CSV_FILE):
#         if time.time() - start_time > CSV_WAIT_TIMEOUT:
#             return JsonResponse(
#                 {"error": "Timeout waiting for CSV"},
#                 status=500
#             )
#         time.sleep(CSV_POLL_INTERVAL)

#     # ---------------------------
#     # 6️⃣ Import CSV
#     # ---------------------------
#     result = import_miami_auctions_from_csv(CSV_FILE)

#     return JsonResponse({
#         "status": "completed",
#         "state": state,
#         "county": county.name,
#         "start_date": start_date_str,
#         "end_date": end_date_str,
#         "import_result": result
#     })

#     # except Exception as e:
#     #     return JsonResponse(
#     #         {"error": "Scraper failed", "details": str(e)},
#     #         status=500
#     #     )



def county_manage(request):
    edit_county = None

    if 'edit' in request.GET:
        edit_county = get_object_or_404(County, id=request.GET.get('edit'))

    if request.method == 'POST':
        county_id = request.POST.get('county_id')
        state_id = request.POST['state']
        # name = request.POST['name']
        base_url = request.POST['base_url']
        print(base_url)
        is_active = 'is_active' in request.POST

        # state = get_object_or_404(State, id=state_id)
        print(county_id)
        if county_id:
            county = get_object_or_404(County, id=county_id)
            # county.state = state
            # county.name = name
            county.base_url = base_url
            county.is_active = is_active
            county.save()
            messages.success(request, "County updated successfully")
        # else:
        #     County.objects.create(
        #         state=state,
        #         # name=name,
        #         base_url=base_url,
        #         is_active=is_active
        #     )
        #     messages.success(request, "County added successfully")

        return redirect('county_manage')

    return render(request, 'county_manage.html', {
        # 'county_list' : County.objects.select_related('state').exclude(base_url=''),
        'counties': County.objects.select_related('state').all(),
        'states': State.objects.all().order_by('name'),
        'edit_county': edit_county
    })





@require_POST
def start_miami_scraper(request):
    try:
        state_id = request.POST.get("state")
        county_id = request.POST.get("county")
        start_date = request.POST.get("start_date")
        end_date = request.POST.get("end_date")

        if not all([state_id, county_id, start_date, end_date]):
            return JsonResponse({"error": "Missing required fields"}, status=400)

        state = State.objects.get(id=state_id)
        county = County.objects.get(id=county_id, state=state, is_active=True)

        # Remove old CSV
        if os.path.exists(CSV_FILE):
            os.remove(CSV_FILE)

        # Start scraper thread
        thread = threading.Thread(
            target=run_auctions,
            args=(
                datetime.strptime(start_date, "%Y-%m-%d").date(),
                datetime.strptime(end_date, "%Y-%m-%d").date(),
                county.base_url,
                state.code,
                county.name,
            ),
            daemon=True
        )
        thread.start()

        return JsonResponse({
            "status": "started",
            "message": "Scraper started successfully"
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# --------------------------------------
# MANUAL CSV IMPORT (SYNC)
# --------------------------------------
# @require_POST
def sync_miami_csv(request):


    print("SYNC called")
    print("CSV_FILE =", CSV_FILE)
    print("Exists =", os.path.exists(CSV_FILE))

    if not os.path.exists(CSV_FILE):
        return JsonResponse(
            {"error": "CSV not found. Run scraper first."},
            status=400
        )
    print("runninnng.")
    # try:
    result = import_miami_auctions_from_csv(CSV_FILE)

    return JsonResponse({
        "status": "completed",
        "import_result": result
    })

    # except Exception as e:
    #     return JsonResponse({"error": str(e)}, status=500)


# --------------------------------------
# DOWNLOAD CSV
# --------------------------------------
def download_miami_csv(request):
    if not os.path.exists(CSV_FILE):
        return JsonResponse({"error": "CSV not found"}, status=404)

    return FileResponse(
        open(CSV_FILE, "rb"),
        as_attachment=True,
        filename="miami_auctions.csv"
    )




@require_POST
@login_required
def assign_miami_auction(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)

    auction_id = request.POST.get("auction_id")
    user_id = request.POST.get("user_id")

    auction = MiamiAuction.objects.filter(id=auction_id).first()
    if not auction:
        return JsonResponse({"error": "Auction not found"}, status=404)

    previous = auction.assigned_to.username if auction.assigned_to else None

    if user_id:
        user = User.objects.filter(id=user_id).first()
        auction.assigned_to = user
    else:
        auction.assigned_to = None

    auction.save()

    # record audit
    ActivityLog.objects.create(
        auction=auction,
        actor=request.user,
        action="assign",
        diff={"previous_assigned_to": previous, "new_assigned_to": auction.assigned_to.username if auction.assigned_to else None},
    )

    return JsonResponse({
        "success": True,
        "assigned_to": auction.assigned_to.username if auction.assigned_to else ""
    })


@login_required
def add_auction_note(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)

    auction_id = request.POST.get("auction_id")
    body = request.POST.get("body", "").strip()

    auction = MiamiAuction.objects.filter(id=auction_id).first()
    if not auction:
        return JsonResponse({"error": "Auction not found"}, status=404)

    if not body:
        return JsonResponse({"error": "Note body required"}, status=400)

    note = AuctionNote.objects.create(
        auction=auction,
        author=request.user,
        body=body
    )

    ActivityLog.objects.create(
        auction=auction,
        actor=request.user,
        action="note:create",
        diff={"note_id": note.id}
    )

    return JsonResponse({"success": True, "note_id": note.id})
@login_required
def miami_auction_detail(request, pk):
    auction = get_object_or_404(MiamiAuction, pk=pk)
    users = User.objects.filter(is_active=True).order_by("username")
    return render(request, "miami_auction/auction_detail.html", {
        "auction": auction,
        "users": users,
    })
def start_miami_scraper(request):
    pass