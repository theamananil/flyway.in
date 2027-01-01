from django.db import models


class ContactEnquiry(models.Model):
    """Messages submitted from the main Contact Us page."""
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    subject = models.CharField(max_length=150)
    department = models.CharField(max_length=100, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.full_name} — {self.subject}'


class NewsletterSubscriber(models.Model):
    """Subscribers to Flyway India newsletter."""
    full_name = models.CharField(max_length=150)
    country = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.full_name} ({self.country}) — {self.email}'

