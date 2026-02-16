from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal


class CustomUserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError("Le numéro de téléphone est obligatoire")
        phone = phone.strip()
        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        return self.create_user(phone, password, **extra_fields)


class CustomUser(AbstractUser):
    username = None
    phone = models.CharField(max_length=20, unique=True)

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    # ==========================
    # COMPTES
    # ==========================
    main_balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    withdraw_balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_commission = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    # 🔐 mot de passe sécurité retrait
    security_password = models.CharField(max_length=128, blank=True, null=True)

    # ==========================
    # SYSTEME DE TACHES
    # ==========================
    task_level = models.IntegerField(default=0)
    task_start_date = models.DateTimeField(null=True, blank=True)
    last_reward_date = models.DateTimeField(null=True, blank=True)
    reward_count = models.IntegerField(default=0)

    # ==========================
    # IDENTITE ET STATUT
    # ==========================
    identity = models.CharField(max_length=50, default="Intern")
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.phone

    # ==========================
    # RECOMPENSE AUTOMATIQUE
    # ==========================
    def process_daily_reward(self, reward_amount=Decimal('2.00'), max_reward_count=3):
        if not self.task_start_date:
            return
        if self.reward_count >= max_reward_count:
            return
        now = timezone.now()
        if self.last_reward_date:
            next_time = self.last_reward_date + timedelta(hours=24)
        else:
            next_time = self.task_start_date + timedelta(hours=24)
        if now >= next_time:
            self.withdraw_balance += reward_amount
            self.total_revenue += reward_amount
            self.reward_count += 1
            self.last_reward_date = now
            self.save()


# ==========================
# DEPOTS
# ==========================
class Deposit(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("REJECTED", "Rejected"),
    ]
    user = models.ForeignKey(CustomUser, related_name="users_deposits", on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=6)
    coin = models.CharField(max_length=50, default="USDT TRC20")
    address = models.CharField(max_length=200)
    tx_screenshot = models.ImageField(upload_to="deposits/screenshots/")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.phone} - {self.amount} {self.coin} - {self.status}"


# ==========================
# RETRAITS
# ==========================
class Withdrawal(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("REJECTED", "Rejected"),
    ]
    user = models.ForeignKey(CustomUser, related_name="withdrawals", on_delete=models.CASCADE)
    network = models.CharField(max_length=50)
    address = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=6)
    fee = models.DecimalField(max_digits=12, decimal_places=6)
    net_amount = models.DecimalField(max_digits=12, decimal_places=6)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.phone} - {self.amount} USDT - {self.status}"


# ==========================
# TACHES AUTOMATIQUES
# ==========================
class Task(models.Model):
    user = models.ForeignKey(CustomUser, related_name="tasks", on_delete=models.CASCADE)
    level = models.IntegerField(default=1)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('10.00'))  # ex: 10 USDT pour la tâche
    daily_reward = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('2.00'))   # montant journalier crédité
    reward_times = models.IntegerField(default=3)  # nombre maximal de retraits
    reward_claimed = models.IntegerField(default=0)
    start_date = models.DateTimeField(auto_now_add=True)
    last_claim_date = models.DateTimeField(null=True, blank=True)
    completed = models.BooleanField(default=False)

    def can_claim_reward(self):
        """Vérifie si l'utilisateur peut réclamer le reward aujourd'hui"""
        if self.completed or self.reward_claimed >= self.reward_times:
            return False
        if not self.last_claim_date:
            return True
        return timezone.now() >= self.last_claim_date + timedelta(hours=24)

    def claim_reward(self):
        """Transfert automatique du reward vers withdraw_balance"""
        if self.can_claim_reward():
            self.user.withdraw_balance += self.daily_reward
            self.user.save()
            self.reward_claimed += 1
            self.last_claim_date = timezone.now()
            if self.reward_claimed >= self.reward_times:
                self.completed = True
            self.save()
            return True
        return False

    def __str__(self):
        return f"Tâche {self.level} - {self.user.phone} - {self.reward_claimed}/{self.reward_times}"
