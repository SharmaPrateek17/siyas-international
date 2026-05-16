from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from .models import Customer


@login_required
def customer_list(request):
    """List all customers with search and filtering."""
    queryset = Customer.objects.annotate(
        ticket_count=Count('tickets')
    )

    # Search
    search = request.GET.get('q', '').strip()
    if search:
        queryset = queryset.filter(
            Q(full_name__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search)
        )

    # Ordering
    sort = request.GET.get('sort', '-created_at')
    if sort in ('full_name', '-full_name', 'created_at', '-created_at', 'ticket_count', '-ticket_count'):
        queryset = queryset.order_by(sort)

    # Pagination
    paginator = Paginator(queryset, 20)
    page = request.GET.get('page', 1)
    customers = paginator.get_page(page)

    context = {
        'active_nav': 'customers',
        'customers': customers,
        'search': search,
        'sort': sort,
        'total_count': paginator.count,
    }
    return render(request, 'customers/list.html', context)


@login_required
def customer_detail(request, pk):
    """View individual customer with all repair history."""
    customer = get_object_or_404(Customer, pk=pk)
    tickets = customer.tickets.select_related('assigned_to').order_by('-created_at')

    context = {
        'active_nav': 'customers',
        'customer': customer,
        'tickets': tickets,
    }
    return render(request, 'customers/detail.html', context)


@login_required
def customer_edit(request, pk):
    """Edit customer contact information."""
    customer = get_object_or_404(Customer, pk=pk)

    if request.method == 'POST':
        customer.full_name = request.POST.get('full_name', customer.full_name).strip()
        customer.email = request.POST.get('email', customer.email).strip()
        customer.phone = request.POST.get('phone', customer.phone).strip()

        if not customer.full_name or not customer.email or not customer.phone:
            messages.error(request, 'All fields are required.')
        else:
            customer.save()
            messages.success(request, f'Customer "{customer.full_name}" updated successfully.')
            return redirect('customers:detail', pk=customer.pk)

    context = {
        'active_nav': 'customers',
        'customer': customer,
    }
    return render(request, 'customers/edit.html', context)
