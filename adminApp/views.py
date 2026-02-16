from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from decimal import Decimal
from users.models import Deposit

from users.models import *
from django.db import transaction

from django.contrib.auth import login, logout, authenticate

from .forms import AdminSignUpForm, AdminLoginForm


# Vérifier si l'utilisateur est admin
def admin_required(user):
    return user.is_active and user.is_superuser

# -----------------------------
# ADMIN INSCRIPTION
# -----------------------------
def admin_signup(request):
    if request.method == "POST":
        form = AdminSignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_staff = True
            user.is_superuser = True
            user.save()
            messages.success(request, "Admin account created successfully!")
            login(request, user)
            return redirect("admin_dashboard")
    else:
        form = AdminSignUpForm()
    return render(request, "adminapp/admin_signup.html", {"form": form})

# -----------------------------
# ADMIN LOGIN
# -----------------------------
def admin_login(request):
    if request.method == "POST":
        form = AdminLoginForm(request, data=request.POST)
        if form.is_valid():
            phone = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")
            user = authenticate(request, phone=phone, password=password)
            if user is not None and user.is_superuser:
                login(request, user)
                return redirect("admin_dashboard")
            else:
                messages.error(request, "Invalid credentials or not an admin")
    else:
        form = AdminLoginForm()
    return render(request, "adminapp/admin_login.html", {"form": form})

# -----------------------------
# ADMIN LOGOUT
# -----------------------------
@login_required
def admin_logout(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("admin_login")











# -------------------------------
# DASHBOARD ADMIN
# -------------------------------
@login_required
@user_passes_test(admin_required)
def dashboard(request):
    users_count = CustomUser.objects.count()
    total_main_balance = CustomUser.objects.aggregate(total=models.Sum('main_balance'))['total'] or 0
    total_withdraw_balance = CustomUser.objects.aggregate(total=models.Sum('withdraw_balance'))['total'] or 0
    pending_withdrawals = Withdrawal.objects.filter(status="PENDING").count()
    completed_withdrawals = Withdrawal.objects.filter(status="COMPLETED").count()

    context = {
        "total_users": users_count,
        "total_main_balance": total_main_balance,
        "total_withdraw_balance": total_withdraw_balance,
        "pending_withdrawals": pending_withdrawals,
        "completed_withdrawals": completed_withdrawals,
    }
    return render(request, "adminapp/dashboard.html", context)

# -------------------------------
# GESTION UTILISATEURS
# -------------------------------
@login_required
@user_passes_test(admin_required)
def manage_users(request):
    users = CustomUser.objects.all().order_by('-id')
    return render(request, "adminapp/users.html", {"users": users})


# -------------------------------
# GESTION DEPOTS
# -------------------------------
@login_required
@user_passes_test(admin_required)
def manage_deposits(request):
    deposits = Deposit.objects.all().order_by("-created_at")

    return render(request, "adminapp/manage_deposits.html", {
        "deposits": deposits
    })

@login_required
@user_passes_test(admin_required)
def confirm_deposit(request, deposit_id):

    deposit = get_object_or_404(Deposit, id=deposit_id)

    with transaction.atomic():

        if deposit.status != "PENDING":
            messages.error(request, "Deposit already processed")
            return redirect("manage_deposits")

        user = deposit.user

        # Crédit compte principal
        user.main_balance += deposit.amount
        user.save()

        deposit.status = "COMPLETED"
        deposit.save()

    messages.success(
        request,
        f"Deposit {deposit.id} confirmed. User balance updated."
    )

    return redirect("manage_deposits")



@login_required
@user_passes_test(admin_required)
def reject_deposit(request, deposit_id):

    deposit = get_object_or_404(Deposit, id=deposit_id)

    if deposit.status == "PENDING":
        deposit.status = "REJECTED"
        deposit.save()
        messages.info(request, f"Deposit {deposit.id} rejected")

    return redirect("manage_deposits")




# -------------------------------
# GESTION RETRAITS
# -------------------------------
@login_required
@user_passes_test(admin_required)
def manage_withdrawals(request):

    withdrawals = Withdrawal.objects.all().order_by("-created_at")

    return render(request, "adminapp/manage_withdrawals.html", {
        "withdrawals": withdrawals
    })


@login_required
@user_passes_test(admin_required)
def confirm_withdrawal(request, withdrawal_id):

    withdrawal = get_object_or_404(Withdrawal, id=withdrawal_id)

    with transaction.atomic():

        if withdrawal.status != "PENDING":
            messages.error(request, "Withdrawal already processed")
            return redirect("manage_withdrawals")

        # Admin confirme que le paiement manuel est fait
        withdrawal.status = "COMPLETED"
        withdrawal.save()

    messages.success(
        request,
        f"Withdrawal {withdrawal.id} marked as COMPLETED"
    )

    return redirect("manage_withdrawals")




@login_required
@user_passes_test(admin_required)
def reject_withdrawal(request, withdrawal_id):

    withdrawal = get_object_or_404(Withdrawal, id=withdrawal_id)

    with transaction.atomic():

        if withdrawal.status != "PENDING":
            messages.error(request, "Already processed")
            return redirect("manage_withdrawals")

        user = withdrawal.user

        # Rembourser le solde au user
        user.withdraw_balance += withdrawal.amount
        user.save()

        withdrawal.status = "REJECTED"
        withdrawal.save()

    messages.success(request, "Withdrawal rejected and refunded")

    return redirect("manage_withdrawals")



# -------------------------------
# GESTION TACHES
# -------------------------------
@login_required
@user_passes_test(admin_required)
def manage_tasks(request):
    users = CustomUser.objects.filter(task_level__gt=0).order_by('-id')
    return render(request, "adminapp/manage_tasks.html", {"users": users})

@login_required
@user_passes_test(admin_required)
def force_reward(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id)
    user.process_daily_reward()
    messages.success(request, f"Daily reward processed for {user.phone}")
    return redirect("manage_tasks")
