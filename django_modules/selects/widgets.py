# django_modules/selects/widgets.py
"""Виджеты Tom Select для Django-форм."""

from django import forms


class SearchableSelect(forms.Select):
    """
    Одиночный select с поиском Tom Select.

    mode="local"  — все варианты в HTML, поиск на клиенте.
    mode="remote" — поиск на сервере через search_url.
    """

    def __init__(
        self,
        attrs=None,
        *,
        mode: str = "local",
        search_url: str = "",
        placeholder: str = "— выберите —",
        min_input: int = 1,
        page_size: int = 20,
        parent: str = "",
        parent_param: str = "",
        allow_clear: bool = True,
        create_url: str = "",
        **kwargs,
    ):
        self.mode = mode
        self.search_url = search_url
        self.placeholder = placeholder
        self.allow_clear = allow_clear
        self.create_url = create_url

        base_attrs = {
            "data-select": "true",
            "data-select-mode": mode,
            "data-select-placeholder": placeholder,
            "data-select-min-input": str(min_input),
            "data-select-page-size": str(page_size),
        }
        if search_url:
            base_attrs["data-select-url"] = search_url
        if parent:
            base_attrs["data-select-parent"] = parent
        if parent_param:
            base_attrs["data-select-parent-param"] = parent_param
        if create_url:
            base_attrs["data-select-create-url"] = create_url
        if not allow_clear:
            base_attrs["data-select-allow-clear"] = "false"

        super().__init__(attrs={**base_attrs, **(attrs or {})}, **kwargs)

    def optgroups(self, name, value, attrs=None):
        if self.mode != "remote":
            return super().optgroups(name, value, attrs)

        values = [item for item in self.format_value(value) if item not in ("", None)]
        groups = []

        if self.allow_clear:
            groups.append(
                (
                    None,
                    [self.create_option(name, "", self.placeholder, not values, 0, None, attrs)],
                    0,
                )
            )

        queryset = getattr(self.choices, "queryset", None)
        field = getattr(self.choices, "field", None)
        pk_values = [item for item in values if str(item).isdigit()]
        if pk_values and queryset is not None:
            objects = {str(obj.pk): obj for obj in queryset.filter(pk__in=pk_values)}
            for index, pk in enumerate(pk_values, start=1):
                obj = objects.get(str(pk))
                if obj is None:
                    continue
                label = field.label_from_instance(obj) if field else str(obj)
                groups.append((None, [self.create_option(name, obj.pk, label, True, index, None, attrs)], index))

        return groups


class SearchableMultiSelect(SearchableSelect):
    """Множественный select с поиском и удалением выбранных."""

    allow_multiple_selected = True

    def value_from_datadict(self, data, files, name):
        try:
            return data.getlist(name)
        except AttributeError:
            return data.get(name)


class TagSelect(SearchableSelect):
    """Select для свободных тегов (создание значений на клиенте)."""

    def __init__(self, attrs=None, **kwargs):
        kwargs.setdefault("allow_clear", True)
        super().__init__(attrs={**(attrs or {}), "data-select-tags": "true"}, **kwargs)


def apply_searchable_select(field, **kwargs):
    """Заменяет виджет поля на SearchableSelect, сохраняя choices поля."""
    widget = SearchableSelect(**kwargs)
    widget.choices = field.choices
    field.widget = widget
    return widget


def apply_searchable_multi_select(field, **kwargs):
    """Заменяет виджет множественного поля на SearchableMultiSelect."""
    widget = SearchableMultiSelect(**kwargs)
    widget.choices = field.choices
    field.widget = widget
    return widget
