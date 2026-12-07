import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from drf_serialization_magic import RenderSerialization
from tests.models import Product
from tests.serializers import ProductSerializer

PAGINATED = {"DEFAULT_PAGINATION_CLASS": "tests.pagination.TwoPerPage"}

factory = APIRequestFactory()


@pytest.fixture
def products(db):
    return [Product.objects.create(name="product-{}".format(i)) for i in range(3)]


class ProductViewSet(GenericViewSet):
    @RenderSerialization(serializer_cls=ProductSerializer)
    def list(self, request):
        return Product.objects.all()

    @RenderSerialization(serializer_cls=ProductSerializer)
    def retrieve(self, request, pk):
        return Product.objects.get(pk=pk)


list_view = ProductViewSet.as_view({"get": "list"})
detail_view = ProductViewSet.as_view({"get": "retrieve"})


def test_single_object_is_wrapped_in_data(products):
    resp = detail_view(factory.get("/"), pk=products[0].pk)

    assert resp.status_code == 200
    assert resp.data == {
        "data": {"id": products[0].pk, "name": "product-0", "code": "", "released_on": None}
    }


def test_queryset_without_pagination_returns_all_data(products):
    resp = list_view(factory.get("/"))

    assert resp.status_code == 200
    assert [p["name"] for p in resp.data["data"]] == ["product-0", "product-1", "product-2"]


@override_settings(REST_FRAMEWORK=PAGINATED)
def test_queryset_is_paginated_with_settings_paginator(products):
    resp = list_view(factory.get("/", {"page": 2}))

    assert resp.data["count"] == 3
    assert resp.data["previous"] is not None
    assert [p["name"] for p in resp.data["results"]] == ["product-2"]


@override_settings(REST_FRAMEWORK=PAGINATED)
def test_empty_queryset_is_paginated(db):
    resp = list_view(factory.get("/"))

    assert resp.data["count"] == 0
    assert resp.data["results"] == []


@override_settings(REST_FRAMEWORK=PAGINATED)
def test_list_of_dicts_without_serializer_is_paginated():
    @api_view(["GET"])
    @RenderSerialization()
    def view(request):
        return [{"n": 1}, {"n": 2}, {"n": 3}]

    resp = view(factory.get("/"))

    assert resp.data["count"] == 3
    assert resp.data["results"] == [{"n": 1}, {"n": 2}]


def test_custom_paginator_class(products):
    class OnePerPage(PageNumberPagination):
        page_size = 1

    class View(APIView):
        @RenderSerialization(serializer_cls=ProductSerializer, paginator=OnePerPage)
        def get(self, request):
            return Product.objects.all()

    resp = View.as_view()(factory.get("/"))

    assert resp.data["count"] == 3
    assert len(resp.data["results"]) == 1


def test_paginator_is_not_shared_between_requests():
    paginator = PageNumberPagination()
    handler = RenderSerialization(paginator=paginator)

    first, second = handler.get_paginator(), handler.get_paginator()

    assert first is not second
    assert first is not paginator
    assert RenderSerialization(paginator=PageNumberPagination).get_paginator() is not None


def test_dict_without_serializer_is_returned_as_is():
    @api_view(["GET"])
    @RenderSerialization()
    def view(request):
        return {"status": "ok"}

    assert view(factory.get("/")).data == {"status": "ok"}


def test_response_is_passed_through():
    @api_view(["GET"])
    @RenderSerialization(serializer_cls=ProductSerializer)
    def view(request):
        return Response({"raw": True}, status=201)

    resp = view(factory.get("/"))

    assert resp.status_code == 201
    assert resp.data == {"raw": True}


def test_model_without_serializer_is_improperly_configured(products):
    @RenderSerialization()
    def view(request):
        return products[0]

    with pytest.raises(ImproperlyConfigured):
        view(factory.get("/"))


def test_request_is_found_with_extra_positional_args():
    @api_view(["GET"])
    @RenderSerialization()
    def view(request, slug):
        return {"slug": slug, "path": request.path}

    resp = view(factory.get("/abc/"), "abc")

    assert resp.data == {"slug": "abc", "path": "/abc/"}


def test_serializer_context_has_request_and_view(products):
    seen = {}

    class ContextSerializer(ProductSerializer):
        def to_representation(self, instance):
            seen.update(self.context)
            return super().to_representation(instance)

    class View(APIView):
        @RenderSerialization(serializer_cls=ContextSerializer)
        def get(self, request):
            return products[0]

    View.as_view()(factory.get("/"))

    assert seen["request"] is not None
    assert isinstance(seen["view"], View)


class TestErrors:
    def call(self, exc, **kwargs):
        @api_view(["GET"])
        @RenderSerialization(**kwargs)
        def view(request):
            raise exc

        return view(factory.get("/"))

    def test_field_errors(self):
        resp = self.call(ValidationError({"name": ["This field is required."]}))

        assert resp.status_code == 422
        assert resp.data == {
            "errors": [{"field": "name", "detail": ["This field is required."]}],
            "message": "Validation Error!",
        }

    def test_plain_string_error(self):
        resp = self.call(ValidationError("Something is wrong"))

        assert resp.status_code == 422
        assert resp.data["errors"] == [
            {"field": "non_field_errors", "detail": ["Something is wrong"]}
        ]

    def test_many_serializer_errors(self):
        resp = self.call(ValidationError([{}, {"name": ["Too long."]}]))

        assert resp.data["errors"] == [[], [{"field": "name", "detail": ["Too long."]}]]

    def test_custom_message_and_status(self):
        resp = self.call(
            ValidationError({"name": ["Bad."]}),
            error_messages="Invalid product",
            error_status=400,
        )

        assert resp.status_code == 400
        assert resp.data["message"] == "Invalid product"
