from django import forms
from .models import Category, Vehicle

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = '__all__'


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ['number', 'category']