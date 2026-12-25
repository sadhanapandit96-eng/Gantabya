from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import ExtractHour
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone


from .models import Student, Booking, Queue, PracticeSlot, BookingHistory
from .forms import StudentRegistrationForm
from .forms import StudentRegistrationForm, StudentLoginForm


def home(request):
    return render(request, 'main/home.html')


def register(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)

        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
            )

            Student.objects.create(
                user=user,
                phone=form.cleaned_data['phone']
            )

            return redirect('registration_success')
    else:
        form = StudentRegistrationForm()

    return render(request, 'main/register.html', {'form': form})


def registration_success(request):
    return render(request, 'main/registration_success.html')


def student_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

        if user.is_staff:
             return redirect('admin_dashboard')
        return redirect('dashboard')
    else:
        form = AuthenticationForm()

    return render(request, 'main/login.html', {'form': form})



def student_login(request):
    if request.method == 'POST':
        form = StudentLoginForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            if user.is_staff:
                return redirect('admin_dashboard')

            return redirect('dashboard')

    else:
        form = StudentLoginForm()

    return render(request, 'main/login.html', {'form': form})


@login_required
def dashboard(request):
    student = Student.objects.filter(user=request.user).first()

    if student is None:
        return redirect('/admin/')

    bookings = Booking.objects.filter(
        student=student
    ).order_by('-booking_date')

    queues = Queue.objects.filter(
        booking__student=student
    ).select_related(
        'booking', 'booking__slot'
    ).order_by('-queue_date', 'position')

    return render(request, 'main/dashboard.html', {
        'student': student,
        'bookings': bookings,
        'queues': queues,
    })



def student_logout(request):
    logout(request)
    return redirect('home')


@login_required
def slot_list(request):
    student = Student.objects.filter(user=request.user).first()

    if student is None:
        return redirect('/admin/')

    slots = PracticeSlot.objects.filter(
        date__gte=timezone.localdate(),
        status='Available'
    ).order_by('date', 'start_time')

    available_slots = []

    for slot in slots:
        booked_count = Booking.objects.filter(
            slot=slot,
            status__in=['Pending', 'Approved']
        ).count()

        remaining = max(slot.capacity - booked_count, 0)

        if remaining > 0:
            available_slots.append({
                'slot': slot,
                'remaining': remaining,
            })

    return render(request, 'main/slots.html', {
        'available_slots': available_slots,
        'student': student,
    })


@login_required
def book_slot(request, slot_id):
    if request.method != 'POST':
        return redirect('slot_list')

    student = Student.objects.filter(user=request.user).first()

    if student is None:
        messages.error(request, 'Student profile not found.')
        return redirect('dashboard')

    if student.status != 'Approved':
        messages.error(
            request,
            'Your student registration must be approved before booking.'
        )
        return redirect('slot_list')

    with transaction.atomic():
        slot = get_object_or_404(
            PracticeSlot.objects.select_for_update(),
            id=slot_id
        )

        if slot.status == 'Closed' or slot.date < timezone.localdate():
            messages.error(request, 'This practice slot is not available.')
            return redirect('slot_list')

        existing_booking = Booking.objects.filter(
            student=student,
            slot=slot,
            status__in=['Pending', 'Approved']
        ).exists()

        if existing_booking:
            messages.warning(
                request,
                'You have already booked this practice slot.'
            )
            return redirect('slot_list')

        booked_count = Booking.objects.filter(
            slot=slot,
            status__in=['Pending', 'Approved']
        ).count()

        if booked_count >= slot.capacity:
            slot.status = 'Full'
            slot.save(update_fields=['status'])
            messages.error(request, 'Sorry, this slot is already full.')
            return redirect('slot_list')

        booking = Booking.objects.create(
            student=student,
            slot=slot,
            status='Pending'
        )

        BookingHistory.objects.create(
            booking=booking,
            action='Created',
            description='Student submitted a practice slot booking.',
            performed_by=request.user
        )

        if booked_count + 1 >= slot.capacity:
            slot.status = 'Full'
            slot.save(update_fields=['status'])

    messages.success(
        request,
        'Your practice slot has been booked successfully. Waiting for admin approval.'
    )

    return redirect('dashboard')


@login_required
def rush_hour_analytics(request):

    # Count bookings according to practice starting hour
    hourly_data = (
        Booking.objects
        .filter(status__in=['Pending', 'Approved', 'Completed'])
        .annotate(hour=ExtractHour('slot__start_time'))
        .values('hour')
        .annotate(total=Count('id'))
        .order_by('hour')
    )

    max_bookings = max(
        [item['total'] for item in hourly_data],
        default=1
    )

    chart_data = []

    for item in hourly_data:
        hour = item['hour']

        chart_data.append({
            'time': f"{hour:02d}:00",
            'total': item['total'],
            'width': (item['total'] / max_bookings) * 100,
        })

    # Identify busiest and least busy recorded hours
    busiest_hour = None
    least_busy_hour = None

    if chart_data:
        busiest_hour = max(chart_data, key=lambda x: x['total'])
        least_busy_hour = min(chart_data, key=lambda x: x['total'])

    # Find future available slots with the fewest bookings
    future_slots = PracticeSlot.objects.filter(
        date__gte=timezone.localdate(),
        status='Available'
    ).order_by('date', 'start_time')

    recommended_slots = []

    for slot in future_slots:
        booked_count = Booking.objects.filter(
            slot=slot,
            status__in=['Pending', 'Approved']
        ).count()

        if booked_count < slot.capacity:
            recommended_slots.append({
                'slot': slot,
                'booked_count': booked_count,
                'remaining': slot.capacity - booked_count,
            })

    recommended_slots.sort(
        key=lambda x: (
            x['booked_count'],
            x['slot'].date,
            x['slot'].start_time
        )
    )

    context = {
        'chart_data': chart_data,
        'busiest_hour': busiest_hour,
        'least_busy_hour': least_busy_hour,
        'recommended_slots': recommended_slots[:5],
        'total_bookings': sum(
            item['total'] for item in chart_data
        ),
    }

    return render(
        request,
        'main/analytics.html',
        context
    )

@login_required
def cancel_booking(request, booking_id):
    if request.method != 'POST':
        return redirect('dashboard')

    student = Student.objects.filter(user=request.user).first()

    if student is None:
        return redirect('/admin/')

    booking = get_object_or_404(
        Booking,
        id=booking_id,
        student=student
    )

    if booking.status == 'Pending':
        booking.status = 'Cancelled'
        booking.save()

        BookingHistory.objects.create(
            booking=booking,
            action='Cancelled',
            description='Student cancelled the booking.',
            performed_by=request.user
        )

        Queue.objects.filter(booking=booking).delete()

        messages.success(request, 'Booking cancelled successfully.')

    else:
        messages.error(
            request,
            'Only pending bookings can be cancelled.'
        )

    return redirect('dashboard')

@login_required
def admin_dashboard(request):
    if not request.user.is_staff:
        return redirect('dashboard')

    context = {
        'total_students': Student.objects.count(),

        'pending_students': Student.objects.filter(
            status='Pending'
        ).count(),

        'total_bookings': Booking.objects.count(),

        'pending_bookings': Booking.objects.filter(
            status='Pending'
        ).count(),

        'waiting_students': Queue.objects.filter(
            status='Waiting'
        ).count(),

        'completed_bookings': Booking.objects.filter(
            status='Completed'
        ).count(),
    }

    return render(
        request,
        'main/admin_dashboard.html',
        context
    )
