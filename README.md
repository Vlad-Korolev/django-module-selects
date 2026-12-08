# selects — селекты Tom Select

> Готовое к копированию Django-приложение: папка `selects/` копируется в `apps/modules/selects/`.

Виджеты Django-форм на [Tom Select](https://tom-select.js.org/) и базовый
JSON-endpoint для удалённого поиска. Без моделей, миграций и схемы.

## Возможности

- `SearchableSelect` — одиночный выбор, локальный или удалённый поиск.
- `SearchableMultiSelect` — множественный выбор.
- `TagSelect` — свободные теги.
- `apply_searchable_select` / `apply_searchable_multi_select` — замена виджета
  у существующего поля с сохранением `choices`.
- Каскад `parent` → `child` по `pk`.
- `SelectOptionsMixin` — JSON-endpoint с правами, `q`, `limit`, `selected`.
- Tom Select 2.4.3 + Bootstrap 5 тема вендорятся локально.

## Состав

```text
selects/
├── widgets.py            # SearchableSelect, SearchableMultiSelect, TagSelect
├── views.py              # SelectOptionsMixin
├── templates/            # нет: только виджет и статика
└── static/selects/
    ├── tom-select/       # Tom Select 2.4.3, тема Bootstrap 5, LICENSE
    └── js/selects.js     # инициализация, remote, каскад, HTMX-lifecycle
```

## Копирование в проект

Скопируйте папку `selects/` из этого репозитория в `apps/modules/selects/`
проекта:

```powershell
Copy-Item -Recurse ".\selects" "D:\path\to\project\apps\modules\selects"
```

`apps/modules/__init__.py` — пустой файл (создайте, если его нет).

```python
INSTALLED_APPS += ["apps.modules.selects"]
```

Импорты в проекте:

```python
from apps.modules.selects import ...
```

`AppConfig.name` вычисляется через `__package__`, поэтому приложение работает
по любому пути: важно, чтобы импорт и запись в `INSTALLED_APPS` совпадали.

## Виджеты

```python
from apps.modules.selects import apply_searchable_select

apply_searchable_select(
    form.fields["organization"],
    mode="remote",                                  # local | remote
    search_url=reverse("organizations:organization_options"),
    placeholder="— выберите организацию —",
    attrs={"class": "form-select"},
)
```

- `mode="local"` — все варианты в HTML, поиск на клиенте;
- `mode="remote"` — поиск на сервере через `search_url`;
- `parent` / `parent_param` — каскад: CSS-id родителя и имя GET-параметра;
- `page_size`, `min_input`, `allow_clear` — параметры поведения;
- `create_url` — зарезервировано для создания значений.

Для `choices`-полей (`status`, `type`) используйте локальный режим:

```python
apply_searchable_select(
    form.fields["status"],
    mode="local",
    placeholder="— выберите статус —",
    allow_clear=False,
    attrs={"class": "form-select"},
)
```

`SearchableMultiSelect` — множественный выбор; `TagSelect` — свободные теги
(создание значений на клиенте).

## JSON-контракт

```text
GET <search_url>?q=<строка>&limit=20&parent=<pk>&selected=<pk>
→ {"options": [{"value": "<pk>", "text": "<подпись>"}], "has_more": false}
```

- `value` — всегда `pk`, как ожидает `ModelChoiceField`;
- `selected` добавляется в начало выдачи (архивные/старые значения);
- `limit` ограничивается `max_limit`;
- `403` — без прав, с пустым списком (без редиректа).

### Endpoint

```python
from apps.modules.selects import SelectOptionsMixin

class OrganizationOptionsView(SelectOptionsMixin):
    model = Organization
    permission_required = "organizations.view_organization"
    search_fields = ("name", "inn")
    ordering = ("name",)
    default_limit = 20
    max_limit = 50

    def get_label(self, obj):
        return f"{obj.name} ({obj.inn})"
```

```python
path("options/organizations/", OrganizationOptionsView.as_view(), name="organization_options"),
```

Права проверяются через `user.has_perm()`, поэтому работают и стандартные
права Django, и `django-rules` (если его backend подключён). Для
нестандартной проверки:

```python
DM_SELECTS_PERMISSION_CHECK = "myapp.permissions.check_select_access"
# функция (request, permission) -> bool
```

Хуки: `get_queryset()`, `get_label(obj)`, `get_search_filter(query)`,
`get_selected_objects()`, `get_limit()`, `has_permission()`.

## Каскад

```python
apply_searchable_select(
    form.fields["department"],
    mode="remote",
    search_url=reverse("organizations:department_options_json"),
    parent=f"#{form.uid}_organization",
    parent_param="organization",
)
```

При изменении родителя дочерний список очищается, при пустом родителе —
блокируется, при заполненном — загружается первая страница.

## HTMX

`selects.js` инициализирует `[data-select]` на `DOMContentLoaded` и
`htmx:afterSettle`, уничтожает инстансы на `htmx:beforeCleanupElement`.
Поэтому селекты работают в модалках и после перерисовки формы с ошибками.

## Требования

- Django ≥ 4.2;
- Bootstrap 5.3 — для темы `tom-select.bootstrap5.css`;
- HTMX 1.9+ — для повторной инициализации после swap.

## Тесты

```bash
pip install -r requirements-dev.txt
pytest tests/test_selects.py
```

## Миграция из `apps.extensions`

Импорты: `apps.extensions.selects...` → `apps.modules.selects...`.

Шаблонов у модуля нет: только виджеты и статика Tom Select.
`SelectOptionsMixin` больше не зависит от `app.mixins.permissions`.

## Обновление копии

1. Возьмите новый тег в этом репозитории.
2. Сравните папку модуля с копией в проекте.
3. Перенесите изменения, сохранив локальные правки проекта.
4. Обновите `UPSTREAM.md` в копии и прогоните тесты проекта.

## Ограничения

- Django admin использует свой Select2 — расширение туда не подключается.
- `TagSelect` пока не создаёт значения на сервере: только клиентская модель.
- `value` обязан быть `pk`; произвольные строковые ключи не поддерживаются.

