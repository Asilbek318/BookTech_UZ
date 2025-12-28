# app/middleware.py

from django.http import Http404, HttpResponseForbidden
from django.shortcuts import redirect
from django.contrib import messages
from django.core.cache import cache
import re
import hashlib


class SecurityMiddleware:
    """Xavfsizlik middleware - turli xujumlardan himoya"""
    
    # Bloklangan so'zlar (SQL injection, XSS va boshqalar)
    BLOCKED_PATTERNS = [
        r'<script.*?>.*?</script>',
        r'javascript:',
        r'on\w+\s*=',
        r'UNION\s+SELECT',
        r'DROP\s+TABLE',
        r'INSERT\s+INTO',
        r'DELETE\s+FROM',
        r'UPDATE\s+.*SET',
        r'--\s*$',
        r'/etc/passwd',
        r'\.\./\.\.',
        r'eval\s*\(',
        r'exec\s*\(',
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.compiled_patterns = [re.compile(p, re.IGNORECASE) for p in self.BLOCKED_PATTERNS]
    
    def __call__(self, request):
        # IP-based rate limiting for login attempts
        if request.path.endswith('/login/') and request.method == 'POST':
            ip = self.get_client_ip(request)
            if self.is_rate_limited(ip, 'login', max_attempts=5, period=300):
                return HttpResponseForbidden("Juda ko'p urinish. 5 daqiqadan keyin qayta urinib ko'ring.")
        
        # Check for malicious patterns in request
        if self.contains_malicious_content(request):
            ip = self.get_client_ip(request)
            self.log_security_event(ip, request.path, "Malicious content detected")
            return HttpResponseForbidden("Noto'g'ri so'rov.")
        
        response = self.get_response(request)
        
        # Add security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        return response
    
    def get_client_ip(self, request):
        """Mijoz IP manzilini olish"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def is_rate_limited(self, ip, action, max_attempts=5, period=300):
        """Rate limiting tekshirish"""
        key = f"ratelimit:{action}:{ip}"
        try:
            attempts = cache.get(key, 0)
            if attempts >= max_attempts:
                return True
            cache.set(key, attempts + 1, period)
        except:
            pass
        return False
    
    def contains_malicious_content(self, request):
        """Zararli kontentni tekshirish"""
        # Check GET parameters
        for key, value in request.GET.items():
            if isinstance(value, str) and self.is_malicious(value):
                return True
        
        # Check POST parameters
        for key, value in request.POST.items():
            if isinstance(value, str) and self.is_malicious(value):
                return True
        
        # Check path
        if self.is_malicious(request.path):
            return True
        
        return False
    
    def is_malicious(self, text):
        """Matnda zararli patternlarni tekshirish"""
        for pattern in self.compiled_patterns:
            if pattern.search(text):
                return True
        return False
    
    def log_security_event(self, ip, path, event_type):
        """Xavfsizlik hodisasini qayd qilish"""
        # Bu yerda logging qilish mumkin
        pass


class AdminProtectionMiddleware:
    """Admin paneliga kirishni himoya qilish"""
    
    # Bloklangan foydalanuvchi nomlari
    BLOCKED_USERNAMES = [
        'admin', 'administrator', 'root', 'superuser', 'test',
        'user', 'guest', 'demo', 'manager', 'moderator'
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Admin URL larga kirishni kuzatish
        if '/booktech-secure-admin/' in request.path or '/admin/' in request.path:
            ip = self.get_client_ip(request)
            
            # Brute force himoyasi
            if request.method == 'POST' and request.path.endswith('/login/'):
                username = request.POST.get('username', '').lower()
                
                # Bloklangan username larni tekshirish
                if username in self.BLOCKED_USERNAMES:
                    self.increment_failed_attempts(ip)
                    # Log this attempt
                
                # Failed attempts sonini tekshirish
                if self.get_failed_attempts(ip) > 10:
                    return HttpResponseForbidden(
                        "IP manzilingiz vaqtinchalik bloklangan. "
                        "30 daqiqadan keyin qayta urinib ko'ring."
                    )
        
        response = self.get_response(request)
        return response
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def increment_failed_attempts(self, ip):
        key = f"admin_failed:{ip}"
        try:
            attempts = cache.get(key, 0)
            cache.set(key, attempts + 1, 1800)  # 30 daqiqa
        except:
            pass
    
    def get_failed_attempts(self, ip):
        key = f"admin_failed:{ip}"
        try:
            return cache.get(key, 0)
        except:
            return 0


class HoneypotMiddleware:
    """Honeypot - yolg'on admin URL ni kuzatish"""
    
    HONEYPOT_PATHS = [
        '/admin/',
        '/administrator/',
        '/wp-admin/',
        '/phpmyadmin/',
        '/cpanel/',
        '/manager/',
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Honeypot URL larini tekshirish
        for path in self.HONEYPOT_PATHS:
            if request.path.startswith(path):
                ip = self.get_client_ip(request)
                self.log_honeypot_access(ip, request.path)
                # 404 qaytarish - hujumchiga ma'lumot bermaslik uchun
                raise Http404("Sahifa topilmadi")
        
        return self.get_response(request)
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def log_honeypot_access(self, ip, path):
        """Honeypot kirishni qayd qilish"""
        # Keyinchalik bu ma'lumotlarni saqlash mumkin
        print(f"[HONEYPOT] IP: {ip}, Path: {path}")
