"""
Cuentas de clientes: registro, inicio de sesion y historial de pedidos.

Autor: Julian Camilo Quintero Martinez - Junior Infrastructure Engineer
Fecha: 2026-12-05
"""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import CustomerSignUpForm


def _next(request):
    destino = request.POST.get("next") or request.GET.get("next") or ""
    if url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return destino
    return ""


def signup(request):
    if request.user.is_authenticated:
        return redirect(_next(request) or "core:home")

    if request.method == "POST":
        form = CustomerSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, f"Bienvenido, {user.first_name or user.username}. Tu cuenta fue creada.")
            return redirect(_next(request) or "core:home")
    else:
        form = CustomerSignUpForm()

    return render(request, "accounts/signup.html", {"form": form, "next": _next(request)})


class CustomerLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class CustomerLogoutView(LogoutView):
    next_page = reverse_lazy("core:home")


@login_required
def my_orders(request):
    pedidos = request.user.orders.prefetch_related("items__product__colors", "items__color").order_by("-created_at")
    return render(request, "accounts/orders.html", {"pedidos": pedidos})
