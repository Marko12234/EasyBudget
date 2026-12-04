from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.urls import reverse
from django.utils import timezone

from expenses.forms import ExpenseForm
from expenses.models import Budget, Category, Expense
from expenses.views import DEFAULT_CATEGORIES, month_total

pytestmark = pytest.mark.django_db


@pytest.fixture
def alice():
    return User.objects.create_user(username="alice", password="pw-alice-123")


@pytest.fixture
def bob():
    return User.objects.create_user(username="bob", password="pw-bob-123")


def make_expense(user, amount, category_name="Essen", day=None):
    category, _ = Category.objects.get_or_create(user=user, name=category_name)
    return Expense.objects.create(
        user=user,
        category=category,
        amount=Decimal(amount),
        date=day or timezone.localdate(),
    )


# --- Zugriff und Registrierung ---


def test_login_required_redirects_to_login(client):
    response = client.get(reverse("expense_list"))
    assert response.status_code == 302
    assert reverse("login") in response.url


def test_register_creates_default_categories(client):
    response = client.post(
        reverse("register"),
        {"username": "neu", "password1": "SehrSicher123!", "password2": "SehrSicher123!"},
    )
    assert response.status_code == 302
    user = User.objects.get(username="neu")
    names = set(user.categories.values_list("name", flat=True))
    assert names == set(DEFAULT_CATEGORIES)


# --- Benutzertrennung ---


def test_expense_list_shows_only_own_expenses(client, alice, bob):
    make_expense(alice, "10.00")
    make_expense(bob, "99.00")
    client.force_login(alice)

    response = client.get(reverse("expense_list"))

    expenses = list(response.context["expenses"])
    assert len(expenses) == 1
    assert expenses[0].user == alice


def test_cannot_edit_foreign_expense(client, alice, bob):
    expense = make_expense(bob, "50.00")
    client.force_login(alice)

    response = client.get(reverse("expense_edit", args=[expense.pk]))

    assert response.status_code == 404


def test_cannot_delete_foreign_expense(client, alice, bob):
    expense = make_expense(bob, "50.00")
    client.force_login(alice)

    response = client.post(reverse("expense_delete", args=[expense.pk]))

    assert response.status_code == 404
    assert Expense.objects.filter(pk=expense.pk).exists()


def test_expense_form_only_offers_own_categories(alice, bob):
    own = Category.objects.create(user=alice, name="Essen")
    Category.objects.create(user=bob, name="Fremd")

    form = ExpenseForm(user=alice)

    assert list(form.fields["category"].queryset) == [own]


# --- Budget-Berechnung ---


def test_month_total_sums_only_given_month(alice):
    today = timezone.localdate()
    make_expense(alice, "20.00")
    make_expense(alice, "5.50")
    make_expense(alice, "100.00", day=date(today.year - 1, 1, 15))

    assert month_total(alice, today.year, today.month) == Decimal("25.50")


@pytest.mark.parametrize(
    "spent, expected_status",
    [
        ("50.00", "ok"),
        ("79.00", "ok"),
        ("80.00", "warning"),
        ("99.00", "warning"),
        ("100.00", "danger"),
        ("150.00", "danger"),
    ],
)
def test_budget_status(client, alice, spent, expected_status):
    today = timezone.localdate()
    Budget.objects.create(user=alice, year=today.year, month=today.month, amount=Decimal("100.00"))
    make_expense(alice, spent)
    client.force_login(alice)

    response = client.get(reverse("home"))

    assert response.context["status"] == expected_status
    assert response.context["bar_width"] <= 100


def test_duplicate_budget_for_same_month_is_rejected(alice):
    Budget.objects.create(user=alice, year=2026, month=11, amount=Decimal("100.00"))

    with pytest.raises(IntegrityError):
        Budget.objects.create(user=alice, year=2026, month=11, amount=Decimal("200.00"))


def test_chart_data_only_contains_own_expenses(client, alice, bob):
    make_expense(alice, "30.00", "Essen")
    make_expense(alice, "20.00", "Freizeit")
    make_expense(bob, "999.00", "Fremd")
    client.force_login(alice)

    response = client.get(reverse("home"))

    assert response.context["chart_labels"] == ["Essen", "Freizeit"]
    assert response.context["chart_values"] == [30.0, 20.0]