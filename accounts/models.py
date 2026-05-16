"""
Accounts app — Staff authentication and role-based access control.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class StaffUser(AbstractUser):
    """Custom user model for staff with role-based permissions."""

    class Role(models.TextChoices):
        MANAGER = 'manager', 'Manager'
        TECHNICIAN = 'technician', 'Technician'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.TECHNICIAN,
        help_text='Determines access level in the dashboard.'
    )
    phone = models.CharField(max_length=20, blank=True, default='')

    class Meta:
        verbose_name = 'Staff User'
        verbose_name_plural = 'Staff Users'

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'

    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER

    @property
    def is_technician(self):
        return self.role == self.Role.TECHNICIAN
