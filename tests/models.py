from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=20)
    code = models.CharField(max_length=20, blank=True)
    released_on = models.DateField(null=True)

    class Meta:
        ordering = ["id"]
