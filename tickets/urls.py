from django.urls import path
from . import views

app_name = 'tickets'

urlpatterns = [
    # Public (no login required)
    path('repair/', views.repair_intake, name='intake'),
    path('repair/success/<uuid:tracking_uuid>/', views.intake_success, name='intake_success'),
    path('track/<uuid:tracking_uuid>/', views.public_tracking, name='public_tracking'),

    # Staff (login required)
    path('', views.ticket_list, name='list'),
    path('<int:pk>/', views.ticket_detail, name='detail'),
    path('<int:pk>/update/', views.ticket_update, name='update'),
]
