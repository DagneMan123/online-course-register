# Generated migration for adding bank details to CustomUser

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0008_rename_accounts_pa_instruc_idx_accounts_pa_instruc_c74210_idx_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='customuser',
            name='bank_name',
            field=models.CharField(blank=True, help_text='Bank name for payout transfers', max_length=100, null=True),
        ),
        migrations.AddField(
            model_name='customuser',
            name='bank_account_holder',
            field=models.CharField(blank=True, help_text='Account holder name', max_length=100, null=True),
        ),
        migrations.AddField(
            model_name='customuser',
            name='bank_account_number',
            field=models.CharField(blank=True, help_text='Encrypted bank account number', max_length=255, null=True),
        ),
        migrations.AddField(
            model_name='customuser',
            name='bank_routing_number',
            field=models.CharField(blank=True, help_text='Bank routing number', max_length=20, null=True),
        ),
    ]
