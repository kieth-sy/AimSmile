from django.conf import settings
from django.db import models


class ContactMessage(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        REPLIED = 'replied', 'Replied'

    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=150, blank=True)
    message = models.TextField()
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    reply = models.TextField(blank=True)
    replied_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contact_message_replies',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    replied_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject or "Contact message"} from {self.name}'


class PublicInteraction(models.Model):
    class EventType(models.TextChoices):
        PAGE_VIEW = 'page_view', 'Page view'
        FAQ_OPEN = 'faq_open', 'FAQ opened'
        CTA_CLICK = 'cta_click', 'Call-to-action click'
        CHATBOT_OPEN = 'chatbot_open', 'Chatbot opened'

    event_type = models.CharField(
        max_length=20,
        choices=EventType.choices,
    )
    path = models.CharField(max_length=255)
    session_key = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event_type', 'created_at']),
        ]

    def __str__(self):
        return f'{self.get_event_type_display()} · {self.path}'
