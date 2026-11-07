from django.shortcuts import render
from catalog.models import Banner, Category, Product
from .models import ConfiguracionSitio

def home(request):
    banners = Banner.objects.filter(is_active=True)
    categories = Category.objects.all()
    offers = Product.objects.filter(is_active=True, is_on_offer=True)[:8]
    config = ConfiguracionSitio.objects.first() # Obtener la configuración global
    
    return render(
        request,
        "core/home.html",
        {
            "banners": banners, 
            "categories": categories, 
            "offers": offers,
            "config": config,
        },
    )