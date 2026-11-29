from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("registrieren/", views.register, name="register"),
    path("ausgaben/", views.expense_list, name="expense_list"),
    path("ausgaben/neu/", views.expense_create, name="expense_create"),
    path("ausgaben/<int:year>/<int:month>/", views.expense_list, name="expense_list_month"),
    path("budget/", views.budget_edit, name="budget_edit"),
    path("kategorien/", views.category_list, name="category_list"),
    path("kategorien/<int:pk>/loeschen/", views.category_delete, name="category_delete"),
    path("ausgaben/<int:pk>/bearbeiten/", views.expense_edit, name="expense_edit"),
    path("ausgaben/<int:pk>/loeschen/", views.expense_delete, name="expense_delete"),
]