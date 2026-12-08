# django_modules/selects/views.py
"""Базовый JSON-endpoint для удалённого поиска вариантов (Tom Select)."""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db.models import Q
from django.http import JsonResponse
from django.utils.module_loading import import_string
from django.views.generic import View


class SelectOptionsMixin(View):
    """
    Отдаёт варианты для Tom Select в формате::

        {"options": [{"value": "<pk>", "text": "<подпись>"}], "has_more": false}

    Контракт ``value`` — всегда ``pk``, как ожидает ``ModelChoiceField``.

    Настройки класса:

    * ``model`` — модель, из которой берутся варианты (обязательно);
    * ``permission_required`` — право или кортеж прав; пусто — доступ открыт;
    * ``search_fields`` — поля для ``icontains``-поиска по ``q``;
    * ``ordering`` — сортировка выдачи;
    * ``default_limit`` / ``max_limit`` — размер страницы и верхняя граница;
    * ``get_label(obj)`` — подпись варианта, по умолчанию ``str(obj)``.

    Проверка прав использует ``user.has_perm()``, поэтому работает и с
    ``django-rules`` (если его backend подключён), и со стандартными правами
    Django. Для нестандартной проверки задайте настройку
    ``DM_SELECTS_PERMISSION_CHECK`` — import-string функции
    ``(request, permission) -> bool``.
    """

    model = None
    permission_required: str | tuple[str, ...] = ""
    search_fields: tuple[str, ...] = ()
    ordering: tuple[str, ...] = ("name",)
    default_limit: int = 20
    max_limit: int = 50
    options_key: str = "options"
    has_more_key: str = "has_more"

    # ── Права ────────────────────────────────────────────────────

    def dispatch(self, request, *args, **kwargs):
        if not self.has_permission():
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

    def has_permission(self) -> bool:
        """Проверяет ``permission_required``; пустое значение — доступ открыт."""
        if not self.permission_required:
            return True

        user = getattr(self.request, "user", None)
        if not user or not user.is_authenticated:
            return False

        checker_path = getattr(settings, "DM_SELECTS_PERMISSION_CHECK", "")
        if checker_path:
            checker = import_string(checker_path)
            return bool(checker(self.request, self.permission_required))

        permissions = self.permission_required
        if isinstance(permissions, str):
            permissions = (permissions,)
        return all(user.has_perm(permission) for permission in permissions)

    def handle_no_permission(self):
        """Отдаёт пустой JSON с 403 вместо редиректа на login."""
        return JsonResponse(
            {self.options_key: [], self.has_more_key: False}, status=403
        )

    # ── Данные ───────────────────────────────────────────────────

    def get_queryset(self):
        if self.model is None:
            raise ImproperlyConfigured(
                f"{type(self).__name__}: задайте model или переопределите get_queryset()"
            )
        return self.model.objects.all()

    def get_label(self, obj) -> str:
        """Подпись варианта в выпадающем списке."""
        return str(obj)

    def get_search_filter(self, query: str) -> Q:
        """Собирает OR-условие по ``search_fields``."""
        condition = Q()
        for field in self.search_fields:
            condition |= Q(**{f"{field}__icontains": query})
        return condition

    def get_limit(self) -> int:
        """Безопасный ``limit`` из запроса."""
        try:
            limit = int(self.request.GET.get("limit", self.default_limit))
        except (TypeError, ValueError):
            limit = self.default_limit
        return max(1, min(limit, self.max_limit))

    def get_selected_objects(self) -> list:
        """Объекты из ``?selected=`` — чтобы вернуть подписи уже выбранных."""
        selected = [
            value for value in self.request.GET.getlist("selected") if value
        ]
        if not selected:
            return []
        try:
            return list(self.get_queryset().filter(pk__in=selected))
        except (TypeError, ValueError, ValidationError):
            # Некорректный pk не должен ломать весь endpoint.
            return []

    def get(self, request, *args, **kwargs):
        query = request.GET.get("q", "").strip()
        queryset = self.get_queryset()

        if query and self.search_fields:
            queryset = queryset.filter(self.get_search_filter(query))

        if self.ordering:
            queryset = queryset.order_by(*self.ordering)

        limit = self.get_limit()

        options = [
            {"value": str(obj.pk), "text": self.get_label(obj)}
            for obj in self.get_selected_objects()
        ]

        page = list(queryset[: limit + 1])
        has_more = len(page) > limit
        page = page[:limit]

        seen = {option["value"] for option in options}
        for obj in page:
            value = str(obj.pk)
            if value in seen:
                continue
            options.append({"value": value, "text": self.get_label(obj)})
            seen.add(value)

        return JsonResponse(
            {
                self.options_key: options,
                self.has_more_key: has_more,
            }
        )
