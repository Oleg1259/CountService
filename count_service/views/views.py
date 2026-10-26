from django.shortcuts import render

# Create your views here.
def home_page(request):
    return render(request, 'index.html')

def example_page_product(request):
    return render(request, 'product.html')