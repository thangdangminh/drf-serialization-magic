from rest_framework import serializers

from tests.models import Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "code", "released_on"]


class ProductLookUpSerializer(serializers.Serializer):
    name = serializers.ListField(child=serializers.CharField(), required=False)
    code = serializers.CharField(required=False)
    released_on = serializers.DateField(required=False)


class ProductCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=20)
    code = serializers.CharField(required=False)
    released_on = serializers.DateField(required=False)

    def validate_name(self, value):
        # Used to check that the request is passed in the serializer context
        assert self.context["request"] is not None
        return value
