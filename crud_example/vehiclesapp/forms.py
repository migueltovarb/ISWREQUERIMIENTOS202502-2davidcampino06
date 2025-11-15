from django import forms
from .models import vehiculo

class vehiculoForm(forms.ModelForm):
    
    class Meta:
        model = vehiculo
        fields = [
            "placa",
            "marca",
            "modelo",
            "color_vehiculo"
        ]

        labels = {
            'placa': ' Numero de Placa',
            'marca': 'Marca del vehiculo',
            'modelo': 'Modelo del vehiculo',
            'color_vehiculo': 'Color del vehiculo',
        }

        widgets = {
            'placa': forms.TextInput(attrs={'class':'form-control'}),
            'marca': forms.TextInput(attrs={'class':'form-control'}),
            'modelo': forms.NumberInput(attrs={'class':'form-control'}),
            'color': forms.Select(attrs={'class':'form-control'}),
        }
