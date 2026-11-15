# Templates Django Pro Max — Service & Selector Layer

## 1. `selectors.py` (Lectures & Optimisation ORM)

```python
from django.db.models import QuerySet
from .models import Order


def order_list_for_user(*, user_id: int) -> QuerySet[Order]:
    """Retourne les commandes d'un utilisateur sans requêtes N+1."""
    return (
        Order.objects.filter(customer_id=user_id)
        .select_related("customer", "shipping_address")
        .prefetch_related("items__product")
        .order_by("-created_at")
    )
```

---

## 2. `services.py` (Mutations Atomiques & Concurrence)

```python
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.catalog.models import Product
from .models import Order
from .tasks import send_order_confirmation_task


@transaction.atomic
def create_order(*, user_id: int, product_id: int, quantity: int) -> Order:
    """Crée une commande en verrouillant le stock et diffère l'email après commit."""
    product = Product.objects.select_for_update().get(pk=product_id)

    if product.stock < quantity:
        raise ValidationError({"quantity": "Stock insuffisant pour ce produit."})

    product.stock -= quantity
    product.save(update_fields=["stock"])

    order = Order.objects.create(
        customer_id=user_id,
        product=product,
        quantity=quantity,
        unit_price=product.price,
    )

    # Le worker Celery n'est déclenché qu'après validation effective en base
    transaction.on_commit(lambda: send_order_confirmation_task.delay(order.id))
    return order
```

---

## 3. `serializers.py` (Séparation Input / Output)

```python
from rest_framework import serializers
from .models import Order


class OrderCreateInputSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=100)


class OrderOutputSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = Order
        fields = ["id", "product_name", "quantity", "unit_price", "created_at"]
        read_only_fields = fields
```

---

## 4. `views.py` & `permissions.py` (Thin Views + RBAC)

```python
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

from .selectors import order_list_for_user
from .serializers import OrderCreateInputSerializer, OrderOutputSerializer
from .services import create_order


class IsOrderOwner(BasePermission):
    def has_object_permission(self, request, view, obj) -> bool:
        return obj.customer_id == request.user.id


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, IsOrderOwner]
    serializer_class = OrderOutputSerializer

    def get_queryset(self):
        return order_list_for_user(user_id=self.request.user.id)

    @extend_schema(request=OrderCreateInputSerializer, responses=OrderOutputSerializer)
    def create(self, request):
        input_serializer = OrderCreateInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)

        order = create_order(
            user_id=request.user.id,
            **input_serializer.validated_data,
        )
        return Response(OrderOutputSerializer(order).data, status=status.HTTP_201_CREATED)
```

---

## 5. `tasks.py` (Celery Idempotent avec Exponential Backoff)

```python
import logging
from celery import shared_task
from requests import RequestException

from .models import Order

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(RequestException, TimeoutError),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5,
    acks_late=True,
)
def send_order_confirmation_task(self, order_id: int) -> None:
    """Envoie la confirmation de manière idempotente via ID primitif."""
    order = Order.objects.select_related("customer").filter(pk=order_id).first()
    if order is None or order.confirmation_sent_at is not None:
        return

    # Appel service email externe ici
    logger.info("Confirmation envoyée pour la commande %s", order.id)
```

---

## 6. Architecture `config/settings/` & Test `pytest-django` (ECC v2)

```text
config/
└── settings/
    ├── base.py          # Apps, middleware, REST_FRAMEWORK, Argon2 PASSWORD_HASHERS
    ├── development.py   # DEBUG=True, django-silk, console email backend
    ├── production.py    # DEBUG=False, SECURE_SSL_REDIRECT, cookies HttpOnly+Secure
    └── test.py          # Base isolée rapide, CELERY_TASK_ALWAYS_EAGER=True
```

```python
import pytest
from rest_framework import status

@pytest.mark.django_db
def test_create_order_prevents_n_plus_one(api_client, user, product, django_assert_num_queries):
    api_client.force_authenticate(user=user)
    response = api_client.post("/api/orders/", {"product_id": product.id, "quantity": 2}, format="json")
    assert response.status_code == status.HTTP_201_CREATED

    with django_assert_num_queries(3):
        list_resp = api_client.get("/api/orders/")
    assert list_resp.status_code == status.HTTP_200_OK
```
