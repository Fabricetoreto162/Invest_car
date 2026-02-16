from django.contrib import admin
from .models import Withdrawal


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "amount",
        "network",
        "status",
        "created_at",
    )

    list_filter = ("status", "network")

    actions = ["confirm_withdrawal", "reject_withdrawal"]

    def confirm_withdrawal(self, request, queryset):
        queryset.update(status="completed")

    confirm_withdrawal.short_description = "✅ Confirm withdrawals"

    def reject_withdrawal(self, request, queryset):

        for withdrawal in queryset:

            if withdrawal.status == "pending":

                user = withdrawal.user
                user.withdraw_balance += withdrawal.amount
                user.save()

                withdrawal.status = "rejected"
                withdrawal.save()

    reject_withdrawal.short_description = "❌ Reject + Refund"
