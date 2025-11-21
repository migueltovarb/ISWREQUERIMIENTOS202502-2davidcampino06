from django.contrib import admin
from .models import Specialty, Doctor, DoctorSchedule, PatientProfile, Appointment

@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']

@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'specialty', 'phone', 'is_active']
    list_filter = ['specialty', 'is_active']
    search_fields = ['user__first_name', 'user__last_name', 'user__username']
    
    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    get_full_name.short_description = 'Nombre Completo'

@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = ['doctor', 'day_of_week', 'start_time', 'end_time', 'is_available']
    list_filter = ['day_of_week', 'is_available', 'doctor']
    search_fields = ['doctor__user__first_name', 'doctor__user__last_name']

@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'phone', 'date_of_birth']
    search_fields = ['user__first_name', 'user__last_name', 'user__username', 'phone']
    
    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    get_full_name.short_description = 'Nombre Completo'

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ['patient', 'doctor', 'date', 'time', 'status', 'created_at']
    list_filter = ['status', 'date', 'doctor__specialty']
    search_fields = ['patient__first_name', 'patient__last_name', 'doctor__user__first_name', 'doctor__user__last_name']
    date_hierarchy = 'date'
    readonly_fields = ['created_at', 'modified_at', 'cancelled_at']
    
    fieldsets = (
        ('Información de la Cita', {
            'fields': ('patient', 'doctor', 'date', 'time', 'status')
        }),
        ('Detalles', {
            'fields': ('reason', 'notes')
        }),
        ('Auditoría', {
            'fields': ('created_at', 'modified_at', 'cancelled_at'),
            'classes': ('collapse',)
        }),
    )
