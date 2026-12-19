from datetime import timedelta

from django import forms
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from django.views.decorators.cache import never_cache
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from app.accounts.api import profile_data
from app.accounts.models import TeacherApplication
from app.common.http import checked


class ApplicationForm(forms.Form):
    kind = forms.ChoiceField(choices=TeacherApplication.Kind.choices, required=False)
    contact = forms.CharField(max_length=300)
    notes = forms.CharField(max_length=3000, required=False)
    photo = forms.FileField()

    def clean_photo(self):
        photo = self.cleaned_data['photo']
        if photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Размер фото должен быть не больше 5 МБ.')
        image = forms.ImageField().clean(photo)
        if image.image.format not in ('JPEG', 'PNG', 'WEBP'):
            raise forms.ValidationError('Загрузите фото в формате JPEG, PNG или WebP.')
        return image


class OrganizationApplicationForm(ApplicationForm):
    organization_name = forms.CharField(max_length=500)
    legal_address = forms.CharField(max_length=1000)
    inn = forms.RegexField(r'\A(?:[0-9]{10}|[0-9]{12})\Z',
                           error_messages={'invalid': 'Введите 10 или 12 цифр ИНН.'})
    contact = forms.RegexField(r'\A[+]?[0-9 ()-]+\Z', max_length=40,
                               error_messages={'invalid': 'Введите контактный телефон.'})
    website = forms.URLField(required=False, max_length=500, assume_scheme='https')

    def clean_contact(self):
        phone = self.cleaned_data['contact']
        if not 7 <= sum(c.isdigit() for c in phone) <= 15:
            raise forms.ValidationError('Введите контактный телефон с кодом города или страны.')
        return phone


def account_details(user):
    data = profile_data(user)
    profile = getattr(user, 'profile', None)
    birthday = profile.birth_date if profile else None
    organization = data['organization']
    return {
        'Логин': user.username, 'Email': user.email,
        'Фамилия': data['surname1'] or user.last_name, 'Имя': data['name'] or user.first_name,
        'Отчество': data['surname2'], 'Дата рождения': birthday.isoformat() if birthday else '',
        'Муниципалитет': data['region'], 'Организация': organization['name'] if organization else data['school'],
        'Должность': data['position'],
        'Роль': {'teacher': 'Педагог', 'child': 'Пользователь', 'admin': 'Администратор'}.get(data['role'], ''),
        'Организация подтверждена': 'Да' if data['organization_confirmed'] else 'Нет',
        'Участвует в рейтинге': 'Да' if data['competition_enabled'] else 'Нет',
    }


def missing_profile_fields(account):
    return [label for label in ('Фамилия', 'Имя', 'Отчество', 'Email') if not account[label].strip()]


def next_submission(user):
    latest = TeacherApplication.objects.filter(user=user).values_list('created_at', flat=True).first()
    if latest:
        available = latest + timedelta(hours=72)
        if available > timezone.now():
            return available


@never_cache
@api_view(['GET', 'POST'])
@parser_classes([MultiPartParser])
@permission_classes([IsAuthenticated])
def teacher_applications(request):
    if request.method == 'GET':
        account = account_details(request.user)
        return Response({'account': account, 'missing_fields': missing_profile_fields(account),
                         'available_at': next_submission(request.user)})
    organization = request.data.get('kind') == TeacherApplication.Kind.ORGANIZATION
    form = OrganizationApplicationForm if organization else ApplicationForm
    fields = checked(form(request.data, request.FILES)).cleaned_data
    photo = fields['photo']
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=request.user.pk)
        available = next_submission(user)
        if available:
            return Response({'detail': 'С аккаунта можно подать одну заявку за 72 часа.', 'available_at': available}, status=429)
        account = account_details(user)
        missing = missing_profile_fields(account)
        if missing:
            raise ValidationError({'detail': 'Для подачи заявки заполните профиль.', 'missing_fields': missing})
        application = TeacherApplication.objects.create(
            user=user, account=account, contact=fields['contact'], notes='' if organization else fields['notes'],
            photo=photo.read(), photo_type=photo.content_type,
            kind=fields['kind'] or TeacherApplication.Kind.TEACHER,
            **({key: fields[key] for key in ('organization_name', 'legal_address', 'inn', 'website')} if organization else {}),
        )
    return Response({'available_at': application.created_at + timedelta(hours=72)}, status=201)
