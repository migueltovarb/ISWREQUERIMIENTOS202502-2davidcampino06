from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Vistas generales
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='appointments/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Medicos - Busqueda y disponibilidad
    path('doctors/', views.doctor_list, name='doctor_list'),
    path('doctors/<int:doctor_id>/availability/', views.doctor_availability, name='doctor_availability'),
    
    # Citas - Pacientes
    path('appointments/', views.appointment_list, name='appointment_list'),
    path('appointments/create/<int:doctor_id>/', views.appointment_create, name='appointment_create'),
    path('appointments/<int:appointment_id>/modify/', views.appointment_modify, name='appointment_modify'),
    path('appointments/<int:appointment_id>/cancel/', views.appointment_cancel, name='appointment_cancel'),
    
    # Panel de Medicos
    path('doctor/dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('doctor/appointments/', views.doctor_appointments, name='doctor_appointments'),
    path('doctor/schedule/', views.doctor_schedule_manage, name='doctor_schedule_manage'),
    path('doctor/schedule/create/', views.doctor_schedule_create, name='doctor_schedule_create'),
    path('doctor/schedule/<int:schedule_id>/update/', views.doctor_schedule_update, name='doctor_schedule_update'),
    path('doctor/schedule/<int:schedule_id>/delete/', views.doctor_schedule_delete, name='doctor_schedule_delete'),
]
