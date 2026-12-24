from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.models import User
from bookings.models import Appointment
from bookings.services import can_cancel


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("email", "full_name", "phone", "password")
        # Replaced by validate_email, which ignores capital letters.
        extra_kwargs = {"email": {"validators": []}}

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("This email is already registered.")
        return email

    def validate(self, data):
        user = User(email=data["email"], full_name=data["full_name"])
        try:
            validate_password(data["password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return data

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class AppointmentSerializer(serializers.ModelSerializer):
    can_cancel = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = ("id", "start_at", "end_at", "status", "can_cancel")
        read_only_fields = ("end_at", "status")

    def get_can_cancel(self, appointment):
        return can_cancel(appointment)


class PasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField()


class DateSerializer(serializers.Serializer):
    date = serializers.DateField()
