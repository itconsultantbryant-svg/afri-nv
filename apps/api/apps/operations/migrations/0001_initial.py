import django.db.models.deletion
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("organizations", "0009_membership_roles"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Asset",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("name", models.CharField(max_length=255)),
                ("asset_tag", models.CharField(max_length=64)),
                ("category", models.CharField(blank=True, default="equipment", max_length=64)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("active", "Active"),
                            ("in_maintenance", "In maintenance"),
                            ("retired", "Retired"),
                            ("lost", "Lost"),
                        ],
                        db_index=True,
                        default="active",
                        max_length=24,
                    ),
                ),
                ("description", models.TextField(blank=True, default="")),
                ("location", models.CharField(blank=True, default="", max_length=255)),
                ("assigned_to_name", models.CharField(blank=True, default="", max_length=255)),
                ("serial_number", models.CharField(blank=True, default="", max_length=128)),
                ("purchase_date", models.DateField(blank=True, null=True)),
                (
                    "purchase_cost",
                    models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=18),
                ),
                (
                    "current_value",
                    models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=18),
                ),
                ("currency", models.CharField(default="USD", max_length=8)),
                ("warranty_until", models.DateField(blank=True, null=True)),
                ("notes", models.TextField(blank=True, default="")),
                ("metadata", models.JSONField(blank=True, default=dict)),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="created_assets",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="operations_assets",
                        to="organizations.organization",
                    ),
                ),
            ],
            options={
                "db_table": "operations_asset",
                "ordering": ("name",),
                "indexes": [
                    models.Index(
                        fields=["organization", "status"], name="operations__organiz_437c5d_idx"
                    ),
                    models.Index(
                        fields=["organization", "category"], name="operations__organiz_c9cd3f_idx"
                    ),
                ],
                "unique_together": {("organization", "asset_tag")},
            },
        ),
        migrations.CreateModel(
            name="BusinessObjective",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("title", models.CharField(max_length=255)),
                ("description", models.TextField(blank=True, default="")),
                ("department", models.CharField(blank=True, default="", max_length=255)),
                ("owner_name", models.CharField(blank=True, default="", max_length=255)),
                ("period", models.CharField(blank=True, default="", max_length=64)),
                ("metric_name", models.CharField(blank=True, default="", max_length=255)),
                (
                    "target_value",
                    models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=18),
                ),
                (
                    "current_value",
                    models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=18),
                ),
                ("unit", models.CharField(blank=True, default="", max_length=32)),
                ("progress", models.PositiveSmallIntegerField(default=0)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("not_started", "Not started"),
                            ("on_track", "On track"),
                            ("at_risk", "At risk"),
                            ("behind", "Behind"),
                            ("achieved", "Achieved"),
                        ],
                        db_index=True,
                        default="not_started",
                        max_length=16,
                    ),
                ),
                ("due_date", models.DateField(blank=True, db_index=True, null=True)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="created_business_objectives",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="business_objectives",
                        to="organizations.organization",
                    ),
                ),
            ],
            options={
                "db_table": "operations_business_objective",
                "ordering": ("due_date", "-created_at"),
                "indexes": [
                    models.Index(
                        fields=["organization", "status"], name="operations__organiz_f0aed5_idx"
                    ),
                    models.Index(
                        fields=["organization", "department"], name="operations__organiz_7a41db_idx"
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="Contract",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("title", models.CharField(max_length=255)),
                ("counterparty", models.CharField(max_length=255)),
                (
                    "contract_type",
                    models.CharField(
                        choices=[
                            ("vendor", "Vendor"),
                            ("customer", "Customer"),
                            ("employment", "Employment"),
                            ("lease", "Lease"),
                            ("partnership", "Partnership"),
                            ("other", "Other"),
                        ],
                        default="vendor",
                        max_length=24,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("draft", "Draft"),
                            ("active", "Active"),
                            ("renewal_due", "Renewal due"),
                            ("expired", "Expired"),
                            ("terminated", "Terminated"),
                        ],
                        db_index=True,
                        default="active",
                        max_length=16,
                    ),
                ),
                ("start_date", models.DateField(blank=True, null=True)),
                ("end_date", models.DateField(blank=True, db_index=True, null=True)),
                ("renewal_date", models.DateField(blank=True, null=True)),
                (
                    "value_amount",
                    models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=18),
                ),
                ("currency", models.CharField(default="USD", max_length=8)),
                ("owner_name", models.CharField(blank=True, default="", max_length=255)),
                ("notes", models.TextField(blank=True, default="")),
                ("metadata", models.JSONField(blank=True, default=dict)),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="created_business_contracts",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="business_contracts",
                        to="organizations.organization",
                    ),
                ),
            ],
            options={
                "db_table": "operations_contract",
                "ordering": ("end_date", "title"),
                "indexes": [
                    models.Index(
                        fields=["organization", "status"], name="operations__organiz_5f70e4_idx"
                    ),
                    models.Index(
                        fields=["organization", "end_date"], name="operations__organiz_8ca515_idx"
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="Department",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("name", models.CharField(max_length=255)),
                ("code", models.CharField(blank=True, default="", max_length=64)),
                ("description", models.TextField(blank=True, default="")),
                ("manager_name", models.CharField(blank=True, default="", max_length=255)),
                ("cost_center", models.CharField(blank=True, default="", max_length=128)),
                (
                    "status",
                    models.CharField(
                        choices=[("active", "Active"), ("inactive", "Inactive")],
                        db_index=True,
                        default="active",
                        max_length=16,
                    ),
                ),
                ("metadata", models.JSONField(blank=True, default=dict)),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="created_departments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="departments",
                        to="organizations.organization",
                    ),
                ),
            ],
            options={
                "db_table": "operations_department",
                "ordering": ("name",),
                "indexes": [
                    models.Index(
                        fields=["organization", "status"], name="operations__organiz_6c6212_idx"
                    ),
                    models.Index(
                        fields=["organization", "name"], name="operations__organiz_47d0dd_idx"
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="SoftwareLicense",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("name", models.CharField(max_length=255)),
                ("vendor", models.CharField(blank=True, default="", max_length=255)),
                ("license_key", models.CharField(blank=True, default="", max_length=255)),
                ("seats_total", models.PositiveIntegerField(default=0)),
                ("seats_used", models.PositiveIntegerField(default=0)),
                (
                    "cost",
                    models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=18),
                ),
                ("currency", models.CharField(default="USD", max_length=8)),
                (
                    "billing_cycle",
                    models.CharField(
                        choices=[
                            ("monthly", "Monthly"),
                            ("annual", "Annual"),
                            ("one_time", "One-time"),
                        ],
                        default="monthly",
                        max_length=16,
                    ),
                ),
                ("renewal_date", models.DateField(blank=True, db_index=True, null=True)),
                ("owner_name", models.CharField(blank=True, default="", max_length=255)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("active", "Active"),
                            ("expiring", "Expiring soon"),
                            ("expired", "Expired"),
                            ("cancelled", "Cancelled"),
                        ],
                        db_index=True,
                        default="active",
                        max_length=16,
                    ),
                ),
                ("notes", models.TextField(blank=True, default="")),
                ("metadata", models.JSONField(blank=True, default=dict)),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="created_software_licenses",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="software_licenses",
                        to="organizations.organization",
                    ),
                ),
            ],
            options={
                "db_table": "operations_software_license",
                "ordering": ("renewal_date", "name"),
                "indexes": [
                    models.Index(
                        fields=["organization", "status"], name="operations__organiz_218d6e_idx"
                    ),
                    models.Index(
                        fields=["organization", "renewal_date"],
                        name="operations__organiz_2aa101_idx",
                    ),
                ],
            },
        ),
    ]
