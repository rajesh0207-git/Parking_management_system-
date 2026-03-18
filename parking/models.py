from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100)
    charge = models.IntegerField()

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    number = models.CharField(max_length=20)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    email = models.EmailField(null=True, blank=True)
    entry_time = models.DateTimeField(auto_now_add=True)
    exit_time = models.DateTimeField(null=True, blank=True)
    status = models.BooleanField(default=True)  # True = parked
    total_amount = models.IntegerField(null=True, blank=True)
    def __str__(self):
        return self.number  