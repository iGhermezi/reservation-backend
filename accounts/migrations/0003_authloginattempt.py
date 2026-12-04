from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_otpcode"),
    ]

    operations = [
        migrations.CreateModel(
            name="AuthLoginAttempt",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("client_ip", models.CharField(max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.AddIndex(
            model_name="authloginattempt",
            index=models.Index(
                fields=["created_at"],
                name="auth_login_created_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="authloginattempt",
            index=models.Index(
                fields=["client_ip", "created_at"],
                name="auth_login_ip_created_idx",
            ),
        ),
    ]
