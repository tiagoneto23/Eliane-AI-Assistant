import os
import logging
from twilio.rest import Client

logger = logging.getLogger(__name__)

class WhatsAppDriver:
    def __init__(self):
        self.sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.token = os.getenv("TWILIO_AUTH_TOKEN")
        self.from_number = os.getenv("TWILIO_NUMBER")

    def _format_number(self, number):
        """Formata para whatsapp:+<countrycode><number>."""
        s = str(number).strip()
        if not s.startswith("whatsapp:"):
            if not s.startswith("+"): s = f"+{s}"
            s = f"whatsapp:{s}"
        return s

    def send_text(self, to_number, text):
        try:
            client = Client(self.sid, self.token)
            client.messages.create(
                body=text,
                from_=self._format_number(self.from_number),
                to=self._format_number(to_number)
            )
            logger.info(f"✅ Twilio Texto Enviado.")
        except Exception as e:
            logger.error(f"❌ Erro Twilio Texto: {e}")

    def send_image(self, to_number, image_url, caption=""):
        """Envia imagem via URL"""
        try:
            client = Client(self.sid, self.token)
            # Twilio aceita 'media_url' como lista
            client.messages.create(
                body=caption,
                from_=self._format_number(self.from_number),
                to=self._format_number(to_number),
                media_url=[image_url]
            )
            logger.info(f"✅ Twilio Imagem Enviada: {image_url}")
        except Exception as e:
            logger.error(f"❌ Erro Twilio Imagem: {e}")
