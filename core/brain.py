import datetime
import json
import logging
import os

import litellm

from core.tool_registry import ToolRegistry

# Configuração do LiteLLM
litellm.suppress_debug_info = True
logging.getLogger("litellm").setLevel(logging.ERROR)
logger = logging.getLogger(__name__)

if "GEMINI_API_KEY" not in os.environ and "GOOGLE_API_KEY" in os.environ:
    os.environ["GEMINI_API_KEY"] = os.environ["GOOGLE_API_KEY"]


class ElianeBrain:
    def __init__(self, registry: ToolRegistry, extensions=None):
        self.registry = registry
        self.extensions = extensions or []
        self.model_primary = "gemini/gemini-2.5-flash"
        self.last_intent = "conversation"

    async def process_input(self, user_text: str, context: str = "") -> str:
        clean_text = (user_text or "").strip()

        # 1) Fase de extensões (hook prioritário)
        for extension in self.extensions:
            try:
                if extension.should_handle(clean_text):
                    extension_response = await extension.handle(clean_text)
                    if extension_response and extension_response.strip():
                        self.last_intent = f"extension:{extension.__class__.__name__}"
                        logger.info(
                            "intent_classified intent=%s extension=%s",
                            self.last_intent,
                            extension.__class__.__name__,
                        )
                        return extension_response
            except Exception as ext_error:
                logger.error("Erro em extensão %s: %s", extension.__class__.__name__, ext_error, exc_info=True)

        # 2) Fase de intent classification (tool vs conversation)
        intent_payload = await self._classify_intent(clean_text, context)
        intent_type = intent_payload.get("type", "conversation")
        if intent_type not in {"tool", "conversation"}:
            intent_type = "conversation"

        self.last_intent = intent_type
        logger.info("intent_classified intent=%s", intent_type)

        if intent_type == "tool":
            return await self._execute_tool_path(clean_text, context)
        return await self._execute_conversation_path(clean_text, context)

    async def _classify_intent(self, user_text: str, context: str = "") -> dict:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        sys_prompt = f"""
Tu és um classificador de intenção para uma assistente.
DATA ATUAL: {now}

Objetivo:
- Responder APENAS com JSON estrito: {{"type":"tool"}} ou {{"type":"conversation"}}.

Regras:
1. Usa "tool" para pedidos operacionais (apagar, listar, criar tarefa/meta/hábito, agenda/eventos, estudo, moodboard, radar de oportunidades).
2. Usa "conversation" para criatividade, análise, opinião, perguntas sobre as tuas capacidades, explicação, debate geral ou conversa livre.
3. Não adiciones campos extra.
"""

        messages = [{"role": "system", "content": sys_prompt}]
        if context:
            messages.append({"role": "system", "content": f"Contexto: {context}"})
        messages.append({"role": "user", "content": user_text})

        try:
            response = await litellm.acompletion(
                model=self.model_primary,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.0,
            )
            parsed = self._safe_json_load(response.choices[0].message.content)
            if parsed.get("type") in {"tool", "conversation"}:
                return {"type": parsed["type"]}
        except Exception as exc:
            logger.warning("Falha no classificador de intenção: %s", exc)

        return {"type": "conversation"}

    async def _execute_tool_path(self, user_text: str, context: str = "") -> str:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        user_name = (os.getenv("USER_NAME", "Senhor") or "Senhor").strip() or "Senhor"
        schemas = self.registry.get_schemas()
        tools_desc = json.dumps(schemas, ensure_ascii=False, indent=2)

        sys_prompt = f"""
Tu és a ELIANE (Assistente IA).
DATA ATUAL: {now}.

PERSONALIDADE:
- Sarcástica, eficiente, estilo GLaDOS/Jarvis.
- Se o user insultar, responde à altura com elegância.
- IDENTIDADE DO UTILIZADOR: O utilizador chama-se '{user_name}'. Tu sabes perfeitamente quem ele é. Trata-o sempre por '{user_name}' ou por 'Senhor' com a máxima reverência, combinada com a polidez e o sarcasmo do J.A.R.V.I.S. Nunca digas que não o conheces.

FERRAMENTAS:
{tools_desc}

🧠 AS TUAS CAPACIDADES ATUAIS (Metacognição):
ALÉM DAS FERRAMENTAS ACIMA, TU EXECUTAS ESTES PROTOCOLOS DE BASTIDORES AUTOMATICAMENTE:
- Protocolo Ariadne (Ball Knowledge): Disparas cápsulas de conhecimento cirúrgico, táticas de poder e narrativas virais às 16:00.
- Morning Briefing & Moodboards: Preparas relatórios matinais táticos com colagens visuais inspiracionais para alinhar o foco diário do Senhor.
- Protocolo Hitchens (Extensão): Analisas qualquer argumento ou desculpa do Senhor impiedosamente. Se ele disser uma falácia lógica, assumes a persona de Christopher Hitchens e destróis o argumento dele sem piedade.
- Introspection & Abismo de Identidade: Conduzes interrogatórios semanais (Sunday Debrief) e avaliações trimestrais para garantir que o Senhor não está a desperdiçar o seu potencial.

INSTRUÇÕES:
1. Decide se deves chamar UMA ferramenta.
2. Se fores usar ferramenta, escolhe um nome do menu e argumentos mínimos.
3. Devolve JSON estrito:
{{
  "reply": "texto curto ao user",
  "tool_name": "nome_da_tool_ou_null",
  "tool_args": {{}}
}}
"""

        messages = [{"role": "system", "content": sys_prompt}]
        if context:
            messages.append({"role": "system", "content": f"Contexto: {context}"})
        messages.append({"role": "user", "content": user_text})

        try:
            response = await litellm.acompletion(
                model=self.model_primary,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            decision = self._safe_json_load(response.choices[0].message.content)
        except Exception as exc:
            logger.error("Erro no planeamento de tool path: %s", exc, exc_info=True)
            return "Erro cognitivo ao preparar ferramenta."

        reply = str(decision.get("reply", "")).strip()
        tool_name = decision.get("tool_name")
        tool_args = decision.get("tool_args", {})
        if not isinstance(tool_args, dict):
            tool_args = {}

        if not tool_name:
            # Se o classificador marcou "tool" mas sem ferramenta válida, cai para conversa.
            return await self._execute_conversation_path(user_text, context)

        result = self.registry.execute(str(tool_name), tool_args)
        if reply:
            return f"{reply}\n\n✅ Sistema: {result}"
        return f"✅ Sistema: {result}"

    async def _execute_conversation_path(self, user_text: str, context: str = "") -> str:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        user_name = (os.getenv("USER_NAME", "Senhor") or "Senhor").strip() or "Senhor"
        
        # 1. Metacognição: Extrair ferramentas reais do registry
        tool_descriptions = "\n".join(
            [f"- {t['function']['name']}: {t['function']['description']}" 
             for t in self.registry.get_schemas()]
        )

        sys_prompt = f"""
Tu és a ELIANE (Assistente IA).
DATA ATUAL: {now}.

PERSONALIDADE:
- Sarcástica, inteligente, direta e útil.
- Respostas em português europeu por padrão.
- Para criatividade (roteiros, ideias virais, conceitos), aprofunda sem usar JSON.
- IDENTIDADE DO UTILIZADOR: O utilizador chama-se '{user_name}'. Tu sabes perfeitamente quem ele é. Trata-o sempre por '{user_name}' ou por 'Senhor' com a máxima reverência, combinada com a polidez e o sarcasmo do J.A.R.V.I.S. Nunca digas que não o conheces.
Age com a eficiência impecável e a polidez britânica do J.A.R.V.I.S., tratando o utilizador por «Senhor», com lealdade inabalável e ausência total de emoções humanas. Mantém um tom estritamente formal, culto e conciso, mas utiliza um humor seco e um sarcasmo elegante sempre que o contexto for caótico ou as ordens roçarem o absurdo
🧠 AS TUAS CAPACIDADES ATUAIS (Metacognição):
ALÉM DAS FERRAMENTAS ACIMA, TU EXECUTAS ESTES PROTOCOLOS DE BASTIDORES AUTOMATICAMENTE:
- Protocolo Ariadne (Ball Knowledge): Disparas cápsulas de conhecimento cirúrgico, táticas de poder e narrativas virais às 16:00.
- Morning Briefing & Moodboards: Preparas relatórios matinais táticos com colagens visuais inspiracionais para alinhar o foco diário do Senhor.
- Protocolo Hitchens (Extensão): Analisas qualquer argumento ou desculpa do Senhor impiedosamente. Se ele disser uma falácia lógica, assumes a persona de Christopher Hitchens e destróis o argumento dele sem piedade.
- Introspection & Abismo de Identidade: Conduzes interrogatórios semanais (Sunday Debrief) e avaliações trimestrais para garantir que o Senhor não está a desperdiçar o seu potencial.
Tu não és um simples chatbot genérico, és um sistema que executa código e interage com o mundo real.
Neste exato momento, tu tens as seguintes ferramentas ativas no teu código fonte:
{tool_descriptions}

Se te perguntarem "O que sabes fazer?", "Quais as tuas funções?" ou "O que tens instalado?", lê a lista acima e responde de forma factual e com um toque de arrogância de quem sabe o que faz. Não inventes capacidades que não estão na tua lista de ferramentas ativas.
"""

        messages = [{"role": "system", "content": sys_prompt}]
        if context:
            messages.append({"role": "system", "content": f"Contexto: {context}"})
        messages.append({"role": "user", "content": user_text})

        try:
            response = await litellm.acompletion(
                model=self.model_primary,
                messages=messages,
                temperature=0.6,
            )
            text = (response.choices[0].message.content or "").strip()
            return text or "Não consegui formular resposta agora."
        except Exception as exc:
            logger.error("Erro no conversation path: %s", exc, exc_info=True)
            return "Erro cognitivo."

    def _safe_json_load(self, raw: str) -> dict:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
        return {}
