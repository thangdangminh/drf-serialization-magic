import datetime

import pytest
from django.core.exceptions import ImproperlyConfigured
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.viewsets import GenericViewSet

from drf_serialization_magic import RenderSerialization, ValidateSerialization
from tests.models import Product
from tests.serializers import (
    ProductCreateSerializer,
    ProductLookUpSerializer,
    ProductSerializer,
)

factory = APIRequestFactory()


def call_echo(request, **decorator_kwargs):
    # A view that returns whatever ValidateSerialization passed to it
    @api_view(["GET", "POST"])
    @ValidateSerialization(serializer_cls=ProductLookUpSerializer, **decorator_kwargs)
    def view(request, **kwargs):
        return Response(kwargs)

    return view(request)


def test_query_params_are_validated():
    resp = call_echo(factory.get("/", {"code": "007"}), location="query")

    assert resp.status_code == 200
    assert resp.data == {"query": {"code": "007"}}


def test_query_values_are_not_coerced_to_numbers():
    resp = call_echo(factory.get("/", {"code": "Infinity"}), location="query")

    assert resp.data["query"]["code"] == "Infinity"


def test_repeated_query_params_fill_list_field():
    resp = call_echo(factory.get("/?name=a&name=b"), location="query")

    assert resp.data["query"]["name"] == ["a", "b"]


def test_validated_data_is_passed_to_view():
    resp = call_echo(factory.get("/", {"released_on": "2022-12-31"}), location="query")

    # validated_data keeps python types, `.data` would have returned a string
    assert resp.data["query"]["released_on"] == datetime.date(2022, 12, 31)


def test_custom_to_key():
    resp = call_echo(factory.get("/", {"code": "x"}), location="query", to_key="filters")

    assert resp.data == {"filters": {"code": "x"}}


def test_invalid_query_returns_422():
    resp = call_echo(factory.get("/", {"released_on": "not-a-date"}), location="query")

    assert resp.status_code == 422
    assert resp.data["errors"][0]["field"] == "released_on"
    assert resp.data["message"] == "Validation Error!"


def test_header_location_is_a_deprecated_alias_for_query():
    with pytest.warns(DeprecationWarning):
        handler = ValidateSerialization(serializer_cls=ProductLookUpSerializer, location="header")

    assert handler.location == "query"


@pytest.mark.parametrize("location", [None, "headers", "params"])
def test_unknown_location_is_improperly_configured(location):
    with pytest.raises(ImproperlyConfigured):
        ValidateSerialization(serializer_cls=ProductLookUpSerializer, location=location)


def test_serializer_cls_is_required():
    with pytest.raises(ImproperlyConfigured):
        ValidateSerialization(location="body")


class ProductViewSet(GenericViewSet):
    @RenderSerialization(serializer_cls=ProductSerializer)
    @ValidateSerialization(serializer_cls=ProductCreateSerializer, location="body")
    def create(self, request, data):
        return Product.objects.create(**data)

    @RenderSerialization(serializer_cls=ProductSerializer)
    @ValidateSerialization(serializer_cls=ProductLookUpSerializer, location="query")
    def list(self, request, query):
        if query.get("code") == "forbidden":
            raise ValidationError({"code": ["This code is forbidden."]})
        return Product.objects.filter(name__in=query.get("name", []))


@pytest.mark.django_db
def test_body_validation_combined_with_render():
    view = ProductViewSet.as_view({"post": "create"})

    resp = view(factory.post("/", {"name": "chair", "released_on": "2023-01-01"}, format="json"))

    assert resp.status_code == 200
    assert resp.data["data"]["name"] == "chair"
    assert resp.data["data"]["released_on"] == "2023-01-01"
    assert Product.objects.get().released_on == datetime.date(2023, 1, 1)


@pytest.mark.django_db
def test_invalid_body_returns_422():
    view = ProductViewSet.as_view({"post": "create"})

    resp = view(factory.post("/", {"name": "x" * 21}, format="json"))

    assert resp.status_code == 422
    assert resp.data["errors"][0]["field"] == "name"
    assert not Product.objects.exists()


@pytest.mark.django_db
def test_list_lookup_combined_with_render():
    Product.objects.create(name="a")
    Product.objects.create(name="b")
    Product.objects.create(name="c")
    view = ProductViewSet.as_view({"get": "list"})

    resp = view(factory.get("/?name=a&name=c"))

    assert [p["name"] for p in resp.data["data"]] == ["a", "c"]


@pytest.mark.django_db
def test_validation_error_raised_in_view_is_wrapped():
    view = ProductViewSet.as_view({"get": "list"})

    resp = view(factory.get("/", {"code": "forbidden"}))

    assert resp.status_code == 422
    assert resp.data["errors"] == [{"field": "code", "detail": ["This code is forbidden."]}]
