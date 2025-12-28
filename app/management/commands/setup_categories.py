# app/management/commands/setup_categories.py

from django.core.management.base import BaseCommand
from app.models import Category


class Command(BaseCommand):
    help = 'Asosiy kategoriyalarni yaratish'

    def handle(self, *args, **options):
        categories_data = [
            {
                'name': 'Kitoblar',
                'slug': 'kitoblar',
                'icon': '📚',
                'order': 1,
                'children': [
                    {'name': 'Badiiy adabiyot', 'slug': 'badiiy-adabiyot', 'icon': '📖'},
                    {'name': 'Ilmiy kitoblar', 'slug': 'ilmiy-kitoblar', 'icon': '🔬'},
                    {'name': 'Dasturlash', 'slug': 'dasturlash-kitoblar', 'icon': '💻'},
                    {'name': 'Biznes', 'slug': 'biznes-kitoblar', 'icon': '📈'},
                    {'name': 'Bolalar uchun', 'slug': 'bolalar-kitoblar', 'icon': '🧒'},
                ]
            },
            {
                'name': 'Texnika',
                'slug': 'texnika',
                'icon': '💻',
                'order': 2,
                'children': [
                    {'name': 'Noutbuklar', 'slug': 'noutbuklar', 'icon': '💻'},
                    {'name': 'Kompyuterlar', 'slug': 'kompyuterlar', 'icon': '🖥️'},
                    {'name': 'Monitorlar', 'slug': 'monitorlar', 'icon': '🖥️'},
                    {'name': 'Klaviaturalar', 'slug': 'klaviaturalar', 'icon': '⌨️'},
                    {'name': 'Sichqonchalar', 'slug': 'sichqonchalar', 'icon': '🖱️'},
                ]
            },
            {
                'name': 'Telefonlar',
                'slug': 'telefonlar',
                'icon': '📱',
                'order': 3,
                'children': [
                    {'name': 'Smartfonlar', 'slug': 'smartfonlar', 'icon': '📱'},
                    {'name': 'Planshetlar', 'slug': 'planshetlar', 'icon': '📱'},
                    {'name': 'Aksessuarlar', 'slug': 'telefon-aksessuarlar', 'icon': '🎧'},
                    {'name': 'Quvvatlagichlar', 'slug': 'quvvatlagichlar', 'icon': '🔋'},
                ]
            },
            {
                'name': 'Audio',
                'slug': 'audio',
                'icon': '🎧',
                'order': 4,
                'children': [
                    {'name': 'Quloqchinlar', 'slug': 'quloqchinlar', 'icon': '🎧'},
                    {'name': 'Kolonkalar', 'slug': 'kolonkalar', 'icon': '🔊'},
                    {'name': 'Mikrofonlar', 'slug': 'mikrofonlar', 'icon': '🎤'},
                ]
            },
            {
                'name': 'O\'yin',
                'slug': 'oyin',
                'icon': '🎮',
                'order': 5,
                'children': [
                    {'name': 'Gaming noutbuklar', 'slug': 'gaming-noutbuklar', 'icon': '💻'},
                    {'name': 'O\'yin konsollari', 'slug': 'oyin-konsollari', 'icon': '🎮'},
                    {'name': 'Gaming aksessuarlar', 'slug': 'gaming-aksessuarlar', 'icon': '🕹️'},
                ]
            },
        ]

        created_count = 0
        
        for cat_data in categories_data:
            children = cat_data.pop('children', [])
            
            parent, created = Category.objects.get_or_create(
                slug=cat_data['slug'],
                defaults={
                    'name': cat_data['name'],
                    'icon': cat_data['icon'],
                    'order': cat_data['order'],
                    'is_active': True,
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(f"✅ Yaratildi: {parent.name}")
            else:
                self.stdout.write(f"⏭️  Mavjud: {parent.name}")
            
            # Bolalar kategoriyalarini yaratish
            for i, child_data in enumerate(children):
                child, child_created = Category.objects.get_or_create(
                    slug=child_data['slug'],
                    defaults={
                        'name': child_data['name'],
                        'icon': child_data['icon'],
                        'parent': parent,
                        'order': i + 1,
                        'is_active': True,
                    }
                )
                
                if child_created:
                    created_count += 1
                    self.stdout.write(f"  ✅ Yaratildi: {child.name}")
                else:
                    self.stdout.write(f"  ⏭️  Mavjud: {child.name}")

        self.stdout.write(self.style.SUCCESS(f"\n🎉 Jami {created_count} ta kategoriya yaratildi!"))
