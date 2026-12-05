from django import forms

from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "comment", "image"]
        labels = {"rating": "Calificación", "comment": "Tu opinión", "image": "Foto del mueble en tu casa (opcional)"}
        widgets = {
            "rating": forms.Select(attrs={"class": "form-select"}),
            "comment": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "¿Qué te pareció la calidad, la entrega y el acabado?"}),
            "image": forms.FileInput(attrs={"class": "form-control", "accept": "image/*"}),
        }
