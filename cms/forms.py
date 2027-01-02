"""The public enquiry form. Field names match the inputs in templates/site/index.html."""
from django import forms


class EnquiryForm(forms.Form):
    name = forms.CharField(max_length=120, error_messages={"required": "Enter your name."})
    phone = forms.CharField(max_length=40, error_messages={"required": "Enter your phone number."})
    email = forms.EmailField(required=False, error_messages={"invalid": "Enter a valid email address."})
    subject = forms.CharField(max_length=200, required=False)
    size = forms.CharField(max_length=160, required=False)
    note = forms.CharField(max_length=4000, required=False)
    website = forms.CharField(required=False)  # honeypot: people never see it

    def clean_phone(self):
        value = self.cleaned_data["phone"]
        digits = sum(c.isdigit() for c in value)
        if digits < 8:
            raise forms.ValidationError("Enter a phone number with at least 8 digits.")
        if any(c not in "0123456789+()-. " for c in value):
            raise forms.ValidationError("Use only numbers, spaces and + ( ) -.")
        return value
