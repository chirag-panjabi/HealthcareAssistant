from rest_framework import serializers
from .models import User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            "username",
            "password",
            "first_name",
            "last_name",
            "email",
            "phone",
            "dob",
            "gender",
            "language_preference",
            "profile_picture",
        ]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
