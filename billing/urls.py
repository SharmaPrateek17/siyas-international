from django.urls import path
from . import views

app_name = 'billing'

urlpatterns = [
    path('', views.invoice_list, name='invoice_list'),
    path('create/<int:ticket_pk>/', views.invoice_create, name='invoice_create'),
    path('<int:pk>/', views.invoice_detail, name='invoice_detail'),
    path('<int:pk>/pdf/', views.invoice_pdf, name='invoice_pdf'),
    path('<int:invoice_pk>/pay/', views.record_payment, name='record_payment'),
    path('export/csv/', views.billing_csv_export, name='billing_csv_export'),
]
