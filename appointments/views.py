from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta

from .models import Doctor, Specialty, Appointment, DoctorSchedule, PatientProfile
from .forms import PatientRegistrationForm, AppointmentForm, AppointmentModifyForm, DoctorScheduleForm
from .utils import (
    get_available_time_slots, 
    check_appointment_availability,
    create_appointment_with_notification,
    send_appointment_confirmation
)

# ============== VISTAS GENERALES ==============

def home(request):
    """Página principal con dashboard personalizado"""
    context = {}
    
    if request.user.is_authenticated:
        # Verificar si es médico
        try:
            doctor = Doctor.objects.get(user=request.user)
            context['is_doctor'] = True
            context['doctor'] = doctor
            # Próximas citas del médico
            context['upcoming_appointments'] = Appointment.objects.filter(
                doctor=doctor,
                status='SCHEDULED',
                date__gte=timezone.now().date()
            ).order_by('date', 'time')[:5]
        except Doctor.DoesNotExist:
            # Es paciente
            context['is_doctor'] = False
            # Próximas citas del paciente
            context['upcoming_appointments'] = Appointment.objects.filter(
                patient=request.user,
                status='SCHEDULED',
                date__gte=timezone.now().date()
            ).order_by('date', 'time')[:5]
    
    return render(request, 'appointments/home.html', context)


def register(request):
    """Registro de nuevos pacientes"""
    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '¡Registro exitoso! Bienvenido a MediCare.')
            return redirect('home')
    else:
        form = PatientRegistrationForm()
    return render(request, 'appointments/register.html', {'form': form})


# ============== VISTAS DE MÉDICOS ==============

def doctor_list(request):
    """Lista de médicos con filtros"""
    specialties = Specialty.objects.all()
    doctors = Doctor.objects.filter(is_active=True)
    
    # Filtro por especialidad
    specialty_id = request.GET.get('specialty')
    if specialty_id:
        doctors = doctors.filter(specialty_id=specialty_id)
    
    # Filtro por búsqueda
    search = request.GET.get('search')
    if search:
        doctors = doctors.filter(
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(bio__icontains=search)
        )
    
    return render(request, 'appointments/doctor_list.html', {
        'doctors': doctors,
        'specialties': specialties,
        'selected_specialty': specialty_id,
        'search_query': search
    })


def doctor_availability(request, doctor_id):
    """Ver disponibilidad de un médico específico"""
    doctor = get_object_or_404(Doctor, id=doctor_id, is_active=True)
    
    # Fecha seleccionada o fecha actual
    date_str = request.GET.get('date')
    if date_str:
        try:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            selected_date = timezone.now().date()
    else:
        selected_date = timezone.now().date()
    
    # Obtener horarios disponibles
    available_slots = get_available_time_slots(doctor, selected_date)
    
    return render(request, 'appointments/doctor_availability.html', {
        'doctor': doctor,
        'selected_date': selected_date,
        'available_slots': available_slots,
        'min_date': timezone.now().date(),
        'max_date': timezone.now().date() + timedelta(days=30)
    })


# ============== VISTAS DE CITAS - PACIENTES ==============

@login_required
def appointment_create(request, doctor_id):
    """Crear nueva cita"""
    doctor = get_object_or_404(Doctor, id=doctor_id, is_active=True)
    
    if request.method == 'POST':
        form = AppointmentForm(request.POST, patient=request.user)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = request.user
            appointment.status = 'SCHEDULED'
            
            try:
                appointment.save()
                send_appointment_confirmation(appointment, 'created')
                messages.success(request, '¡Cita agendada exitosamente! Recibirá una confirmación por correo.')
                return redirect('appointment_list')
            except Exception as e:
                messages.error(request, f'Error al agendar la cita: {str(e)}')
    else:
        # Pre-seleccionar el médico y fecha si vienen en GET
        initial = {'doctor': doctor}
        date_str = request.GET.get('date')
        time_str = request.GET.get('time')
        
        if date_str:
            try:
                initial['date'] = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        if time_str:
            try:
                initial['time'] = datetime.strptime(time_str, '%H:%M').time()
            except ValueError:
                pass
        
        form = AppointmentForm(initial=initial, patient=request.user)
    
    return render(request, 'appointments/appointment_form.html', {
        'form': form,
        'doctor': doctor,
        'action': 'create'
    })


@login_required
def appointment_list(request):
    """Lista de citas del paciente"""
    appointments = Appointment.objects.filter(patient=request.user).order_by('-date', '-time')
    
    # Filtro por estado
    status_filter = request.GET.get('status')
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    
    return render(request, 'appointments/appointment_list.html', {
        'appointments': appointments,
        'status_filter': status_filter
    })


@login_required
def appointment_modify(request, appointment_id):
    """Modificar una cita existente"""
    appointment = get_object_or_404(Appointment, id=appointment_id, patient=request.user)
    
    if not appointment.can_be_modified():
        messages.error(request, 'Esta cita no puede ser modificada. Las citas solo pueden modificarse con al menos 24 horas de anticipación.')
        return redirect('appointment_list')
    
    if request.method == 'POST':
        form = AppointmentModifyForm(request.POST, instance=appointment)
        if form.is_valid():
            form.save()
            send_appointment_confirmation(appointment, 'modified')
            messages.success(request, 'Cita modificada exitosamente.')
            return redirect('appointment_list')
    else:
        form = AppointmentModifyForm(instance=appointment)
    
    # Obtener horarios disponibles para el médico
    available_slots = get_available_time_slots(appointment.doctor, appointment.date)
    
    return render(request, 'appointments/appointment_modify.html', {
        'form': form,
        'appointment': appointment,
        'available_slots': available_slots
    })


