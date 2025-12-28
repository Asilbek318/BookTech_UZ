# app/management/commands/setup_site.py

from django.core.management.base import BaseCommand
from app.models import SiteSettings, Region, District


class Command(BaseCommand):
    help = 'Sayt sozlamalarini va viloyatlarni yaratish'

    def handle(self, *args, **options):
        # Site settings
        settings, created = SiteSettings.objects.get_or_create(
            pk=1,
            defaults={
                'site_name': 'BookTech.uz',
                'site_tagline': 'Kitoblar va Texnologiya Do\'koni',
                'site_description': 'O\'zbekistondagi eng yaxshi kitoblar, texnika va IT kurslari platformasi',
                'email': 'info@booktech.uz',
                'phone': '+998901234567',
                'address': 'Toshkent shahri, Chilonzor tumani',
                'telegram': 'https://t.me/booktech_uz',
                'instagram': 'https://instagram.com/booktech.uz',
                'free_shipping_threshold': 100000,
                'default_shipping_cost': 15000,
            }
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS('✅ Sayt sozlamalari yaratildi'))
        else:
            self.stdout.write('⏭️  Sayt sozlamalari mavjud')

        # Viloyatlar
        regions_data = [
            {'name': 'Toshkent shahri', 'code': 'TAS', 'shipping_cost': 10000},
            {'name': 'Toshkent viloyati', 'code': 'TOV', 'shipping_cost': 15000},
            {'name': 'Andijon', 'code': 'AND', 'shipping_cost': 20000},
            {'name': 'Buxoro', 'code': 'BUX', 'shipping_cost': 25000},
            {'name': 'Farg\'ona', 'code': 'FAR', 'shipping_cost': 20000},
            {'name': 'Jizzax', 'code': 'JIZ', 'shipping_cost': 18000},
            {'name': 'Xorazm', 'code': 'XOR', 'shipping_cost': 30000},
            {'name': 'Namangan', 'code': 'NAM', 'shipping_cost': 20000},
            {'name': 'Navoiy', 'code': 'NAV', 'shipping_cost': 25000},
            {'name': 'Qashqadaryo', 'code': 'QAS', 'shipping_cost': 25000},
            {'name': 'Samarqand', 'code': 'SAM', 'shipping_cost': 20000},
            {'name': 'Sirdaryo', 'code': 'SIR', 'shipping_cost': 18000},
            {'name': 'Surxondaryo', 'code': 'SUR', 'shipping_cost': 28000},
            {'name': 'Qoraqalpog\'iston', 'code': 'QAR', 'shipping_cost': 35000},
        ]

        regions_created = 0
        for region_data in regions_data:
            region, created = Region.objects.get_or_create(
                code=region_data['code'],
                defaults={
                    'name': region_data['name'],
                    'shipping_cost': region_data['shipping_cost'],
                    'is_active': True,
                }
            )
            if created:
                regions_created += 1

        self.stdout.write(self.style.SUCCESS(f'✅ {regions_created} ta viloyat yaratildi'))
        
        # Toshkent shahri tumanlari
        tashkent = Region.objects.filter(code='TAS').first()
        if tashkent:
            districts = [
                'Bektemir', 'Chilonzor', 'Mirzo Ulug\'bek', 'Mirobod',
                'Olmazor', 'Sergeli', 'Shayxontohur', 'Uchtepa',
                'Yakkasaroy', 'Yongi Hayot', 'Yunusobod'
            ]
            
            districts_created = 0
            for district_name in districts:
                district, created = District.objects.get_or_create(
                    region=tashkent,
                    name=district_name,
                    defaults={'is_active': True}
                )
                if created:
                    districts_created += 1
            
            self.stdout.write(self.style.SUCCESS(f'✅ {districts_created} ta tuman yaratildi'))

        self.stdout.write(self.style.SUCCESS('\n🎉 Sayt sozlamalari muvaffaqiyatli yaratildi!'))
