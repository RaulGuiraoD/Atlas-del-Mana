from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.views.decorators.http import require_GET


@require_GET
@login_required
def mi_cuenta(request):
    return render(request, "cuentas/mi_cuenta.html")
