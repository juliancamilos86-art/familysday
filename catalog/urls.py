from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.category_list, name="category_list"),
    path("<slug:slug>/", views.category_detail, name="category_detail"),
    path("producto/<slug:slug>/", views.product_detail, name="product_detail"),
    path("producto/<slug:slug>/resena/", views.add_review, name="add_review"),
]
