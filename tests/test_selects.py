"""Тесты расширения selects: виджеты и JSON-endpoint."""

import json

import pytest
from django import forms
from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import ImproperlyConfigured
from django.test import RequestFactory

from django_modules.selects import (
    SearchableMultiSelect,
    SearchableSelect,
    SelectOptionsMixin,
    TagSelect,
    apply_searchable_multi_select,
    apply_searchable_select,
)


# ── Виджеты ──────────────────────────────────────────────────────


def test_searchable_select_attrs():
    widget = SearchableSelect(
        mode="remote",
        search_url="/options/",
        placeholder="Выберите",
        parent="#parent",
        parent_param="organization",
    )

    assert widget.attrs["data-select"] == "true"
    assert widget.attrs["data-select-mode"] == "remote"
    assert widget.attrs["data-select-url"] == "/options/"
    assert widget.attrs["data-select-parent"] == "#parent"
    assert widget.attrs["data-select-parent-param"] == "organization"


def test_local_select_renders_choices():
    class Form(forms.Form):
        value = forms.ChoiceField(
            choices=[("1", "Первый"), ("2", "Второй")],
            widget=SearchableSelect(mode="local"),
        )

    html = Form().as_p()

    assert "Первый" in html
    assert "Второй" in html
    assert 'data-select-mode="local"' in html


def test_multi_select_reads_list():
    class Form(forms.Form):
        values = forms.MultipleChoiceField(
            choices=[("1", "Первый"), ("2", "Второй")],
            widget=SearchableMultiSelect(mode="local"),
        )

    form = Form(data={"values": ["1", "2"]})

    assert form.is_valid()
    assert form.cleaned_data["values"] == ["1", "2"]


def test_tag_select_marker():
    widget = TagSelect()

    assert widget.attrs["data-select-tags"] == "true"


def test_apply_helpers_preserve_choices():
    class Form(forms.Form):
        single = forms.ChoiceField(choices=[("1", "Первый")])
        multi = forms.MultipleChoiceField(choices=[("1", "Первый")])

    form = Form()
    single = apply_searchable_select(form.fields["single"], mode="local")
    multi = apply_searchable_multi_select(form.fields["multi"], mode="local")

    assert isinstance(single, SearchableSelect)
    assert isinstance(multi, SearchableMultiSelect)
    assert single.choices == [("1", "Первый")]
    assert form.fields["single"].widget is single


# ── JSON-endpoint ────────────────────────────────────────────────


class GroupOptions(SelectOptionsMixin):
    model = Group
    permission_required = "auth.view_group"
    search_fields = ("name",)
    ordering = ("name",)


class OpenGroupOptions(SelectOptionsMixin):
    model = Group
    ordering = ("name",)


@pytest.fixture
def groups(db):
    return [
        Group.objects.create(name="alpha"),
        Group.objects.create(name="beta"),
        Group.objects.create(name="gamma"),
    ]


@pytest.fixture
def viewer(db):
    user = User.objects.create_user(username="viewer", password="secret")
    permission = Permission.objects.get(codename="view_group")
    user.user_permissions.add(permission)
    return user


def _call(view_class, user, params=None):
    request = RequestFactory().get("/options/", params or {})
    request.user = user
    return view_class.as_view()(request)


def test_endpoint_returns_options_and_has_more(groups, viewer):
    response = _call(GroupOptions, viewer)

    assert response.status_code == 200
    data = json.loads(response.content)
    assert [option["text"] for option in data["options"]] == [
        "alpha",
        "beta",
        "gamma",
    ]
    assert data["has_more"] is False


def test_endpoint_search_and_limit(groups, viewer):
    response = _call(GroupOptions, viewer, {"q": "a", "limit": "1"})
    data = json.loads(response.content)

    assert len(data["options"]) == 1
    assert data["has_more"] is True


def test_endpoint_selected_values_are_prepended(groups, viewer):
    selected = groups[-1]
    response = _call(GroupOptions, viewer, {"selected": [str(selected.pk)]})
    data = json.loads(response.content)

    assert data["options"][0] == {"value": str(selected.pk), "text": "gamma"}


def test_endpoint_forbidden_without_permission(groups):
    anonymous = User.objects.create_user(username="anon", password="secret")
    response = _call(GroupOptions, anonymous)

    assert response.status_code == 403
    assert json.loads(response.content) == {"options": [], "has_more": False}


def test_endpoint_open_when_permission_is_empty(groups):
    response = _call(OpenGroupOptions, None)

    assert response.status_code == 200
    assert len(json.loads(response.content)["options"]) == 3


def test_endpoint_requires_model():
    class Broken(SelectOptionsMixin):
        pass

    request = RequestFactory().get("/options/")
    with pytest.raises(ImproperlyConfigured):
        Broken.as_view()(request)


def test_endpoint_custom_search_filter_hook(groups, viewer):
    from django.db.models import Q

    class ExactName(GroupOptions):
        def get_search_filter(self, query):
            return Q(name__iexact=query)

    response = _call(ExactName, viewer, {"q": "beta"})
    data = json.loads(response.content)

    assert [option["text"] for option in data["options"]] == ["beta"]
