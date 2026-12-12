from django import forms

from .models import ContactMessage


class ContactMessageForm(forms.ModelForm):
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


class ContactReplyForm(forms.Form):
    reply = forms.CharField(
        max_length=5000,
        widget=forms.Textarea(attrs={
            'class': 'form-control-app',
            'rows': 6,
            'placeholder': 'Write your reply to the patient...',
        }),
    )
