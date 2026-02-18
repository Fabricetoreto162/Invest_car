from decimal import Decimal
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password

from django.db import transaction
from django.contrib.auth.hashers import check_password
from django.contrib import messages
import phonenumbers
from django.utils import timezone
from phonenumbers import NumberParseException

from django.db import models

from users.models import CustomUser, Deposit, Withdrawal

User = get_user_model()





# ==========================
# INSCRIPTION
# ==========================
def inscription_view(request):
    # Récupérer la langue active depuis la session
    current_language = request.session.get('language', 'fr')

    if request.method == "POST":
        phone = request.POST.get("phone")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")

        if password != confirm_password:
            messages.error(request, "Les mots de passe ne correspondent pas")
            return redirect("inscription")

        # Vérifier si numéro existe déjà
        if User.objects.filter(phone=phone).exists():
            messages.error(request, "Ce numéro est déjà utilisé")
            return redirect("inscription")

        # Validation numéro
        try:
            parsed_number = phonenumbers.parse(phone, None)
            if not phonenumbers.is_valid_number(parsed_number):
                messages.error(request, "Numéro invalide")
                return redirect("inscription")
        except NumberParseException:
            messages.error(request, "Format du numéro incorrect")
            return redirect("inscription")

        # Création utilisateur
        user = User.objects.create_user(phone=phone, password=password)

        # Connecter automatiquement l'utilisateur
        login(request, user)

        # Rediriger vers la page pour définir le mot de passe sécurité
        messages.success(request, "Inscription réussie ! Veuillez définir votre mot de passe de sécurité.")
        return redirect("set_security_password")

    return render(request, "users/inscription.html", {"current_language": current_language})






@login_required
def set_security_password_view(request):
    user = request.user
    current_language = request.session.get('language', 'fr')

    if request.method == "POST":
        password = request.POST.get("password")
        password_confirm = request.POST.get("password_confirm")

        if not password or not password_confirm:
            messages.error(request, "Tous les champs sont requis")
            return redirect("set_security_password")

        if password != password_confirm:
            messages.error(request, "Les mots de passe ne correspondent pas")
            return redirect("set_security_password")

        # Hash et sauvegarde
        user.security_password = make_password(password)
        user.save()

        messages.success(request, "Mot de passe de sécurité défini avec succès")
        return redirect("connexion")  # Redirige vers la page de retrait

    return render(request, "users/set_security_password.html", {"current_language": current_language})



# ==========================
# CONNEXION
# ==========================
def connexion_view(request):
    current_language = request.session.get('language', 'fr')

    if request.method == "POST":
        phone = request.POST.get("phone")
        password = request.POST.get("password")

        user = authenticate(request, phone=phone, password=password)

        if user is not None:
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Numéro ou mot de passe incorrect")
            return redirect("connexion")

    return render(request, "users/connexion.html", {"current_language": current_language})


# ==========================
# DÉCONNEXION
# ==========================
def deconnexion_view(request):
    logout(request)
    messages.success(request, "Vous êtes déconnecté(e)")
    return redirect("connexion")


# ==========================
# PROFILE (DASHBOARD)
# ==========================

@login_required(login_url="connexion")
def profile_view(request):
    user = request.user
    current_language = request.session.get("language", "fr")

    context = {
        "user": user,
        "current_language": current_language,
    }

    return render(request, "users/profile.html", context)

# ==========================
# CHOIX DE LA LANGUE
# ==========================
def set_language(request):
    if request.method == "POST":
        lang = request.POST.get("language", "fr")
        request.session['language'] = lang
    return redirect(request.META.get('HTTP_REFERER', '/'))









def home_view(request):
    lang = request.session.get('language', 'fr')
    return render(request, 'users/home.html', {
        'current_language': lang
    })


@login_required
def commission_page(request):
    current_language = request.session.get("language", "fr")

    return render(request, "users/commission.html", {
        "current_language": current_language
    })




@login_required
def recharge_view(request):
    """
    Page principale de recharge pour l'utilisateur
    """
    user = request.user
    balance = user.main_balance  # afficher le solde réel du compte principal
    return render(request, 'users/recharge.html', {'balance': balance})



@login_required
def recharge_usdt_view(request):
    """
    Page dépôt USDT TRC20
    """
    current_language = request.session.get('language', 'fr')
    address = "TDkwbbSCoSMf1LkqiZFPkKkS5hkA2Mr4uc"  # adresse TRC20

    if request.method == "POST":
        amount = request.POST.get("amount")
        coin = request.POST.get("coin", "USDT TRC20")
        screenshot = request.FILES.get("txScreenshot")

        # Validation simple
        if not amount or not screenshot:
            msg = "All fields are required" if current_language == "en" else "Tous les champs sont obligatoires"
            messages.error(request, msg)
            return redirect("recharge_usdt")

        try:
            amount = Decimal(amount)
        except:
            msg = "Invalid amount" if current_language == "en" else "Montant invalide"
            messages.error(request, msg)
            return redirect("recharge_usdt")

        if amount <= 0:
            msg = "Amount must be greater than 0" if current_language == "en" else "Le montant doit être supérieur à 0"
            messages.error(request, msg)
            return redirect("recharge_usdt")

        # Sauvegarder le dépôt
        Deposit.objects.create(
            user=request.user,
            amount=amount,
            coin=coin,
            address=address,
            tx_screenshot=screenshot,
            status="PENDING",
            created_at=timezone.now()
        )

        msg = "Recharge submitted successfully!" if current_language == "en" else "Recharge envoyée avec succès !"
        messages.success(request, msg)
        return redirect("recharge_usdt")

    context = {
        "address": address,
        "current_language": current_language,
    }
    return render(request, "users/recharge_usdt.html", context)








