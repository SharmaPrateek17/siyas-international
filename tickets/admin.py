from django.contrib import admin
from .models import RepairTicket, DeviceImage, TicketStatusLog


class DeviceImageInline(admin.TabularInline):
    model = DeviceImage
    extra = 0


class TicketStatusLogInline(admin.TabularInline):
    model = TicketStatusLog
    extra = 0
    readonly_fields = ('old_status', 'new_status', 'changed_by', 'note', 'timestamp')


@admin.register(RepairTicket)
class RepairTicketAdmin(admin.ModelAdmin):
    list_display = ('ticket_id', 'customer', 'device_type', 'brand_model', 'status', 'assigned_to', 'estimated_cost', 'created_at')
    list_filter = ('status', 'device_type', 'assigned_to', 'created_at')
    search_fields = ('ticket_id', 'customer__full_name', 'brand_model', 'problem_description')
    readonly_fields = ('ticket_id', 'tracking_uuid', 'created_at', 'updated_at')
    inlines = [DeviceImageInline, TicketStatusLogInline]
