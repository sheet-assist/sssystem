from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from .forms import RegisterForm
from .models import User


# ======================================
# LOGIN
# ======================================
class UserLoginView(LoginView):
    template_name = "accounts/login.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("dashboard")
        return super().dispatch(request, *args, **kwargs)


# ======================================
# LOGOUT
# ======================================
class UserLogoutView(LogoutView):
    pass


# ======================================
# REGISTER
# ======================================
def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("miami_auction_list")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


# ======================================
# DASHBOARD
# ======================================
@login_required
def dashboard(request):
    return render(request, "accounts/dashboard.html")


# ======================================
# MANAGE USERS
# ======================================
@login_required
def manage_users(request):

    if request.user.role != "ADMIN":
        return redirect("dashboard")

    users = User.objects.all()

    return render(request, "accounts/manage_users.html", {
        "users": users
    })


# ======================================
# TOGGLE USER ACTIVE
# ======================================
from django.contrib import messages
from django.shortcuts import get_object_or_404

@require_POST
@login_required
def toggle_user_active(request, user_id):

    if not request.user.is_superuser:
        messages.error(request, "Only admin can change user status.")
        return redirect("dashboard")

    user = get_object_or_404(User, id=user_id)

    # Prevent admin disabling themselves
    if user == request.user:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect("manage_users")

    user.is_active = not user.is_active
    user.save()

    if user.is_active:
        messages.success(request, f"{user.username} activated.")
    else:
        messages.warning(request, f"{user.username} deactivated.")

    return redirect("manage_users")




# ======================================
# EDIT USER (Placeholder – build form later)
# ======================================
@login_required
def edit_user(request, user_id):

    if request.user.role != "ADMIN":
        return redirect("dashboard")

    # Placeholder for future edit form
    return redirect("manage_users")


# ======================================
# DELETE USER
# ======================================
@login_required
def delete_user(request, user_id):

    if request.user.role != "ADMIN":
        return redirect("dashboard")

    user = get_object_or_404(User, id=user_id)

    # Prevent deleting yourself
    if user != request.user:
        user.delete()

    return redirect("manage_users")
