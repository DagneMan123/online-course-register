"""
Forms for accounts app
"""

from django import forms
from .models import SupportTicket, TicketReply, CustomUser


class BankDetailsForm(forms.Form):
    """Form for updating instructor bank details"""
    
    bank_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., Chase Bank',
            'id': 'bankName',
        }),
        label='Bank Name'
    )
    
    account_holder = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Full name',
            'id': 'accountHolder',
        }),
        label='Account Holder Name'
    )
    
    account_number = forms.CharField(
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '••••••••',
            'id': 'accountNumber',
            'type': 'password',
        }),
        label='Account Number'
    )
    
    routing_number = forms.CharField(
        max_length=20,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., 021000021',
            'id': 'routingNumber',
        }),
        label='Routing Number'
    )
    
    def clean_account_number(self):
        """Validate account number contains only digits"""
        account_number = self.cleaned_data.get('account_number', '').strip()
        if not account_number.isdigit():
            raise forms.ValidationError('Account number must contain only digits.')
        return account_number
    
    def clean_routing_number(self):
        """Validate routing number contains only digits"""
        routing_number = self.cleaned_data.get('routing_number', '').strip()
        if not routing_number.isdigit():
            raise forms.ValidationError('Routing number must contain only digits.')
        return routing_number


class SupportTicketForm(forms.ModelForm):
    """Form for creating support tickets"""
    
    class Meta:
        model = SupportTicket
        fields = ['subject', 'description', 'priority']
        widgets = {
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Brief subject of your issue',
                'maxlength': '200',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Describe your issue in detail',
                'rows': 5,
            }),
            'priority': forms.Select(attrs={
                'class': 'form-select',
            }),
        }
        labels = {
            'subject': 'Subject',
            'description': 'Description',
            'priority': 'Priority Level',
        }


class TicketReplyForm(forms.ModelForm):
    """Form for replying to support tickets"""
    
    class Meta:
        model = TicketReply
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Type your reply here...',
                'rows': 4,
            }),
        }
        labels = {
            'message': 'Reply',
        }