# ==========================
# LES TACHES
# ==========================

TASKS = {
    1: {"cost": 10, "reward_per_day": 2, "max_reward_count": 3},
    2: {"cost": 15, "reward_per_day": 3, "max_reward_count": 3},
    3: {"cost": 20, "reward_per_day": 4, "max_reward_count": 3},
    4: {"cost": 25, "reward_per_day": 5, "max_reward_count": 3},
    5: {"cost": 30, "reward_per_day": 6, "max_reward_count": 3},
    6: {"cost": 35, "reward_per_day": 7, "max_reward_count": 3},
    7: {"cost": 40, "reward_per_day": 8, "max_reward_count": 3},
    8: {"cost": 45, "reward_per_day": 9, "max_reward_count": 3},
    9: {"cost": 50, "reward_per_day": 10, "max_reward_count": 3},
    10: {"cost": 60, "reward_per_day": 12, "max_reward_count": 3},
    11: {"cost": 70, "reward_per_day": 14, "max_reward_count": 3},
    12: {"cost": 80, "reward_per_day": 16, "max_reward_count": 3},
}





# ===================================
# Activation d'une tâche
# ===================================
@login_required
def activate_task(request, task_number):
    user = request.user
    task_number = int(task_number)

    # Vérifier si la tâche existe
    if task_number not in TASKS:
        messages.error(request, "Task does not exist.")
        return redirect("taches")

    task = TASKS[task_number]

    # Vérifier si user a déjà cette tâche active ou passée
    if user.task_level >= task_number:
        messages.info(request, "You have already activated this task.")
        return redirect("taches")

    # Vérifier solde principal
    if user.main_balance < task["cost"]:
        # Utiliser le flag session pour afficher popup
        request.session['insufficient_balance'] = True
        return redirect("taches")

    # Débiter le compte principal
    user.main_balance -= task["cost"]

    # Initialiser la tâche
    user.task_level = task_number
    user.task_start_date = timezone.now()
    user.last_reward_date = None
    user.reward_count = 0
    user.save()

    messages.success(request, f"Task {task_number} activated successfully!")
    return redirect("taches")


# ===================================
# Page des tâches
# ===================================
@login_required
def taches_page(request):
    current_language = request.session.get('language', 'fr')
    user = request.user

    # Process daily reward si applicable
    if hasattr(user, 'process_daily_reward'):
        user.process_daily_reward()

    # Construire liste des tâches avec état
    tasks_status = []
    for num, info in TASKS.items():
        if user.task_level < num:
            status = "inactive"
        elif user.task_level == num and user.reward_count < info["max_reward_count"]:
            status = "active"
        else:
            status = "completed"

        tasks_status.append({
            "number": num,
            "cost": info["cost"],
            "reward_per_day": info["reward_per_day"],
            "max_reward_count": info["max_reward_count"],
            "status": status
        })

    # Lire le flag de solde insuffisant
    insufficient_balance = request.session.pop('insufficient_balance', False)

    context = {
        "user": user,
        "tasks": tasks_status,
        "current_language": current_language,
        "insufficient_balance": insufficient_balance,
    }
    return render(request, "users/taches.html", context)















@login_required
def withdraw_view(request):

    user = request.user
    current_language = request.session.get("language", "fr")

    # boutons montants rapides
    amount_buttons = [2, 7, 35, 100, 500, 1000, 5000, 50000]

    if request.method == "POST":

        network = request.POST.get("wallet")
        address = request.POST.get("address")
        amount_input = request.POST.get("amount")
        password = request.POST.get("password")

        # ========================
        # Vérifier champs requis
        # ========================
        if not all([network, address, amount_input, password]):
            messages.error(request, "All fields are required")
            return redirect("withdraw")

        # ========================
        # Vérifier montant
        # ========================
        try:
            amount = Decimal(amount_input)
        except Exception:
            messages.error(request, "Invalid amount")
            return redirect("withdraw")

        if amount < Decimal("2"):
            messages.error(request, "Minimum withdrawal is 2 USDT")
            return redirect("withdraw")

        # ========================
        # Vérifier mot de passe sécurité
        # ========================
        if not user.security_password:
            messages.error(request, "Security password not set")
            return redirect("withdraw")

        if not check_password(password, user.security_password):
            messages.error(request, "Wrong security password")
            return redirect("withdraw")

        # ========================
        # Transaction sécurisée
        # ========================
        with transaction.atomic():

            user.refresh_from_db()

            if amount > user.withdraw_balance:
                messages.error(request, "Insufficient balance")
                return redirect("withdraw")

            fee = (amount * Decimal("0.12")).quantize(Decimal("0.000001"))
            net_amount = (amount - fee).quantize(Decimal("0.000001"))

            # Déduire solde
            user.withdraw_balance -= amount
            user.save()

            # Créer retrait
            Withdrawal.objects.create(
                user=user,
                network=network,
                address=address,
                amount=amount,
                fee=fee,
                net_amount=net_amount,
                status="PENDING"
            )

        messages.success(request, "Withdrawal request submitted and pending approval")
        return redirect("withdraw")

    context = {
        "user": user,
        "current_language": current_language,
        "amount_buttons": amount_buttons,
    }

    return render(request, "users/withdraw.html", context)


@login_required
def withdrawal_history(request):
    user = request.user
    withdrawals = Withdrawal.objects.filter(user=request.user).order_by("-created_at")

    current_language = request.session.get("language", "fr")

    context = {
        "withdrawals": withdrawals,
        "current_language": current_language,
    }
    return render(request, "users/withdraw_history.html", context)
