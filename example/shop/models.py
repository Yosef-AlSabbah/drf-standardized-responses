"""Models of the example shop."""

from django.db import models


class Product(models.Model):
    """Something the shop sells."""

    name = models.CharField(max_length=50, unique=True)
    stock = models.PositiveIntegerField(default=0)

    class Meta:
        """Order by id, so that pages are stable."""

        ordering = ["id"]

    def __str__(self) -> str:
        """Return the name."""
        return self.name