@login_required
def appointment_cancel(request, appointment_id):
    """Cancelar una cita"""
    appointment = get_object_or_404(Appointment, id=appointment_id, patient=request.user)
    
    if not appointment.can_be_cancelled():
        messages.error(request, 'Esta cita no puede ser cancelada. Las citas solo pueden cancelarse con al menos 2 horas de anticipación.')
        return redirect('appointment_list')
    
    if request.method == 'POST':
        appointment.status = 'CANCELLED'
        appointment.cancelled_at = timezone.now()
        appointment.save()
        send_appointment_confirmation(appointment, 'cancelled')
        messages.success(request, 'Cita cancelada exitosamente.')
        return redirect('appointment_list')
    
    return render(request, 'appointments/appointment_cancel.html', {
        'appointment': appointment
    })


# ============== VISTAS DE MÉDICOS - GESTIÓN ==============

def is_doctor(user):
    """Verifica si el usuario es un médico"""
    try:
        return Doctor.objects.filter(user=user).exists()
    except:
        return False


@login_required
@user_passes_test(is_doctor)
def doctor_dashboard(request):
    """Panel de control del médico"""
    doctor = Doctor.objects.get(user=request.user)
    today = timezone.now().date()
    
    # Citas de hoy
    todays_appointments = Appointment.objects.filter(
        doctor=doctor,
        date=today,
        status='SCHEDULED'
    ).order_by('time')
    
    # Próximas citas
    upcoming_appointments = Appointment.objects.filter(
        doctor=doctor,
        date__gt=today,
        status='SCHEDULED'
    ).order_by('date', 'time')[:10]
    
    # Estadísticas
    total_scheduled = Appointment.objects.filter(doctor=doctor, status='SCHEDULED').count()
    total_completed = Appointment.objects.filter(doctor=doctor, status='COMPLETED').count()
    
    return render(request, 'appointments/doctor_dashboard.html', {
        'doctor': doctor,
        'todays_appointments': todays_appointments,
        'upcoming_appointments': upcoming_appointments,
        'total_scheduled': total_scheduled,
        'total_completed': total_completed
    })


@login_required
@user_passes_test(is_doctor)
def doctor_appointments(request):
    """Ver todas las citas del médico"""
    doctor = Doctor.objects.get(user=request.user)
    appointments = Appointment.objects.filter(doctor=doctor).order_by('-date', '-time')
    
    # Filtros
    status_filter = request.GET.get('status')
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    
    date_filter = request.GET.get('date')
    if date_filter:
        try:
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            appointments = appointments.filter(date=filter_date)
        except ValueError:
            pass
    
    return render(request, 'appointments/doctor_appointments.html', {
        'appointments': appointments,
        'doctor': doctor,
        'status_filter': status_filter,
        'date_filter': date_filter
    })


@login_required
@user_passes_test(is_doctor)
def doctor_schedule_manage(request):
    """Gestionar horarios de atención"""
    doctor = Doctor.objects.get(user=request.user)
    schedules = DoctorSchedule.objects.filter(doctor=doctor).order_by('day_of_week', 'start_time')
    
    return render(request, 'appointments/doctor_schedule_manage.html', {
        'doctor': doctor,
        'schedules': schedules
    })


@login_required
@user_passes_test(is_doctor)
def doctor_schedule_create(request):
    """Crear nuevo horario de atención"""
    doctor = Doctor.objects.get(user=request.user)
    
    if request.method == 'POST':
        form = DoctorScheduleForm(request.POST)
        if form.is_valid():
            schedule = form.save(commit=False)
            schedule.doctor = doctor
            schedule.save()
            messages.success(request, 'Horario creado exitosamente.')
            return redirect('doctor_schedule_manage')
    else:
        form = DoctorScheduleForm()
    
    return render(request, 'appointments/doctor_schedule_form.html', {
        'form': form,
        'action': 'create'
    })


@login_required
@user_passes_test(is_doctor)
def doctor_schedule_update(request, schedule_id):
    """Actualizar horario de atención"""
    doctor = Doctor.objects.get(user=request.user)
    schedule = get_object_or_404(DoctorSchedule, id=schedule_id, doctor=doctor)
    
    if request.method == 'POST':
        form = DoctorScheduleForm(request.POST, instance=schedule)
        if form.is_valid():
            form.save()
            messages.success(request, 'Horario actualizado exitosamente.')
            return redirect('doctor_schedule_manage')
    else:
        form = DoctorScheduleForm(instance=schedule)
    
    return render(request, 'appointments/doctor_schedule_form.html', {
        'form': form,
        'schedule': schedule,
        'action': 'update'
    })


@login_required
@user_passes_test(is_doctor)
def doctor_schedule_delete(request, schedule_id):
    """Eliminar horario de atención"""
    doctor = Doctor.objects.get(user=request.user)
    schedule = get_object_or_404(DoctorSchedule, id=schedule_id, doctor=doctor)
    
    if request.method == 'POST':
        schedule.delete()
        messages.success(request, 'Horario eliminado exitosamente.')
        return redirect('doctor_schedule_manage')
    
    return render(request, 'appointments/doctor_schedule_delete.html', {
        'schedule': schedule
    })
