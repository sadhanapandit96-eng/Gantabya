
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('register/', views.register, name='register'),
    path(
        'registration-success/',
        views.registration_success,
        name='registration_success'
    ),

    path('login/', views.student_login, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.student_logout, name='logout'),

    path('slots/', views.slot_list, name='slot_list'),
    path(
        'book-slot/<int:slot_id>/',
        views.book_slot,
        name='book_slot'
    ),
    path(
    'analytics/',
    views.rush_hour_analytics,
    name='analytics'
    ),
    path('cancel-booking/<int:booking_id>/', views.cancel_booking, name='cancel_booking'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
]
