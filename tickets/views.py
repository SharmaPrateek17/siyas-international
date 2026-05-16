from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def ticket_list(request):
    return render(request, 'tickets/list.html', {'active_nav': 'tickets'})
