from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("documents", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="documentjob",
            name="job_type",
            field=models.CharField(
                choices=[
                    ("ask", "Ask"),
                    ("analyze", "Analyze"),
                    ("summarize", "Summarize"),
                    ("translate", "Translate"),
                    ("compare", "Compare"),
                    ("extract", "Extract"),
                    ("ocr", "OCR"),
                    ("search", "Search"),
                ],
                db_index=True,
                max_length=32,
            ),
        ),
    ]
