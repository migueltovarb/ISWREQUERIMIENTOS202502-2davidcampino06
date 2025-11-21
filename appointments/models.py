from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import datetime, timedelta

class Specialty(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nombre")
    description = models.TextField(blank=True, verbose_name="Descripción")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Especialidad"
        verbose_name_plural = "Especialidades"
        ordering = ['name']

class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Usuario")
    specialty = models.ForeignKey(Specialty, on_delete=models.SET_NULL, null=True, verbose_name="Especialidad")
    bio = models.TextField(blank=True, verbose_name="Biografía")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Teléfono")
    is_active = models.BooleanField(default=True, verbose_name="Activo")
    
    def __str__(self):
        return f"Dr. {self.user.get_full_name() or self.user.username} - {self.specialty}"

    class Meta:
        verbose_name = "Médico"
        verbose_name_plural = "Médicos"
        ordering = ['user__last_name', 'user__first_name']

class DoctorSchedule(models.Model):
    """Horarios de atención de los médicos"""
    DAYS_OF_WEEK = [
        (0, 'Lunes'),
        (1, 'Martes'),
        (2, 'Miércoles'),
        (3, 'Jueves'),
        (4, 'Viernes'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]
    
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='schedules', verbose_name="Médico")
    day_of_week = models.IntegerField(choices=DAYS_OF_WEEK, verbose_name="Día de la semana")
    start_time = models.TimeField(verbose_name="Hora de inicio")
    end_time = models.TimeField(verbose_name="Hora de fin")
    is_available = models.BooleanField(default=True, verbose_name="Disponible")
    
    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError("La hora de inicio debe ser anterior a la hora de fin")
    
    def __str__(self):
        return f"{self.doctor} - {self.get_day_of_week_display()} {self.start_time}-{self.end_time}"
    
    class Meta:
        verbose_name = "Horario de Atención"
        verbose_name_plural = "Horarios de Atención"
        ordering = ['doctor', 'day_of_week', 'start_time']
        unique_together = ['doctor', 'day_of_week', 'start_time']

class PatientProfile(models.Model):
    """Perfil extendido de pacientes"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='patient_profile', verbose_name="Usuario")
    phone = models.CharField(max_length=20, verbose_name="Teléfono")
    date_of_birth = models.DateField(null=True, blank=True, verbose_name="Fecha de nacimiento")
    address = models.TextField(blank=True, verbose_name="Dirección")
    emergency_contact = models.CharField(max_length=100, blank=True, verbose_name="Contacto de emergencia")
    emergency_phone = models.CharField(max_length=20, blank=True, verbose_name="Teléfono de emergencia")
    
    def __str__(self):
        return f"Perfil de {self.user.get_full_name() or self.user.username}"
    
    class Meta:
        verbose_name = "Perfil de Paciente"
        verbose_name_plural = "Perfiles de Pacientes"

class Appointment(models.Model):
    STATUS_CHOICES = [
        ('SCHEDULED', 'Agendada'),
        ('COMPLETED', 'Completada'),
        ('CANCELLED', 'Cancelada'),
    ]

    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointments', verbose_name="Paciente")
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='doctor_appointments', verbose_name="Médico")
    date = models.DateField(verbose_name="Fecha")
    time = models.TimeField(verbose_name="Hora")
    reason = models.TextField(blank=True, verbose_name="Motivo de consulta")
    notes = models.TextField(blank=True, verbose_name="Notas adicionales")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED', verbose_name="Estado")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Creada el")
    modified_at = models.DateTimeField(null=True, blank=True, verbose_name="Modificada el")
    cancelled_at = models.DateTimeField(null=True, blank=True, verbose_name="Cancelada el")

    class Meta:
        verbose_name = "Cita"
        verbose_name_plural = "Citas"
        ordering = ['date', 'time']
        # Evitar doble reserva del mismo médico a la misma hora
        unique_together = ['doctor', 'date', 'time', 'status']
        indexes = [
            models.Index(fields=['date', 'time']),
            models.Index(fields=['patient', 'status']),
            models.Index(fields=['doctor', 'status']),
        ]

    def __str__(self):
        return f"{self.patient.get_full_name()} con {self.doctor} el {self.date} a las {self.time}"
    
    def can_be_modified(self):
        """Verifica si la cita puede ser modificada"""
        if self.status != 'SCHEDULED':
            return False
        # No se puede modificar si la cita es en menos de 24 horas
        appointment_datetime = timezone.make_aware(
            datetime.combine(self.date, self.time)
        )
        return appointment_datetime > timezone.now() + timedelta(hours=24)
    
    def can_be_cancelled(self):
        """Verifica si la cita puede ser cancelada"""
        if self.status != 'SCHEDULED':
            return False
        # No se puede cancelar si la cita es en menos de 2 horas
        appointment_datetime = timezone.make_aware(
            datetime.combine(self.date, self.time)
        )
        return appointment_datetime > timezone.now() + timedelta(hours=2)
    
    def clean(self):
        """Validaciones del modelo"""
        # Validar que la fecha sea futura
        if self.date and self.date < timezone.now().date():
            raise ValidationError("No se pueden agendar citas en fechas pasadas")
        
        # Validar que no haya otra cita activa en el mismo horario
        if self.status == 'SCHEDULED':
            conflicting = Appointment.objects.filter(
                doctor=self.doctor,
                date=self.date,
                time=self.time,
                status='SCHEDULED'
            ).exclude(pk=self.pk)
            
            if conflicting.exists():
                raise ValidationError("Ya existe una cita agendada en este horario")
    
    def save(self, *args, **kwargs):
        if self.pk:  # Si ya existe (modificación)
            self.modified_at = timezone.now()
        if self.status == 'CANCELLED' and not self.cancelled_at:
            self.cancelled_at = timezone.now()
        super().save(*args, **kwargs)
