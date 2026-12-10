from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.exceptions import APIException
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers

from accounts.serializers.auth import (
    LoginSerializer, RegisterSerializer, RequestOtpSerializer,
    SetPasswordSerializer, VerifyOtpSerializer,
)
from accounts.services.otp import OtpError, OtpRateLimitError, request_otp, verify_otp
from accounts.services.login_attempts import authenticate_with_failed_login_limit
from accounts.services.request_attempts import check_and_record_request_attempt
from django.conf import settings
from django.db import IntegrityError


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    @extend_schema(
        request=RegisterSerializer,
        responses={
            status.HTTP_201_CREATED: inline_serializer(
                name="RegisterResponse",
                fields={"detail": serializers.CharField()},
            ),
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Invalid registration data or phone number already registered."
            ),
        },
    )
    def post(self, request):
        ip = str(request.META.get("REMOTE_ADDR") or "unknown")
        check_and_record_request_attempt(
            "auth-register", ip, 20, 3600
        )
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save()
        except IntegrityError as exc:
            return Response(
                {"detail": "شماره تلفن قبلا ثبت شده است"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "حساب ساخته شد"}, status=status.HTTP_201_CREATED)


class RequestOtpView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    @extend_schema(
        request=RequestOtpSerializer,
        responses={
            status.HTTP_200_OK: inline_serializer(
                name="RequestOtpResponse",
                fields={"detail": serializers.CharField()},
            ),
            status.HTTP_429_TOO_MANY_REQUESTS: OpenApiResponse(
                description="OTP request rate limit reached."
            ),
            status.HTTP_503_SERVICE_UNAVAILABLE: OpenApiResponse(
                description="SMS provider unavailable."
            ),
        },
    )
    def post(self, request):
        ip = str(request.META.get("REMOTE_ADDR") or "unknown")
        check_and_record_request_attempt(
            "auth-request-otp", ip, 20, 3600
        )
        serializer = RequestOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ip = request.META.get("REMOTE_ADDR")
        try:
            request_otp(serializer.validated_data["phone_number"], ip_address=ip)
        except OtpRateLimitError as e:
            return Response({"detail": str(e), "code": "rate_limited"}, status=429)
        except OtpError as e:
            return Response(
                {"detail": str(e), "code": "sms_unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"detail": "کد ارسال شد"})


class VerifyOtpView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    @extend_schema(
        request=VerifyOtpSerializer,
        responses={
            status.HTTP_200_OK: inline_serializer(
                name="VerifyOtpResponse",
                fields={
                    "refresh": serializers.CharField(),
                    "access": serializers.CharField(),
                },
            ),
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Invalid or expired OTP."
            ),
            status.HTTP_429_TOO_MANY_REQUESTS: OpenApiResponse(
                description="OTP verification rate limit reached."
            ),
        },
    )
    def post(self, request):
        ip = str(request.META.get("REMOTE_ADDR") or "unknown")
        check_and_record_request_attempt(
            "auth-verify", ip, 10, 3600
        )
        serializer = VerifyOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = verify_otp(
                serializer.validated_data["phone_number"],
                serializer.validated_data["code"],
            )
        except OtpError as e:
            return Response({"detail": str(e), "code": "otp_invalid"}, status=400)
        refresh = RefreshToken.for_user(user)
        return Response({"refresh": str(refresh), "access": str(refresh.access_token)})


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    throttle_classes = []

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        raw_client_ip = request.META.get("REMOTE_ADDR") or "unknown"
        client_ip = str(raw_client_ip)[:255]
        rate = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth-login"]
        limit, duration = ScopedRateThrottle().parse_rate(rate)

        try:
            data = authenticate_with_failed_login_limit(
                serializer,
                client_ip,
                limit,
                duration,
            )
        except APIException as exc:
            return self.handle_exception(exc)
        return Response(data)


class SetPasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=SetPasswordSerializer,
        responses={
            status.HTTP_200_OK: inline_serializer(
                name="SetPasswordResponse",
                fields={"detail": serializers.CharField()},
            ),
            status.HTTP_400_BAD_REQUEST: OpenApiResponse(
                description="Invalid or mismatched password."
            ),
        },
    )
    def post(self, request):
        serializer = SetPasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["password"])
        request.user.save(update_fields=["password"])
        return Response({"detail": "Password set successfully."})


class RefreshView(TokenRefreshView):
    pass