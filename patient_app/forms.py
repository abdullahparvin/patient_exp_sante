from django import forms

from .models import UserInfo

PROFILE_WIDGET_ATTRS = {"class": "form-control", "style": "max-width: 300px;"}


class UserInfoForm(forms.ModelForm):
    age = forms.IntegerField(
        min_value=0,
        max_value=130,
        widget=forms.NumberInput(attrs=PROFILE_WIDGET_ATTRS),
    )
    health = forms.CharField(
        max_length=300,
        required=False,
        widget=forms.TextInput(attrs=PROFILE_WIDGET_ATTRS),
    )

    class Meta:
        model = UserInfo
        fields = ("age", "sex", "health")
        widgets = {"sex": forms.Select(attrs=PROFILE_WIDGET_ATTRS)}


class Question(forms.Form):
    message = forms.CharField(max_length=500, widget=forms.Textarea(attrs={"rows": 10, "cols": 2}))
    include_profile = forms.BooleanField(required=False)
