from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from .models import Appointment, DoctorSchedule
from datetime import datetime, timedelta, time
from django.utils import timezone
from django.db import transaction

def get_available_time_slots(doctor, date, duration_minutes=30):
    """
    Obtiene los horarios disponibles de un médico para una fecha específica
    
    Args:
        doctor: Instancia del modelo Doctor
        date: Fecha para consultar disponibilidad
        duration_minutes: Duración de cada cita en minutos
    
    Returns:
        Lista de horarios disponibles (objetos time)
    """
    # Obtener el día de la semana (0=Lunes, 6=Domingo)
    day_of_week = date.weekday()
    
    # Obtener horarios del médico para ese día
    schedules = DoctorSchedule.objects.filter(
        doctor=doctor,
        day_of_week=day_of_week,
        is_available=True
    )
    
    if not schedules.exists():
        return []
    
    # Obtener citas ya agendadas para ese día
    booked_appointments = Appointment.objects.filter(
        doctor=doctor,
        date=date,
        status='SCHEDULED'
    ).values_list('time', flat=True)
    
    available_slots = []
    
    for schedule in schedules:
        current_time = datetime.combine(date, schedule.start_time)
        end_time = datetime.combine(date, schedule.end_time)
        
        while current_time < end_time:
            slot_time = current_time.time()
            
            # Verificar si el horario no está ocupado
            if slot_time not in booked_appointments:
                # Si es hoy, solo mostrar horarios futuros
                if date == timezone.now().date():
                    if slot_time > timezone.now().time():
                        available_slots.append(slot_time)
                else:
                    available_slots.append(slot_time)
            
            current_time += timedelta(minutes=duration_minutes)
    
    return sorted(available_slots)


def check_appointment_availability(doctor, date, time, exclude_appointment_id=None):
    """
    Verifica si un horario está disponible para agendar
    
    Args:
        doctor: Instancia del modelo Doctor
        date: Fecha de la cita
        time: Hora de la cita
        exclude_appointment_id: ID de cita a excluir (para modificaciones)
    
    Returns:
        tuple: (disponible: bool, mensaje: str)
    """
    # Verificar que la fecha no sea pasada
    if date < timezone.now().date():
        return False, "No se pueden agendar citas en fechas pasadas"
    
    # Verificar que el médico tenga horario ese día
    day_of_week = date.weekday()
    has_schedule = DoctorSchedule.objects.filter(
        doctor=doctor,
        day_of_week=day_of_week,
        is_available=True,
        start_time__lte=time,
        end_time__gt=time
    ).exists()
    
    if not has_schedule:
        return False, "El médico no tiene horario de atención en este día/hora"
    
    # Verificar que no haya conflicto con otra cita
    query = Appointment.objects.filter(
        doctor=doctor,
        date=date,
        time=time,
        status='SCHEDULED'
    )
    
    if exclude_appointment_id:
        query = query.exclude(pk=exclude_appointment_id)
    
    if query.exists():
        return False, "Este horario ya está ocupado"
    
    return True, "Horario disponible"


@transaction.atomic
def create_appointment_with_notification(patient, doctor, date, time, reason='', notes=''):
    """
    Crea una cita y envía notificación
    
    Returns:
        tuple: (appointment, success, message)
    """
    # Verificar disponibilidad
    available, message = check_appointment_availability(doctor, date, time)
    
    if not available:
        return None, False, message
    
    # Crear la cita
    appointment = Appointment.objects.create(
        patient=patient,
        doctor=doctor,
        date=date,
        time=time,
        reason=reason,
        notes=notes,
        status='SCHEDULED'
    )
    
    # Enviar confirmación
    send_appointment_confirmation(appointment, 'created')
    
    return appointment, True, "Cita agendada exitosamente"


def send_appointment_confirmation(appointment, action='created'):
    """
    Envía confirmación de cita por correo electrónico
    
    Args:
        appointment: Instancia del modelo Appointment
        action: 'created', 'modified', 'cancelled'
    """
    action_text = {
        'created': 'agendada',
        'modified': 'modificada',
        'cancelled': 'cancelada'
    }
    
    subject = f'Cita {action_text.get(action, "actualizada")} - MediCare'
    
    message = f"""
    Estimado/a {appointment.patient.get_full_name()},
    
    Su cita ha sido {action_text.get(action, "actualizada")} exitosamente.
    
    Detalles de la cita:
    - Médico: {appointment.doctor}
    - Fecha: {appointment.date.strftime('%d/%m/%Y')}
    - Hora: {appointment.time.strftime('%H:%M')}
    - Estado: {appointment.get_status_display()}
    
    {f'Motivo: {appointment.reason}' if appointment.reason else ''}
    
    Gracias por confiar en MediCare.
    
    Atentamente,
    Sistema de Citas MediCare
    """
    
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [appointment.patient.email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error enviando correo: {e}")
        return False


def send_appointment_reminder(appointment):
    """
    Envía recordatorio de cita próxima
    """
    subject = 'Recordatorio de Cita - MediCare'
    
    message = f"""
    Estimado/a {appointment.patient.get_full_name()},
    
    Le recordamos que tiene una cita médica programada:
    
    - Médico: {appointment.doctor}
    - Fecha: {appointment.date.strftime('%d/%m/%Y')}
    - Hora: {appointment.time.strftime('%H:%M')}
    - Motivo: {appointment.reason or 'Consulta general'}
    
    Por favor, llegue 10 minutos antes de su cita.
    
    Si necesita cancelar o reprogramar, hágalo con al menos 24 horas de anticipación.
    
    Atentamente,
    Sistema de Citas MediCare
    """
    
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [appointment.patient.email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Error enviando recordatorio: {e}")
        return False


def get_upcoming_appointments_for_reminders(hours_ahead=24):
    """
    Obtiene citas próximas que necesitan recordatorio
    
    Args:
        hours_ahead: Horas de anticipación para el recordatorio
    
    Returns:
        QuerySet de citas
    """
    now = timezone.now()
    reminder_time = now + timedelta(hours=hours_ahead)
    
    appointments = Appointment.objects.filter(
        status='SCHEDULED',
        date=reminder_time.date()
    )
    
    # Filtrar por hora aproximada
    upcoming = []
    for apt in appointments:
        apt_datetime = timezone.make_aware(
            datetime.combine(apt.date, apt.time)
        )
        time_diff = apt_datetime - now
        if timedelta(hours=hours_ahead-1) <= time_diff <= timedelta(hours=hours_ahead+1):
            upcoming.append(apt.id)
    
    return Appointment.objects.filter(id__in=upcoming)
