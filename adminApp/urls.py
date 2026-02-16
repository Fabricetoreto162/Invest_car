from django.urls import path
from . import views

urlpatterns = [
        # Auth
    path("signup/", views.admin_signup, name="admin_signup"),
    path("login/", views.admin_login, name="admin_login"),
    path("logout/", views.admin_logout, name="admin_logout"),



    path("dashboard/", views.dashboard, name="admin_dashboard"),
    path("users/", views.manage_users, name="manage_users"),
    path("deposits/", views.manage_deposits, name="manage_deposits"),
    path("deposits/confirm/<int:deposit_id>/", views.confirm_deposit, name="confirm_deposit"),
    path("deposits/reject/<int:deposit_id>/", views.reject_deposit, name="reject_deposit"),
    path("withdrawals/", views.manage_withdrawals, name="manage_withdrawals"),
    path("withdrawals/confirm/<int:withdrawal_id>/", views.confirm_withdrawal, name="confirm_withdrawal"),
    path("withdrawals/reject/<int:withdrawal_id>/", views.reject_withdrawal, name="reject_withdrawal"),

    path("tasks/", views.manage_tasks, name="manage_tasks"),
    path("tasks/force_reward/<int:user_id>/", views.force_reward, name="force_reward"),
]

