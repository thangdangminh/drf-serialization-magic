from rest_framework.pagination import PageNumberPagination


class TwoPerPage(PageNumberPagination):
    # DRF reads PAGE_SIZE once at import time, so `override_settings` can't change it
    page_size = 2
