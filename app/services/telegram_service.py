import os

import requests
from dotenv import load_dotenv

from app.core.logger import logger

load_dotenv()


class TelegramService:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")
        self.base_url = f"https://api.telegram.org/bot{self.token}"

        # Motivo da ultima falha de envio (nunca contem o token)
        self.last_error: str | None = None

    def _post(self, text: str, parse_mode: str | None):

        payload = {"chat_id": self.chat_id, "text": text}

        if parse_mode:
            payload["parse_mode"] = parse_mode

        return requests.post(
            f"{self.base_url}/sendMessage", json=payload, timeout=20
        )

    @staticmethod
    def _describe(response) -> str:
        """Resumo do erro do Telegram, sem expor a URL (que contem o token)."""

        try:
            description = response.json().get("description", "")
        except ValueError:
            description = response.text[:200]

        return f"HTTP {response.status_code}: {description}"

    def send_message(self, text: str) -> bool:
        """Envia a mensagem. Retorna True somente se o Telegram confirmou (HTTP 200)."""

        self.last_error = None

        if not self.token or not self.chat_id:
            self.last_error = (
                "TELEGRAM_BOT_TOKEN ou TELEGRAM_CHAT_ID nao configurados no servidor."
            )
            logger.error(f"[Telegram] {self.last_error}")
            return False

        try:
            response = self._post(text, "Markdown")

            # Texto com caracteres especiais pode quebrar o Markdown: reenvia como texto puro
            if response.status_code == 400 and "parse entities" in response.text:
                logger.warning("[Telegram] Markdown recusado; reenviando como texto puro.")
                response = self._post(text, None)

        except requests.RequestException as e:
            self.last_error = f"erro de conexao ({type(e).__name__})"
            logger.error(f"[Telegram] {self.last_error}")
            return False

        if response.status_code == 200:
            logger.info("[Telegram] Mensagem enviada com sucesso.")
            return True

        self.last_error = self._describe(response)
        logger.error(f"[Telegram] Falha ao enviar: {self.last_error}")
        return False
