# Changelog

## 1.1.0

### Fixed
- Importing the package no longer fails when `DEFAULT_PAGINATION_CLASS` is not set.
- A new paginator is created per request, so concurrent requests no longer share pagination state.
- Lists are no longer replaced by `[]` when pagination is disabled; they are returned under `data`.
- `ValidateSerialization(location="query")` works as documented.
- Query params are no longer converted to numbers (`"007"` used to become `7` and `"Infinity"` became `inf`).
- `raise ValidationError("message")` inside a view returns a 422 instead of a 500.
- The `error_messages` parameter is now used.
- The request is found among the view arguments instead of by position.

### Changed
- `ValidateSerialization` passes `serializer.validated_data` instead of `serializer.data`,
  so values keep their python types (e.g. `datetime.date`, model instances).
- Serializers receive `request` (and `view` for class based views) in their context.
- `ValidateSerialization` raises `ImproperlyConfigured` without `serializer_cls`.
- `location="header"` is deprecated in favour of `location="query"`.
- The example `models` and `serializers` modules were removed from the package.
- Requires Python >= 3.10, Django >= 4.2 and Django REST Framework >= 3.14.

### Added
- `error_status` parameter to change the validation error status code (default `422`).
- Test suite and GitHub Actions CI.
