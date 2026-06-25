from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard_index, name='index'),
    path('export/tickets/', views.tickets_csv_export, name='tickets_csv_export'),
    path('export/report/pdf/', views.dashboard_pdf_report, name='pdf_report'),
]
