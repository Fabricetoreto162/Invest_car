from django.urls import path
from . import views

urlpatterns = [
    path('', views.inscription_view, name='inscription'),
    path('security/', views.set_security_password_view, name='security'),
    path('connexion/', views.connexion_view, name='connexion'),
    path("deconnexion/", views.deconnexion_view, name="deconnexion"),
    path("profile/", views.profile_view, name="profile"),  # dashboard
    path('set-language/', views.set_language, name='set_language'),
    path('home/', views.home_view, name='home'),
    path("commission/", views.commission_page, name="commission"),
    path("taches/", views.taches_page, name="taches"),
    path("tasks/activate/<int:task_number>/", views.activate_task, name="activate_task"),
    path('recharge_usdt/', views.recharge_usdt_view, name='recharge_usdt'),
    path('recharge/', views.recharge_view, name='recharge'),
    path("withdraw/", views.withdraw_view, name="withdraw"),
    path("withdraw/history/", views.withdrawal_history, name="withdraw_history"),

]
