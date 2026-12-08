# django_module/selects/__init__.py
"""Селекты на Tom Select: виджеты и JSON-endpoint для удалённого поиска."""
__version__ = "2.0.0"


from .views import SelectOptionsMixin
from .widgets import (
    SearchableMultiSelect,
    SearchableSelect,
    TagSelect,
    apply_searchable_multi_select,
    apply_searchable_select,
)

__all__ = [
    "SearchableMultiSelect",
    "SearchableSelect",
    "SelectOptionsMixin",
    "TagSelect",
    "apply_searchable_multi_select",
    "apply_searchable_select",
]
