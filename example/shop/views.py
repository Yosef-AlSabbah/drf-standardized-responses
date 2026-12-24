"""Views of the example shop."""

from django.db.models import F
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_standardized_responses.decorators import standard_responses
from drf_standardized_responses.responses import StandardResponse

from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    """The public fields of a product."""

    class Meta:
        """Fields."""

        model = Product
        fields = ["id", "name", "stock"]


class OutOfStock(APIException):
    """Raised when there is nothing left to buy."""

    status_code = 409
    default_detail = "This product is out of stock."
    default_code = "out_of_stock"


class ProductViewSet(viewsets.ModelViewSet):
    """An ordinary viewset. It contains nothing about the response format."""

    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    @extend_schema(request=None, responses={200: ProductSerializer, 409: None})
    @action(detail=True, methods=["post"])
    def buy(self, request, pk=None):
        """Take one from the stock, with a message of its own."""
        product = self.get_object()
        # One query, so that two buyers cannot take the last one.
        in_stock = Product.objects.filter(pk=product.pk, stock__gt=0)
        if not in_stock.update(stock=F("stock") - 1):
            raise OutOfStock
        product.refresh_from_db()
        return StandardResponse.success(
            self.get_serializer(product).data, message=f"Enjoy your {product.name}"
        )


@extend_schema(responses=None)
class CrashView(APIView):
    """Fails, to show what a client sees and what the log gets."""

    def get(self, request):
        """Fail."""
        raise RuntimeError("Only the log shows this text.")


@extend_schema(exclude=True)
@standard_responses(False)
@api_view(["GET"])
def health(request):
    """Answer a load balancer, which wants plain JSON."""
    return Response({"status": "ok"})
