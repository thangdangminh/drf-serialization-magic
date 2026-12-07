## Base Parameters

These parameters are accepted by both `RenderSerialization` and `ValidateSerialization`.

### Reference

**`serializer_cls`**`(serializers.BaseSerializer)` <br>
The serializer class to use. Required for `ValidateSerialization`.

**`paginator`**`(Optional)` <br>
A pagination class or instance. Defaults to `REST_FRAMEWORK["DEFAULT_PAGINATION_CLASS"]`.
A new paginator is created for each request. When no paginator is configured,
lists are returned unpaginated under the `data` key.

**`error_messages`**`(Optional[str])` <br>
The `message` returned with validation errors. Defaults to `"Validation Error!"`.

**`error_status`**`(Optional[int])` <br>
The HTTP status code returned with validation errors. Defaults to `422`.

## RenderSerialization

Serializes what the view returns:

| View returns | Response |
|---|---|
| `Response` | returned as-is |
| `QuerySet`, `list` or `tuple` | paginated response, or `{"data": [...]}` without pagination |
| `dict` without `serializer_cls` | returned as-is |
| model instance / object | `{"data": {...}}` |

The serializer context contains `request`, and `view` for class based views.

## ValidateSerialization

### Reference

**`location`**`(str)` <br>
Where to read the data from: `"body"` (`request.data`) or `"query"` (`request.query_params`).
`"header"` is a deprecated alias for `"query"`.

**`to_key`**`(Optional[str])` <br>
The keyword argument used to pass `serializer.validated_data` to the view.
Defaults to `data` for `"body"` and `query` for `"query"`.
