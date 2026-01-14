from django import forms
from .models import Offer
from farmer.models import Review


class OfferForm(forms.ModelForm):
    """Form for making an offer on an item."""
    class Meta:
        model = Offer
        fields = ['amount', 'message']
        widgets = {
            'amount': forms.NumberInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'step': '0.01',
                'min': '0.01',
                'placeholder': 'Enter your offer amount'
            }),
            'message': forms.Textarea(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'rows': 3,
                'placeholder': 'Add a message (optional)'
            })
        }


class CounterOfferForm(forms.ModelForm):
    """Form for counter-offering."""
    class Meta:
        model = Offer
        fields = ['counter_amount', 'message']
        widgets = {
            'counter_amount': forms.NumberInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'step': '0.01',
                'min': '0.01',
                'placeholder': 'Enter your counter offer'
            }),
            'message': forms.Textarea(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'rows': 3,
                'placeholder': 'Add a message (optional)'
            })
        }


class ReviewForm(forms.ModelForm):
    """Form for leaving a review."""
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]
    
    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={
            'class': 'rating-radio'
        })
    )
    
    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'placeholder': 'Review title'
            }),
            'comment': forms.Textarea(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'rows': 4,
                'placeholder': 'Write your review...'
            })
        }


class SavedSearchForm(forms.Form):
    """Form for saving a search."""
    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'w-full py-4 px-6 rounded-xl border',
            'placeholder': 'Name this search'
        })
    )
    email_alerts = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'rounded border-gray-300'
        }),
        label='Send email alerts for new matches'
    )
