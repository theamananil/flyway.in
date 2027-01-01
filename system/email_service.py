"""
Flyway Email Provider Service
Supports dynamic provider selection across Resend, SMTP, and Development/Console modes.
"""
import json
import logging
import os
import urllib.request
import urllib.error
from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


class EmailProvider:
    CONSOLE = 'console'
    RESEND = 'resend'
    SMTP = 'smtp'
    LOCMEM = 'locmem'

    CHOICES = [
        (CONSOLE, 'Development Console (Safe Mock)'),
        (RESEND, 'Resend API'),
        (SMTP, 'Standard SMTP'),
    ]

    ALL_PROVIDERS = [CONSOLE, RESEND, SMTP, LOCMEM]


class EmailService:
    """
    Unified Email Service Abstraction for Flyway Platform.
    Decouples application code from concrete email delivery backends.
    Supports Resend API, Standard SMTP, and safe Development/Console modes.
    """

    @classmethod
    def get_configured_provider(cls):
        """
        Determines the active email provider.
        Checks database SystemSetting first, then falls back to settings.EMAIL_PROVIDER.
        """
        try:
            from system.models import SystemSetting
            sys_setting = SystemSetting.get_settings()
            if sys_setting and getattr(sys_setting, 'email_provider', None):
                provider = str(sys_setting.email_provider).lower().strip()
                if provider in EmailProvider.ALL_PROVIDERS:
                    return provider
        except Exception:
            pass

        raw_provider = getattr(settings, 'EMAIL_PROVIDER', 'console') or 'console'
        return str(raw_provider).lower().strip()

    @classmethod
    def get_provider_status(cls):
        """
        Returns readiness status for each provider without leaking secrets.
        """
        resend_key = str(getattr(settings, 'RESEND_API_KEY', '') or os.environ.get('RESEND_API_KEY', '') or '').strip()
        smtp_host = str(getattr(settings, 'EMAIL_HOST', '') or os.environ.get('EMAIL_HOST', '') or '').strip()
        smtp_user = str(getattr(settings, 'EMAIL_HOST_USER', '') or os.environ.get('EMAIL_HOST_USER', '') or '').strip()
        active_provider = cls.get_configured_provider()

        resend_configured = bool(resend_key)
        smtp_configured = bool(smtp_host and smtp_host != 'localhost' and smtp_user)

        return {
            'active_provider': active_provider,
            'resend_configured': resend_configured,
            'smtp_configured': smtp_configured,
            'console_available': True,
        }

    @classmethod
    def _normalize_recipients(cls, recipient_list):
        """
        Normalizes recipients into a clean list of non-empty email strings.
        Supports single strings, comma-separated strings, lists, sets, and tuples.
        """
        if not recipient_list:
            return []

        if isinstance(recipient_list, str):
            recipients = [r.strip() for r in recipient_list.split(',') if r.strip()]
        elif isinstance(recipient_list, (list, tuple, set)):
            recipients = [str(r).strip() for r in recipient_list if str(r).strip()]
        else:
            recipients = [str(recipient_list).strip()]

        return [r for r in recipients if r]

    @classmethod
    def send_email(
        cls,
        subject,
        recipient_list,
        plain_message,
        html_message=None,
        html_template=None,
        context=None,
        from_email=None,
        provider=None,
        fail_silently=False,
        headers=None
    ):
        """
        Main entry point for dispatching emails through the configured provider.
        Respects SystemSetting toggles and resolves default sender address.
        """
        normalized_recipients = cls._normalize_recipients(recipient_list)
        if not normalized_recipients:
            return False

        # 1. Check Master Email Toggle in System Settings
        default_sender = getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')
        try:
            from system.models import SystemSetting
            sys_setting = SystemSetting.get_settings()
            if sys_setting:
                if not getattr(sys_setting, 'email_notifications_enabled', True):
                    logger.info("[EmailService] Email notifications are disabled in System Settings. Dispatch skipped.")
                    return False
                if getattr(sys_setting, 'default_from_email', None):
                    default_sender = str(sys_setting.default_from_email).strip() or default_sender
        except Exception:
            pass

        target_provider = str(provider or cls.get_configured_provider()).lower().strip()
        sender = (str(from_email).strip() if from_email else '') or default_sender

        # Render HTML template if provided
        final_html = html_message
        if html_template:
            ctx = context.copy() if context else {}
            ctx['subject'] = subject
            try:
                final_html = render_to_string(html_template, ctx)
            except Exception as e:
                logger.warning(f"[EmailService] Failed to render HTML email template '{html_template}': {e}")
                if not fail_silently and getattr(settings, 'DEBUG', False):
                    raise e

        # Dispatch via selected provider
        if target_provider == EmailProvider.RESEND:
            return cls._send_via_resend(
                subject=subject,
                recipient_list=normalized_recipients,
                plain_message=plain_message,
                html_message=final_html,
                from_email=sender,
                fail_silently=fail_silently,
                headers=headers
            )
        elif target_provider == EmailProvider.SMTP:
            return cls._send_via_smtp(
                subject=subject,
                recipient_list=normalized_recipients,
                plain_message=plain_message,
                html_message=final_html,
                from_email=sender,
                fail_silently=fail_silently,
                headers=headers
            )
        else:
            # Default to console / dev backend (locmem in tests, console in dev)
            return cls._send_via_django_backend(
                subject=subject,
                recipient_list=normalized_recipients,
                plain_message=plain_message,
                html_message=final_html,
                from_email=sender,
                fail_silently=fail_silently,
                headers=headers
            )

    @classmethod
    def _send_via_resend(cls, subject, recipient_list, plain_message, html_message=None, from_email=None, fail_silently=False, headers=None):
        """
        Dispatches email via the Resend API.
        If RESEND_API_KEY is not configured, safely falls back to the development
        backend without crashing.
        """
        recipient_list = cls._normalize_recipients(recipient_list)
        if not recipient_list:
            return False

        api_key = str(getattr(settings, 'RESEND_API_KEY', '') or os.environ.get('RESEND_API_KEY', '') or '').strip()

        if not api_key:
            logger.warning("[Resend Provider] RESEND_API_KEY is not configured in environment variables. Falling back safely to development backend.")
            return cls._send_via_django_backend(
                subject=subject,
                recipient_list=recipient_list,
                plain_message=plain_message,
                html_message=html_message,
                from_email=from_email,
                fail_silently=fail_silently,
                headers=headers
            )

        sender = from_email or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')
        payload = {
            "from": sender,
            "to": recipient_list,
            "subject": subject,
            "text": plain_message or "",
        }
        if html_message:
            payload["html"] = html_message
        if headers:
            payload["headers"] = headers
        # Dispatch via Resend REST API (Native Standard Library - Zero External Dependencies)
        try:
            req = urllib.request.Request(
                "https://api.resend.com/emails",
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "Flyway-Django/1.0"
                },
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 300:
                    logger.info(f"[Resend REST API] Dispatched email to {recipient_list}")
                    return True
                else:
                    logger.error(f"[Resend REST API] Unexpected status: {resp.status}")
                    return False
        except urllib.error.HTTPError as e:
            err_body = e.read().decode('utf-8', errors='ignore')
            logger.error(f"[Resend HTTP Error] Code {e.code}: {err_body}")
            if not fail_silently and getattr(settings, 'DEBUG', False):
                raise e
            return False
        except Exception as e:
            logger.error(f"[Resend REST Error] {e}")
            if not fail_silently and getattr(settings, 'DEBUG', False):
                raise e
            return False

    @classmethod
    def _send_via_smtp(cls, subject, recipient_list, plain_message, html_message=None, from_email=None, fail_silently=False, headers=None):
        """
        Dispatches email via standard SMTP using Django's SMTP backend.
        If SMTP host is not configured, safely falls back to development backend without crashing.
        """
        recipient_list = cls._normalize_recipients(recipient_list)
        if not recipient_list:
            return False

        smtp_host = str(getattr(settings, 'EMAIL_HOST', '') or os.environ.get('EMAIL_HOST', '') or '').strip()
        smtp_user = str(getattr(settings, 'EMAIL_HOST_USER', '') or os.environ.get('EMAIL_HOST_USER', '') or '').strip()

        # If SMTP is not configured with a valid host/credentials, fall back safely
        if not smtp_host or (smtp_host == 'localhost' and not smtp_user):
            logger.warning("[SMTP Provider] SMTP credentials are not configured in environment variables. Falling back safely to development backend.")
            return cls._send_via_django_backend(
                subject=subject,
                recipient_list=recipient_list,
                plain_message=plain_message,
                html_message=html_message,
                from_email=from_email,
                fail_silently=fail_silently,
                headers=headers
            )

        try:
            raw_port = getattr(settings, 'EMAIL_PORT', None) or os.environ.get('EMAIL_PORT', 587)
            try:
                smtp_port = int(raw_port)
            except (ValueError, TypeError):
                smtp_port = 587

            use_ssl = getattr(settings, 'EMAIL_USE_SSL', None)
            if use_ssl is None:
                use_ssl = os.environ.get('EMAIL_USE_SSL', 'False').lower() in ('true', '1', 'yes')
            else:
                use_ssl = bool(use_ssl)

            use_tls = getattr(settings, 'EMAIL_USE_TLS', None)
            if use_tls is None:
                use_tls = os.environ.get('EMAIL_USE_TLS', 'True').lower() in ('true', '1', 'yes')
            else:
                use_tls = bool(use_tls)

            if use_ssl and use_tls:
                use_tls = False

            timeout = getattr(settings, 'EMAIL_TIMEOUT', 10)
            sender = from_email or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')

            connection = get_connection(
                backend='django.core.mail.backends.smtp.EmailBackend',
                host=smtp_host,
                port=smtp_port,
                username=smtp_user,
                password=getattr(settings, 'EMAIL_HOST_PASSWORD', '') or os.environ.get('EMAIL_HOST_PASSWORD', ''),
                use_tls=use_tls,
                use_ssl=use_ssl,
                timeout=timeout,
                fail_silently=fail_silently
            )
            msg = EmailMultiAlternatives(
                subject=subject,
                body=plain_message or "",
                from_email=sender,
                to=recipient_list,
                connection=connection,
                headers=headers
            )
            if html_message:
                msg.attach_alternative(html_message, "text/html")

            sent_count = msg.send(fail_silently=fail_silently)
            if sent_count:
                logger.info(f"[SMTP] Dispatched email to {recipient_list}")
                return True
            else:
                logger.warning(f"[SMTP] Failed sending email to {recipient_list}")
                return False
        except Exception as e:
            logger.error(f"[SMTP Error] Failed sending to {recipient_list}: {e}")
            if not fail_silently and getattr(settings, 'DEBUG', False):
                raise e
            return False

    @classmethod
    def _send_via_django_backend(cls, subject, recipient_list, plain_message, html_message=None, from_email=None, fail_silently=False, headers=None):
        """
        Dispatches email via default configured Django backend (e.g. console, locmem).
        Safe for development and automated tests.
        """
        recipient_list = cls._normalize_recipients(recipient_list)
        if not recipient_list:
            return False

        try:
            sender = from_email or getattr(settings, 'DEFAULT_FROM_EMAIL', 'Flyway India <no-reply@flyway.in>')
            msg = EmailMultiAlternatives(
                subject=subject,
                body=plain_message or "",
                from_email=sender,
                to=recipient_list,
                headers=headers
            )
            if html_message:
                msg.attach_alternative(html_message, "text/html")

            sent_count = msg.send(fail_silently=fail_silently)
            if sent_count:
                logger.info(f"[Dev Backend] Dispatched email to {recipient_list}")
                return True
            else:
                logger.warning(f"[Dev Backend] Failed sending email to {recipient_list}")
                return False
        except Exception as e:
            logger.error(f"[Dev Backend Error] Failed to send email to {recipient_list}: {e}")
            if not fail_silently and getattr(settings, 'DEBUG', False):
                raise e
            return False

    @classmethod
    def send_test_email(cls, recipient_email, provider=None):
        """
        Sends a safe diagnostic test email for administrators and provides detailed feedback.
        Accurately reports whether live dispatch or dev fallback was used.
        """
        if not recipient_email or not isinstance(recipient_email, str) or not recipient_email.strip():
            return {
                'success': False,
                'provider': provider or 'console',
                'is_dev_mode': True,
                'message': 'Delivery Failed: A valid recipient email address is required.',
            }

        target_provider = str(provider or cls.get_configured_provider()).lower().strip()
        status = cls.get_provider_status()

        is_dev = False
        if target_provider in (EmailProvider.CONSOLE, EmailProvider.LOCMEM):
            is_dev = True
        elif target_provider == EmailProvider.RESEND and not status['resend_configured']:
            is_dev = True
        elif target_provider == EmailProvider.SMTP and not status['smtp_configured']:
            is_dev = True
        elif target_provider not in EmailProvider.ALL_PROVIDERS:
            is_dev = True

        subject = f"[Flyway Test] Email System Diagnostic ({target_provider.upper()})"
        plain_message = (
            f"Hello Administrator,\n\n"
            f"This is a test notification dispatched from the Flyway India workspace settings console.\n\n"
            f"Diagnostic Parameters:\n"
            f"- Selected Provider: {target_provider.upper()}\n"
            f"- Resend Key Configured: {'Yes' if status['resend_configured'] else 'No (Development Mode)'}\n"
            f"- SMTP Host Configured: {'Yes' if status['smtp_configured'] else 'No (Development Mode)'}\n"
            f"- Execution Mode: {'Development / Test Mock' if is_dev else 'Live External Delivery'}\n\n"
            f"Flyway Email Engine is operating normally.\n"
        )

        html_message = f"""
        <div style="font-family: system-ui, sans-serif; background-color: #0f172a; color: #f8fafc; padding: 24px; border-radius: 12px; border: 1px solid #334155; max-width: 550px;">
            <h2 style="color: #fbbf24; margin-top: 0;">Flyway Email Diagnostic</h2>
            <p style="color: #cbd5e1; font-size: 14px;">This is a test notification generated from the Flyway System Settings console.</p>
            <table style="width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 13px;">
                <tr><td style="padding: 6px 0; color: #94a3b8;">Provider</td><td style="font-weight: bold; color: #f8fafc;">{target_provider.upper()}</td></tr>
                <tr><td style="padding: 6px 0; color: #94a3b8;">Resend Key Set</td><td>{'Yes' if status['resend_configured'] else 'No (Dev Fallback)'}</td></tr>
                <tr><td style="padding: 6px 0; color: #94a3b8;">SMTP Configured</td><td>{'Yes' if status['smtp_configured'] else 'No (Dev Fallback)'}</td></tr>
                <tr><td style="padding: 6px 0; color: #94a3b8;">Mode</td><td style="color: {'#38bdf8' if is_dev else '#4ade80'}; font-weight: bold;">{'Development / Test Mock' if is_dev else 'Live Delivery'}</td></tr>
            </table>
            <p style="font-size: 12px; color: #64748b; margin-bottom: 0;">Flyway India Pvt Ltd — Internal Diagnostics</p>
        </div>
        """

        success = cls.send_email(
            subject=subject,
            recipient_list=[recipient_email.strip()],
            plain_message=plain_message,
            html_message=html_message,
            provider=target_provider,
            fail_silently=False
        )

        if success:
            if is_dev:
                message = (
                    f"Development Mode: Test email successfully generated and routed to the development "
                    f"console/test mailbox for {recipient_email}. (No external email sent since real {target_provider.upper()} "
                    f"credentials are not yet configured in environment variables)."
                )
            else:
                message = f"Live Delivery Success: Test email was dispatched to {recipient_email} via {target_provider.upper()}."
        else:
            message = f"Delivery Failed: Could not dispatch test email via {target_provider.upper()}."

        return {
            'success': success,
            'provider': target_provider,
            'is_dev_mode': is_dev,
            'message': message,
        }
