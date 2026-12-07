# DRF Serialization Magic

[![Tests](https://github.com/tkppro/drf-serialization-magic/actions/workflows/tests.yml/badge.svg)](https://github.com/tkppro/drf-serialization-magic/actions/workflows/tests.yml)

**A collection of useful Decorators to DRY up your Django Rest Framework project when working with Serializers**

Full documentation on [read the docs](https://drf-serialization-magic.readthedocs.io/en/latest/)

## Overview

Serialization magic helps you boost your code and reduce duplication
by using a higher-order function to reduce the number of lines of code
and maintain consistency in your project.

## Requirements

- Python (>= 3.10)
- [Django](https://github.com/django/django) (>= 4.2)
- [Django REST Framework](https://github.com/encode/django-rest-framework) (>= 3.14)

## Installation

Using `pip`:

```bash
$ pip install drf-serialization-magic
```

## Basic Usage

The examples below use this model and serializer from your own app:

```py
# myapp/models.py
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    pass
```

```py
# myapp/serializers.py
from rest_framework import serializers
from myapp.models import User

class UserInformationSerializer(serializers.ModelSerializer):
    email = serializers.EmailField()
    username = serializers.CharField()

    class Meta:
        model = User
        fields = ["id", "email", "username"]
```

**RenderSerialization**

Return a model instance, a `QuerySet`, a list or a dict from your view,
and `RenderSerialization` serializes (and paginates) it for you.

- With `@api_view` decorator function

```py
from rest_framework.decorators import api_view
from drf_serialization_magic import RenderSerialization
from myapp.serializers import UserInformationSerializer

@api_view(http_method_names=["GET"])
@RenderSerialization(serializer_cls=UserInformationSerializer)
def get_user_func_view(request):
    return request.user
```

API response

```json
{
  "data": {
    "id": 1,
    "email": "userA@example.com",
    "username": "userA"
  }
}
```

- With `GenericViewSet` class

```py
from drf_serialization_magic import RenderSerialization
from rest_framework.viewsets import GenericViewSet
from myapp.models import User
from myapp.serializers import UserInformationSerializer


class UserViewSet(GenericViewSet):
    def get_queryset(self):
        return User.objects.all()

    @RenderSerialization(serializer_cls=UserInformationSerializer)
    def list(self, request):
        return self.get_queryset()
```

API response, using the paginator from `REST_FRAMEWORK["DEFAULT_PAGINATION_CLASS"]`
(`PageNumberPagination` here):

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "email": "tom_hiddleston@gmail.com",
      "username": "tom_hiddleston"
    },
    {
      "id": 2,
      "email": "chris_hemsworth@gmail.com",
      "username": "chris_hemsworth"
    }
  ]
}
```

When pagination is not configured, all items are returned under the `data` key:

```json
{
  "data": [
    { "id": 1, "email": "tom_hiddleston@gmail.com", "username": "tom_hiddleston" },
    { "id": 2, "email": "chris_hemsworth@gmail.com", "username": "chris_hemsworth" }
  ]
}
```

- With `APIView` class

```py
from rest_framework.views import APIView
from drf_serialization_magic import RenderSerialization
from myapp.serializers import UserInformationSerializer


class UserAPIView(APIView):
    @RenderSerialization(serializer_cls=UserInformationSerializer)
    def get(self, request):
        return request.user
```

**ValidateSerialization**

Validates the request body or query params with a serializer, then passes
`serializer.validated_data` to your view as a keyword argument.

- When validating body data (`POST` method)

```py
from rest_framework.viewsets import GenericViewSet
from drf_serialization_magic import RenderSerialization, ValidateSerialization
from myapp.serializers import UserInformationSerializer
from myapp.models import User


# combination usage
class UserViewSet(GenericViewSet):
    @RenderSerialization(serializer_cls=UserInformationSerializer)
    @ValidateSerialization(serializer_cls=UserInformationSerializer, location="body")
    def create(self, request, data):
        # data is the validated data
        # the default will use key `data`, if you want to use another key,
        # pass argument to_key="something" in ValidateSerialization
        user = User.objects.create(**data)
        return user
```

API call

```bash
POST /api/users HTTP/1.1
Host: 127.0.0.1
Content-Type: application/json
Accept: */*


{
  "email": "chris.evans",
  "username": "chris_evans"
}

```

API response (422 HTTP status code)

```json
{
  "errors": [
    {
      "field": "email",
      "detail": ["Enter a valid email address."]
    }
  ],
  "message": "Validation Error!"
}
```

- When validating query params

```py
from drf_serialization_magic import RenderSerialization, ValidateSerialization
from myapp.serializers import UserInformationSerializer
from myapp.models import User
from rest_framework.viewsets import GenericViewSet


class UserViewSet(GenericViewSet):

    # combination usage
    @RenderSerialization(serializer_cls=UserInformationSerializer)
    @ValidateSerialization(serializer_cls=UserInformationSerializer, location="query")
    def list(self, request, query):
        # query is the validated data
        # the default will use key `query`, if you want to use another key,
        # pass argument to_key="something" in ValidateSerialization
        user = User.objects.filter(username=query["username"])
        return user
```

API call

```
GET /api/users?email=chris_evans HTTP/1.1
```

API response (422 HTTP status code)

```json
{
  "errors": [
    {
      "field": "email",
      "detail": ["Enter a valid email address."]
    }
  ],
  "message": "Validation Error!"
}
```

Accept list query params lookup, with a `ListField`:

```py
# myapp/serializers.py
class UserListLookUpSerializer(serializers.Serializer):
    username = serializers.ListField(child=serializers.CharField())
```

```py
from drf_serialization_magic import RenderSerialization, ValidateSerialization
from myapp.serializers import UserListLookUpSerializer, UserInformationSerializer
from myapp.models import User
from rest_framework.viewsets import GenericViewSet


class UserViewSet(GenericViewSet):

    # combination usage
    @RenderSerialization(serializer_cls=UserInformationSerializer)
    @ValidateSerialization(serializer_cls=UserListLookUpSerializer, location="query")
    def list(self, request, query):
        user = User.objects.filter(username__in=query["username"])
        return user
```

API request

```
GET /api/users?username=chris_evans&username=tom_hiddleston HTTP/1.1
```

API response

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "email": "tom_hiddleston@gmail.com",
      "username": "tom_hiddleston"
    },
    {
      "id": 3,
      "email": "chris.evans@gmail.com",
      "username": "chris_evans"
    }
  ]
}
```

**Validation errors**

A `ValidationError` raised inside a decorated view is returned in the same format.
`raise ValidationError("Something is wrong")` gives:

```json
{
  "errors": [{ "field": "non_field_errors", "detail": ["Something is wrong"] }],
  "message": "Validation Error!"
}
```

Use `error_messages="..."` to change the message and `error_status=400` to change the status code.

## Testing

```bash
$ pip install -r requirements-dev.txt
$ pytest
```

Tested with:

- Python (3.10 - 3.13)
- [Django](https://github.com/django/django) (4.2, 5.2)
- [Django REST Framework](https://github.com/encode/django-rest-framework) (>= 3.14)


## Support

If you need help, don't hesitate to start an [issue][issue].
For commercial support, please contact via email:
[Thang Dang Minh](mailto:thangdangdev@gmail.com?subject=[GitHub]%20Source%20Django%20Serialization%20Magic)

[issue]: https://github.com/tkppro/drf-serialization-magic/issues
