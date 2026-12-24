"""JSON endpoints for the mobile app. Booking rules live in bookings.services."""

from django.contrib.auth.forms import PasswordResetForm
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from bookings.models import Appointment
from bookings.services import BookingError, book, busy_times, cancel
from bookings.slots import free_slots, next_available_day

from .serializers import (
    AppointmentSerializer,
    DateSerializer,
    PasswordResetSerializer,
    RegisterSerializer,
)


class LimitedPublicMixin:
    """Open to visitors, but rate limited to slow down abuse."""

    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"


class RegisterView(LimitedPublicMixin, generics.CreateAPIView):
    serializer_class = RegisterSerializer


class LoginView(TokenObtainPairView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth"


class PasswordResetView(LimitedPublicMixin, APIView):
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        form = PasswordResetForm(serializer.validated_data)
        if form.is_valid():
            form.save(request=request._request, use_https=request.is_secure())
        # The same answer either way, so nobody learns which emails exist.
        return Response(status=status.HTTP_202_ACCEPTED)


class SlotsView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()

    def get(self, request):
        query = DateSerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        day = query.validated_data["date"]

        now = timezone.now()
        busy = busy_times(now)
        slots = free_slots(day, now=now, busy=busy)
        next_day = None
        if not slots:
            # Never search from before today.
            after = max(day, timezone.localdate(now))
            next_day = next_available_day(after, now=now, busy=busy)
        return Response(
            {
                "date": day,
                "slots": [timezone.localtime(slot).isoformat() for slot in slots],
                "next_available": next_day,
            }
        )


class AppointmentListView(generics.ListCreateAPIView):
    serializer_class = AppointmentSerializer
    pagination_class = None

    def get_queryset(self):
        return self.request.user.appointments.filter(
            status=Appointment.Status.BOOKED, end_at__gt=timezone.now()
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            appointment = book(
                start_at=serializer.validated_data["start_at"], patient=request.user
            )
        except BookingError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(
            self.get_serializer(appointment).data, status=status.HTTP_201_CREATED
        )


class CancelAppointmentView(APIView):
    def post(self, request, pk):
        appointment = get_object_or_404(Appointment, pk=pk, patient=request.user)
        try:
            cancel(appointment)
        except BookingError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(AppointmentSerializer(appointment).data)
