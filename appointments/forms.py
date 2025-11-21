from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Appointment, DoctorSchedule, PatientProfile, Doctor
from datetime import datetime, timedelta
from django.utils import timezone

class PatientRegistrationForm(UserCreationForm):
    """Formulario de registro extendido para pacientes"""
    email = forms.EmailField(required=True, label="Correo electrónico")
    first_name = forms.CharField(max_length=30, required=True, label="Nombre")
    last_name = forms.CharField(max_length=30, required=True, label="Apellido")
    phone = forms.CharField(max_length=20, required=True, label="Teléfono")
    date_of_birth = forms.DateField(
        required=False, 
        label="Fecha de nacimiento",
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    address = forms.CharField(
        required=False, 
        label="Dirección",
        widget=forms.Textarea(attrs={'rows': 3})
    )
    emergency_contact = forms.CharField(max_length=100, required=False, label="Contacto de emergencia")
    emergency_phone = forms.CharField(max_length=20, required=False, label="Teléfono de emergencia")

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Traducir labels al español
        self.fields['username'].label = "Nombre de usuario"
        self.fields['password1'].label = "Contraseña"
        self.fields['password2'].label = "Confirmar contraseña"
        self.fields['password1'].help_text = "Mínimo 8 caracteres"
        self.fields['password2'].help_text = "Ingrese la misma contraseña para verificación"

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        
        if commit:
            user.save()
            # Crear perfil de paciente
            PatientProfile.objects.create(
                user=user,
                phone=self.cleaned_data['phone'],
                date_of_birth=self.cleaned_data.get('date_of_birth'),
                address=self.cleaned_data.get('address', ''),
                emergency_contact=self.cleaned_data.get('emergency_contact', ''),
                emergency_phone=self.cleaned_data.get('emergency_phone', '')
            )
        return user


class AppointmentForm(forms.ModelForm):
    """Formulario para crear citas"""
    
    class Meta:
        model = Appointment
        fields = ['doctor', 'date', 'time', 'reason', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'min': datetime.now().date()}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
            'reason': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Describa el motivo de su consulta'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Notas adicionales (opcional)'}),
        }
        labels = {
            'doctor': 'Médico',
            'date': 'Fecha',
            'time': 'Hora',
            'reason': 'Motivo de consulta',
            'notes': 'Notas adicionales'
        }

    def __init__(self, *args, **kwargs):
        self.patient = kwargs.pop('patient', None)
        super().__init__(*args, **kwargs)
        # Filtrar solo médicos activos
        self.fields['doctor'].queryset = Doctor.objects.filter(is_active=True)

    def clean_date(self):
        date = self.cleaned_data.get('date')
        if date and date < timezone.now().date():
            raise forms.ValidationError("No se pueden agendar citas en fechas pasadas")
        return date

    def clean(self):
        cleaned_data = super().clean()
        doctor = cleaned_data.get('doctor')
        date = cleaned_data.get('date')
        time = cleaned_data.get('time')

        if doctor and date and time:
            # Verificar que no haya conflicto con otra cita
            conflicting = Appointment.objects.filter(
                doctor=doctor,
                date=date,
                time=time,
                status='SCHEDULED'
            )
            if self.instance.pk:
                conflicting = conflicting.exclude(pk=self.instance.pk)
            
            if conflicting.exists():
                raise forms.ValidationError("Este horario ya está ocupado. Por favor seleccione otro.")

        return cleaned_data


class AppointmentModifyForm(forms.ModelForm):
    """Formulario para modificar citas existentes"""
    
    class Meta:
        model = Appointment
        fields = ['date', 'time', 'reason', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
            'reason': forms.Textarea(attrs={'rows': 3}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }
        labels = {
            'date': 'Fecha',
            'time': 'Hora',
            'reason': 'Motivo de consulta',
            'notes': 'Notas adicionales'
        }

    def clean(self):
        cleaned_data = super().clean()
        
        if not self.instance.can_be_modified():
            raise forms.ValidationError(
                "Esta cita no puede ser modificada. Las citas solo pueden modificarse con al menos 24 horas de anticipación."
            )
        
        date = cleaned_data.get('date')
        time = cleaned_data.get('time')

        if date and time:
            # Verificar disponibilidad
            conflicting = Appointment.objects.filter(
                doctor=self.instance.doctor,
                date=date,
                time=time,
                status='SCHEDULED'
            ).exclude(pk=self.instance.pk)
            
            if conflicting.exists():
                raise forms.ValidationError("Este horario ya está ocupado. Por favor seleccione otro.")

        return cleaned_data


class DoctorScheduleForm(forms.ModelForm):
    """Formulario para gestionar horarios de médicos"""
    
    class Meta:
        model = DoctorSchedule
        fields = ['day_of_week', 'start_time', 'end_time', 'is_available']
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }
        labels = {
            'day_of_week': 'Día de la semana',
            'start_time': 'Hora de inicio',
            'end_time': 'Hora de fin',
            'is_available': 'Disponible'
        }

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')

        if start_time and end_time:
            if start_time >= end_time:
                raise forms.ValidationError("La hora de inicio debe ser anterior a la hora de fin")

        return cleaned_data
