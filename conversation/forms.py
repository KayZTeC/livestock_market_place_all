from django import forms
from .models import Conversation, Message


class MessageForm(forms.ModelForm):
    """Form for sending a message."""
    class Meta:
        model = Message
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'rows': 3,
                'placeholder': 'Type your message...'
            })
        }


class NewConversationForm(forms.Form):
    """Form for starting a new conversation."""
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'w-full py-4 px-6 rounded-xl border',
            'rows': 4,
            'placeholder': 'Write your message to the seller...'
        })
    )
