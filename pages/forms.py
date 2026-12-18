from django import forms

from accounts.validators import reject_long_words, validate_person_name
from .models import ContactMessage


class ContactMessageForm(forms.ModelForm):
    name = forms.CharField(max_length=60)
    email = forms.EmailField(max_length=100)

    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Your name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'you@example.com'}),
            'subject': forms.TextInput(attrs={'placeholder': 'How can we help?'}),
            'message': forms.Textarea(
                attrs={'rows': 4, 'placeholder': 'Tell us how we can help'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].label = 'Full name'
        self.fields['name'].required = True
        self.fields['email'].required = True
        self.fields['subject'].required = True
        self.fields['message'].required = True
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control-app'

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if len(name) < 2:
            raise forms.ValidationError('Enter your full name (2–60 characters).')
        validate_person_name(name)
        return name

    def clean(self):
        return reject_long_words(self, super().clean())


class ContactReplyForm(forms.Form):
    reply = forms.CharField(
        max_length=5000,
        widget=forms.Textarea(attrs={
            'class': 'form-control-app',
            'rows': 6,
            'placeholder': 'Write your reply to the patient...',
        }),
    )

    def clean(self):
        return reject_long_words(self, super().clean())
