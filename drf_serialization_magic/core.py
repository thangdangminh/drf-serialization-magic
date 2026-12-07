import copy
import functools
import warnings

from django.core.exceptions import ImproperlyConfigured
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import SerializerMetaclass
from rest_framework.settings import api_settings


class BaseSerializationHandler:
    default_error_message = _("Validation Error!")
    unknown_error_message = _("An unknown error occurred.")
    unknown_field = "unknown"
    default_error_status = 422

    def __init__(
        self,
        serializer_cls: SerializerMetaclass = None,
        paginator=None,
        error_messages=None,
        error_status=None,
    ):
        self._serializer_cls = serializer_cls
        # Can be a pagination class, an instance, or None to use the DRF settings.
        # It is resolved per request in `get_paginator`, never at import time.
        self._paginator = paginator
        self.error_messages = error_messages or self.default_error_message
        self.error_status = error_status or self.default_error_status

    def get_paginator(self):
        """
        Return a fresh paginator for the current request, or None if pagination is disabled.

        Paginators store per-request state (`page`, `request`), so a single instance
        must never be shared between requests.
        """
        paginator = self._paginator
        if paginator is None:
            paginator = api_settings.DEFAULT_PAGINATION_CLASS
        if paginator is None:
            return None
        if isinstance(paginator, type):
            return paginator()
        # An instance was passed in, copy it so concurrent requests don't share state
        return copy.copy(paginator)

    def _extract_request(self, *args, **kwargs):
        # The request is the first arg for function views,
        # and comes right after `self` for class based views
        for arg in args:
            if isinstance(arg, (Request, HttpRequest)):
                return arg
        raise TypeError(
            "Cannot find a request object in the decorated view's arguments"
        )

    def _get_context(self, request, args):
        context = {"request": request}
        # In case of class based views, `self` is the first arg
        if args and args[0] is not request:
            context["view"] = args[0]
        return context

    def _extract_detail_error(self, errs):
        return [{"field": k, "detail": v} for k, v in errs.items()]

    def wrap_errors(self, data=None):
        # TODO refactor to be extended in any kind of format
        if isinstance(data, dict):
            errors = self._extract_detail_error(data)
        elif isinstance(data, list):
            if data and all(isinstance(i, dict) for i in data):
                # Errors from a `many=True` serializer, one dict per item
                errors = [self._extract_detail_error(i) for i in data]
            else:
                # `raise ValidationError("...")` or a list of messages
                errors = [{"field": api_settings.NON_FIELD_ERRORS_KEY, "detail": data}]
        else:
            return {
                "errors": [{"field": self.unknown_field, "detail": data}],
                "message": self.unknown_error_message,
            }
        return {"errors": errors, "message": self.error_messages}

    def error_response(self, exc: ValidationError) -> Response:
        return Response(self.wrap_errors(exc.detail), status=self.error_status)

    def serialize(self, instance, context, many=False):
        if self._serializer_cls:
            return self._serializer_cls(instance, many=many, context=context).data
        # Without a serializer, only plain python data can be rendered
        if isinstance(instance, QuerySet) or not (
            many or isinstance(instance, dict)
        ):
            raise ImproperlyConfigured(
                "serializer_cls is required to render {}".format(type(instance).__name__)
            )
        return instance

    def unwrap_pagination(self, resp, request, context=None) -> Response:
        """
        Function to serialize data for type(list, Model, QuerySet...)
        and perform pagination on the Iterable object

        Parameters:
            resp (Any[Response, QuerySet, List, dict, Model]): response data from the decorated function.
                Can be a `Response` object, a `QuerySet`, a list, a dictionary, or a model instance.
            request (HttpRequest): request object containing the request details
            context (Optional[dict]): serializer context, defaults to `{"request": request}`
        Returns:
            response: return serialized data in Response body
        """
        # If the response is already a Response object, return it as-is
        if isinstance(resp, Response):
            return resp
        if context is None:
            context = {"request": request}

        if isinstance(resp, (QuerySet, list, tuple)):
            paginator = self.get_paginator()
            page = paginator.paginate_queryset(resp, request) if paginator else None
            # Pagination is disabled, return all the data
            if page is None:
                return Response({"data": self.serialize(resp, context, many=True)})
            return paginator.get_paginated_response(
                self.serialize(page, context, many=True)
            )

        # A plain dictionary without a serializer is returned as-is
        if isinstance(resp, dict) and not self._serializer_cls:
            return Response(resp)
        return Response({"data": self.serialize(resp, context)})


class RenderSerialization(BaseSerializationHandler):
    def __call__(self, func):
        """
        Decorator function to serialize data before response
        """

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            request = self._extract_request(*args)
            try:
                resp = func(*args, **kwargs)
            except ValidationError as e:
                return self.error_response(e)

            return self.unwrap_pagination(
                resp, request, self._get_context(request, args)
            )

        return wrapper


class ValidateSerialization(BaseSerializationHandler):
    default_dict_key = {"query": "query", "body": "data"}
    # `header` was the original name for query params, kept for backward compatibility
    deprecated_locations = {"header": "query"}

    def __init__(self, location=None, to_key=None, **kwargs):
        super().__init__(**kwargs)
        if location in self.deprecated_locations:
            new_location = self.deprecated_locations[location]
            warnings.warn(
                "location={!r} is deprecated, use location={!r} instead".format(
                    location, new_location
                ),
                DeprecationWarning,
                stacklevel=2,
            )
            location = new_location
        if location not in self.default_dict_key:
            raise ImproperlyConfigured(
                "location must be one of {}, got: {!r}".format(
                    list(self.default_dict_key), location
                )
            )
        if self._serializer_cls is None:
            raise ImproperlyConfigured("ValidateSerialization requires serializer_cls")

        self.location = location
        self._to_key = to_key or self.default_dict_key[location]

    def get_data(self, request):
        # DRF fields already parse strings, and ListField reads repeated query params
        return request.data if self.location == "body" else request.query_params

    def __call__(self, func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            request = self._extract_request(*args)
            try:
                serializer = self._serializer_cls(
                    data=self.get_data(request),
                    context=self._get_context(request, args),
                )
                serializer.is_valid(raise_exception=True)
                kwargs[self._to_key] = serializer.validated_data
                return func(*args, **kwargs)
            except ValidationError as e:
                return self.error_response(e)

        return wrapper
