"""Submission engine.

A connector either hands the prepared complaint to the citizen (state manual_action_required) or, once
an authority grants an official API, files it and returns the reference that API issued. No connector
may report success without a reference, and the database enforces the same rule.
"""
import logging
import secrets
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from urllib.parse import quote

from .config import settings

log = logging.getLogger(__name__)


class Result(dict):
    """state, reference, reference_source, simulated, action"""


class HandoffConnector:
    """WhatsApp, phone, email and portals: the citizen completes the last step from their own account."""
    name = "handoff"

    def submit(self, channel, complaint):
        text, kind, value = complaint["body"], channel["type"], channel["value"]
        if kind == "whatsapp":
            url = f"https://wa.me/{value}?text={quote(complaint['subject'] + chr(10) + chr(10) + text)}"
        elif kind == "email":
            url = f"mailto:{value}?subject={quote(complaint['subject'])}&body={quote(text)}"
        elif kind == "phone":
            url = f"tel:{value}"
        else:
            url = value
        return Result(state="manual_action_required", simulated=False, reference=None, reference_source=None,
                      action={"type": kind, "url": url})


class EmailConnector:
    """Emails the complaint with its photo from SPANDA's own mailbox; replies go to the citizen.

    An accepted email is not a registered complaint, so the state stays manual_action_required until
    the citizen enters the number the office sends back.
    """
    name = "email"

    def __init__(self, reply_to, photo=None):
        self.reply_to, self.photo = reply_to, photo

    def message(self, channel, complaint):
        m = EmailMessage()
        m["From"] = formataddr(("SPANDA AI", settings.smtp_from))
        m["To"] = channel["value"]
        m["Reply-To"] = self.reply_to
        m["Subject"] = complaint["subject"]
        m["Message-ID"] = make_msgid(domain=settings.smtp_from.rpartition("@")[2] or None)
        m.set_content(f"{complaint['body']}\n\n--\nSent through SPANDA AI at the request of a citizen. Please reply to {self.reply_to}\n"
                      f"SPANDA AI के माध्यम से नागरिक के अनुरोध पर भेजा गया। कृपया {self.reply_to} पर उत्तर दें।")
        if self.photo:
            m.add_attachment(self.photo.read_bytes(), maintype="image", subtype="jpeg", filename="photo.jpg")
        return m

    def submit(self, channel, complaint):
        try:
            tls = ssl.create_default_context()
            if settings.smtp_security == "ssl":
                server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20, context=tls)
            else:
                server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
            with server:
                if settings.smtp_security == "starttls":
                    server.starttls(context=tls)
                if settings.smtp_user:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(self.message(channel, complaint))
        except (OSError, smtplib.SMTPException) as e:
            log.warning("email not sent: %s", type(e).__name__)
            self.name = "handoff"  # nothing left the building, so offer the draft instead
            return Result(HandoffConnector().submit(channel, complaint), email_failed=True)
        return Result(state="manual_action_required", simulated=False, reference=None, reference_source=None, action=None)


class SimulatorConnector:
    """Demonstrations only. Never contacts anyone; its references always start with DEMO-."""
    name = "simulator"

    def submit(self, channel, complaint):
        return Result(state="successful", simulated=True, reference=f"DEMO-{secrets.token_hex(3).upper()}",
                      reference_source="simulator", action=None)


# An authorised integration is added here, keyed by channel id, e.g. {"lnn-api": LnnApiConnector(...)}
OFFICIAL = {}


def can_email():
    return bool(settings.smtp_host and settings.smtp_from)


def connector_for(channel, is_demo, reply_to=None, photo=None):
    if is_demo:
        return SimulatorConnector()
    if channel["type"] == "email" and reply_to and can_email():
        return EmailConnector(reply_to, photo)
    return OFFICIAL.get(channel["id"], HandoffConnector())
