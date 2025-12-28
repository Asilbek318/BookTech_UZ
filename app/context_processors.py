# app/context_processors.py

from .models import Category, SiteSettings, Cart


def global_context(request):
    """Barcha sahifalarga global kontekst qo'shish"""
    
    # Kategoriyalar
    categories = Category.objects.filter(is_active=True, parent=None).order_by('order', 'name')[:10]
    
    # Sayt sozlamalari
    try:
        settings = SiteSettings.load()
    except:
        settings = None
    
    # Savatcha
    cart_count = 0
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            cart_count = cart.total_items
        except Cart.DoesNotExist:
            pass
    else:
        session_key = request.session.session_key
        if session_key:
            try:
                cart = Cart.objects.get(session_key=session_key)
                cart_count = cart.total_items
            except Cart.DoesNotExist:
                pass
    
    return {
        'categories': categories,
        'site_settings': settings,
        'cart_count': cart_count,
    }
