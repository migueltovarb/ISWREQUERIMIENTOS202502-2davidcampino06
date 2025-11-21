from django.core.management.base import BaseCommand
from appointments.utils import get_upcoming_appointments_for_reminders, send_appointment_reminder

class Command(BaseCommand):
    help = 'Envía recordatorios de citas próximas (24 horas antes)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours',
            type=int,
            default=24,
            help='Horas de anticipación para el recordatorio (default: 24)'
        )

    def handle(self, *args, **options):
        hours_ahead = options['hours']
        
        self.stdout.write(f'Buscando citas en las próximas {hours_ahead} horas...')
        
        appointments = get_upcoming_appointments_for_reminders(hours_ahead)
        
        if not appointments:
            self.stdout.write(self.style.WARNING('No se encontraron citas próximas'))
            return
        
        self.stdout.write(f'Se encontraron {appointments.count()} citas')
        
        sent_count = 0
        error_count = 0
        
        for appointment in appointments:
            self.stdout.write(f'Enviando recordatorio a {appointment.patient.email}...')
            
            if send_appointment_reminder(appointment):
                sent_count += 1
                self.stdout.write(self.style.SUCCESS(f'  ✓ Recordatorio enviado'))
            else:
                error_count += 1
                self.stdout.write(self.style.ERROR(f'  ✗ Error al enviar recordatorio'))
        
        self.stdout.write(self.style.SUCCESS(f'\nResumen:'))
        self.stdout.write(f'  Recordatorios enviados: {sent_count}')
        self.stdout.write(f'  Errores: {error_count}')
