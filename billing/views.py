from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def invoice_list(request):
    return render(request, 'billing/list.html', {'active_nav': 'invoices'})
