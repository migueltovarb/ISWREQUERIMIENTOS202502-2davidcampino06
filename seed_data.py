# -*- coding: utf-8 -*-
import os
import django
from datetime import time

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'medical_system.settings')
django.setup()

from django.contrib.auth.models import User
from appointments.models import Specialty, Doctor, DoctorSchedule, PatientProfile

def seed():
    print("Iniciando carga de datos de prueba...")
    
    # Crear Especialidades en español
    specialties_data = [
        {'name': 'Cardiología', 'description': 'Especialidad médica que se encarga del estudio, diagnóstico y tratamiento de las enfermedades del corazón'},
        {'name': 'Dermatología', 'description': 'Especialidad médica que se encarga del estudio de la piel y sus enfermedades'},
        {'name': 'Pediatría', 'description': 'Especialidad médica que se encarga de la salud de los niños'},
        {'name': 'Neurología', 'description': 'Especialidad médica que trata los trastornos del sistema nervioso'},
        {'name': 'Medicina General', 'description': 'Atención médica integral para toda la familia'},
        {'name': 'Ginecología', 'description': 'Especialidad médica que se encarga de la salud de la mujer'},
        {'name': 'Traumatología', 'description': 'Especialidad médica que trata las lesiones del sistema musculoesquelético'},
        {'name': 'Urología', 'description': 'Especialidad médica que se encarga del diagnóstico y tratamiento de enfermedades del sistema urinario y reproductor masculino'},
    ]
    
    for spec_data in specialties_data:
        specialty, created = Specialty.objects.get_or_create(
            name=spec_data['name'],
            defaults={'description': spec_data['description']}
        )
        if created:
            print(f"✓ Especialidad creada: {specialty.name}")
    
    # Crear Médicos en español
    doctors_data = [
        {
            'username': 'dr_garcia',
            'email': 'garcia@vitalix.com',
            'first_name': 'Carlos',
            'last_name': 'García',
            'specialty': 'Cardiología',
            'bio': 'Especialista en cardiología con 15 años de experiencia. Experto en enfermedades cardiovasculares y prevención.',
            'phone': '300-123-4567'
        },
        {
            'username': 'dra_martinez',
            'email': 'martinez@vitalix.com',
            'first_name': 'Ana',
            'last_name': 'Martínez',
            'specialty': 'Dermatología',
            'bio': 'Dermatóloga certificada especializada en tratamientos de piel y estética médica.',
            'phone': '300-234-5678'
        },
        {
            'username': 'dr_rodriguez',
            'email': 'rodriguez@vitalix.com',
            'first_name': 'Juan',
            'last_name': 'Rodríguez',
            'specialty': 'Pediatría',
            'bio': 'Pediatra con amplia experiencia en el cuidado de niños desde recién nacidos hasta adolescentes.',
            'phone': '300-345-6789'
        },
        {
            'username': 'dra_lopez',
            'email': 'lopez@vitalix.com',
            'first_name': 'María',
            'last_name': 'López',
            'specialty': 'Medicina General',
            'bio': 'Médica general con enfoque en atención primaria y medicina preventiva.',
            'phone': '300-456-7890'
        },
        {
            'username': 'dr_hernandez',
            'email': 'hernandez@vitalix.com',
            'first_name': 'Pedro',
            'last_name': 'Hernández',
            'specialty': 'Neurología',
            'bio': 'Neurólogo especializado en trastornos del sistema nervioso central y periférico.',
            'phone': '300-567-8901'
        },
        {
            'username': 'dr_calderon',
            'email': 'calderon@vitalix.com',
            'first_name': 'David',
            'last_name': 'Calderón',
            'specialty': 'Urología',
            'bio': 'Urólogo especialista en salud masculina y tratamiento de enfermedades del sistema urinario y reproductor.',
            'phone': '300-678-9012'
        },
    ]

    for doc_data in doctors_data:
        user, created = User.objects.get_or_create(
            username=doc_data['username'],
            defaults={
                'email': doc_data['email'],
                'first_name': doc_data['first_name'],
                'last_name': doc_data['last_name']
            }
        )
        if created:
            user.set_password('password123')
            user.save()
            print(f"✓ Usuario creado: {user.username}")
        
        specialty = Specialty.objects.get(name=doc_data['specialty'])
        doctor, created = Doctor.objects.get_or_create(
            user=user,
            defaults={
                'specialty': specialty,
                'bio': doc_data['bio'],
                'phone': doc_data['phone'],
                'is_active': True
            }
        )
        if created:
            print(f"✓ Médico creado: Dr. {user.get_full_name()}")
            
            # Crear horarios de atención para cada médico
            # Lunes a Viernes: 8:00 - 12:00 y 14:00 - 18:00
            for day in range(5):  # 0-4 (Lunes a Viernes)
                # Turno mañana
                DoctorSchedule.objects.get_or_create(
                    doctor=doctor,
                    day_of_week=day,
                    start_time=time(8, 0),
                    end_time=time(12, 0),
                    defaults={'is_available': True}
                )
                # Turno tarde
                DoctorSchedule.objects.get_or_create(
                    doctor=doctor,
                    day_of_week=day,
                    start_time=time(14, 0),
                    end_time=time(18, 0),
                    defaults={'is_available': True}
                )
            print(f"  ✓ Horarios creados para Dr. {user.get_full_name()}")
    
    # Crear pacientes de prueba
    patients_data = [
        {
            'username': 'paciente1',
            'email': 'paciente1@example.com',
            'first_name': 'Laura',
            'last_name': 'Gómez',
            'phone': '310-111-2222',
            'address': 'Calle 123 #45-67, Bogotá'
        },
        {
            'username': 'paciente2',
            'email': 'paciente2@example.com',
            'first_name': 'Diego',
            'last_name': 'Ramírez',
            'phone': '310-222-3333',
            'address': 'Carrera 45 #12-34, Medellín'
        },
    ]
    
    for patient_data in patients_data:
        user, created = User.objects.get_or_create(
            username=patient_data['username'],
            defaults={
                'email': patient_data['email'],
                'first_name': patient_data['first_name'],
                'last_name': patient_data['last_name']
            }
        )
        if created:
            user.set_password('password123')
            user.save()
            print(f"✓ Paciente creado: {user.get_full_name()}")
            
            # Crear perfil de paciente
            PatientProfile.objects.get_or_create(
                user=user,
                defaults={
                    'phone': patient_data['phone'],
                    'address': patient_data['address']
                }
            )
    
    print("\n✅ Datos de prueba cargados exitosamente!")
    print("\nCredenciales de acceso:")
    print("=" * 50)
    print("MÉDICOS:")
    for doc_data in doctors_data:
        print(f"  Usuario: {doc_data['username']}")
        print(f"  Contraseña: password123")
        print(f"  Especialidad: {doc_data['specialty']}")
        print()
    print("PACIENTES:")
    for patient_data in patients_data:
        print(f"  Usuario: {patient_data['username']}")
        print(f"  Contraseña: password123")
        print()
    print("=" * 50)

if __name__ == '__main__':
    seed()
