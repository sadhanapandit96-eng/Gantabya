
from django.contrib import admin
from .models import Student, PracticeSlot, Booking, Queue, BookingHistory



@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'get_name',
        'get_email',
        'phone',
        'registration_date',
        'status',
    )

    list_filter = ('status',)

    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'phone',
    )

    list_editable = ('status',)

    def get_name(self, obj):
        return obj.user.get_full_name() or obj.user.username

    get_name.short_description = 'Student Name'

    def get_email(self, obj):
        return obj.user.email

    get_email.short_description = 'Email'


@admin.register(PracticeSlot)
class PracticeSlotAdmin(admin.ModelAdmin):
    list_display = (
        'date', 'start_time', 'end_time',
        'capacity', 'status'
    )
    list_filter = ('date', 'status')
    ordering = ('date', 'start_time')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
   
    def save_model(self, request, obj, form, change):
        old_status = None

        if change:
            old_booking = Booking.objects.get(pk=obj.pk)
            old_status = old_booking.status

        super().save_model(request, obj, form, change)

        if obj.status == 'Approved':

            queue = Queue.objects.filter(
                booking=obj
            ).first()

            if queue is None:
                last_position = Queue.objects.filter(
                    queue_date=obj.slot.date
                ).order_by('-position').first()

                next_position = (
                    last_position.position + 1
                    if last_position else 1
                )

                Queue.objects.create(
                    booking=obj,
                    queue_date=obj.slot.date,
                    position=next_position,
                    estimated_wait_time=(next_position - 1) * 30,
                    status='Waiting'
                )

            if old_status != 'Approved':
                BookingHistory.objects.create(
                    booking=obj,
                    action='Approved',
                    description='Booking approved by administrator.',
                    performed_by=request.user
                )




@admin.register(Queue)
class QueueAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'booking',
        'queue_date',
        'position',
        'estimated_wait_time',
        'status',
    )

    list_filter = ('queue_date', 'status')

    ordering = ('queue_date', 'position')

    list_editable = ('status',)

    search_fields = (
        'booking__student__user__username',
        'booking__student__user__first_name',
        'booking__student__user__last_name',
    )


@admin.register(BookingHistory)
class BookingHistoryAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'booking', 'action',
        'performed_by', 'created_at'
    )
    list_filter = ('action', 'created_at')
    search_fields = (
        'booking__student__user__username',
        'description',
    )
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
