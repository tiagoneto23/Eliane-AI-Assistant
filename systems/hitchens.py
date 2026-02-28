import json
import random
import logging
import os
import litellm
from systems.base_extension import BaseExtension

logger = logging.getLogger(__name__)

class HitchensExtension(BaseExtension):
    def __init__(self):
        self.is_active = False
        self.topic = ""
        self.score_user = 0
        self.score_hitch = 0
        self.history = []
        self.max_score = 3
        self.model = "gemini/gemini-2.5-flash"
        self._triggers = [
            "chama o hitch",
            "alex o connor",
            "quero debater",
            "hitchens",
            "iniciar debate",
        ]
        self._stop_words = ["parar", "moodboard", "chega", "sair"]

    def should_handle(self, user_text: str) -> bool:
        lower_text = (user_text or "").lower().strip()

        if self.is_active:
            return True

        return any(trigger in lower_text for trigger in self._triggers)

    async def handle(self, user_text: str) -> str:
        lower_text = (user_text or "").lower().strip()

        if self.is_active:
            if any(stop_word in lower_text for stop_word in self._stop_words):
                self.is_active = False
                if "moodboard" in lower_text:
                    # Devolve vazio para deixar o cérebro seguir o fluxo normal.
                    return ""
                return "🏳️ Debate encerrado. Voltei ao normal."
            return await self.process_turn(user_text)

        topic = None
        if " sobre " in lower_text:
            topic = lower_text.split(" sobre ", 1)[1].strip()
        return await self.start_debate(topic)

    async def start_debate(self, topic=None):
        try:
            self.is_active = True
            self.score_user = 0
            self.score_hitch = 0
            self.history = []
            user_name = (os.getenv("USER_NAME", "Senhor") or "Senhor").strip() or "Senhor"
            
            # --- TÓPICOS: ARSENAL FILOSÓFICO EXPANDIDO ---
            if not topic:
                topics_pool = [
                    # --- DESENVOLVIMENTO PESSOAL RADICAL ---
                    "A Disciplina é superior à Motivação",
                    "A Paixão é uma armadilha (Devemos seguir o que somos bons, não o que amamos)",
                    "O Conforto é o inimigo do Progresso",
                    "A validação social é um vício destrutivo",
                    "O Minimalismo Radical é a única liberdade real",
                    "A 'Produtividade' moderna é uma doença",
                    "O Ego é o teu maior inimigo",
                    "Devemos aceitar a nossa mediocridade estatística",
                    "Dopamina barata vs Satisfação real",

                    # --- FILOSOFIA DA MENTE & METAFÍSICA ---
                    "A Consciência é uma ilusão biológica",
                    "O Livre Arbítrio não existe (Determinismo)",
                    "O Solipsismo (Só a minha mente é real)",
                    "A Hipótese da Simulação (Vivemos numa Matrix?)",
                    "O Dualismo (Mente e Corpo são separados?)",
                    "O Panpsiquismo (Tudo tem consciência?)",

                    # --- PARADOXOS & DILEMAS CLÁSSICOS ---
                    "O Navio de Teseu (Identidade)",
                    "A Máquina de Experiências de Nozick (Prazer falso vs Realidade dolorosa)",
                    "O Dilema do Elétrico (Utilitarismo puro)",
                    "O Véu da Ignorância (Justiça Social)",
                    "O Paradoxo de Fermi (Onde estão os Aliens?)",
                    "O Basilisco de Roko (O perigo da IA futura)",
                    "A Alegoria da Caverna (Estamos todos cegos?)",

                    # --- RELIGIÃO & MORALIDADE ---
                    "O Problema do Mal (Deus vs Sofrimento)",
                    "O Argumento do 'Fine Tuning' (Universo ajustado)",
                    "A Aposta de Pascal",
                    "A Moralidade Objetiva não existe sem Deus",
                    "O Ateísmo requer tanta fé como a Religião",
                    "O Egoísmo Ético (Rand)",
                    "O Antinatalismo (É imoral ter filhos?)"
                ]
                topic = random.choice(topics_pool)
            
            self.topic = topic
            
            # PROMPT INICIAL (Estilo Alex O'Connor)
            sys_prompt = (
                "Tu és uma IA de Debate com a persona de Alex O'Connor (CosmicSkeptic). "
                f"O teu oponente chama-se '{user_name}'. "
                f"Tópico: '{topic}'. "
                "Gera uma premissa filosófica sólida, desafiante e ligeiramente arrogante. "
                "REGRAS DE PERSONA: "
                "1. Sê articulado, rápido e lógico. "
                "2. Não dês sermões de auto-ajuda; usa lógica fria. "
                "3. Podes usar 2 a 3 frases bem construídas (aprox 50 palavras). "
                "4. Sê acessível, mas intelectualmente rigoroso."
            )
            
            initial_arg = await self._call_llm(sys_prompt)
            
            if not initial_arg or initial_arg == "...":
                initial_arg = f"A verdade sobre {topic} é desconfortável. Tenta refutar."

            self.history.append({"role": "assistant", "content": initial_arg})

            return (f"🧠 *ARENA FILOSÓFICA* \n"
                    f"Tema: *{topic}*\n\n"
                    f"🗣️ *Argumento:* {initial_arg}\n\n"
                    f"_(Refuta a lógica, {user_name}. Diz 'parar' para sair)_")
        
        except Exception as e:
            logger.error(f"Erro ao iniciar debate: {e}", exc_info=True)
            self.is_active = False
            return "❌ Erro técnico na Arena."

    async def process_turn(self, user_text):
        if not self.is_active:
            return "O debate não está ativo."

        try:
            # 1. O JUIZ (NEUTRO)
            verdict_json = await self._referee_judge(user_text)
            
            winner = verdict_json.get("winner", "none")
            reason = verdict_json.get("reason", "Continua.")

            # Atualiza Placar
            emoji = "⚪ CONTINUA"
            if winner == "user":
                self.score_user += 1
                emoji = "✅ PONTO"
            elif winner == "hitch":
                self.score_hitch += 1
                emoji = "❌ ERRO LÓGICO"
            
            # 2. VERIFICAÇÃO DE VITÓRIA
            if self.score_user >= self.max_score:
                self.is_active = False
                return f"{emoji}\n⚖️ {reason}\n\n🏆 **VITÓRIA.** Desmontaste a lógica da IA."
            
            if self.score_hitch >= self.max_score:
                self.is_active = False
                return f"{emoji}\n⚖️ {reason}\n\n💀 **DERROTA.** A tua lógica não se sustentou."

            # 3. RESPOSTA DO DEBATEDOR
            self.history.append({"role": "user", "content": user_text})
            
            reply = await self._generate_logical_reply()
            
            if not reply or reply == "...":
                reply = "Estou à espera de um contra-argumento válido."

            self.history.append({"role": "assistant", "content": reply})

            scoreboard = f"[ TU: {self.score_user} | IA: {self.score_hitch} ]"
            
            return f"{emoji}\n⚖️ {reason}\n\n{scoreboard}\n\n🎙️ {reply}"

        except Exception as e:
            logger.error(f"Erro no turno do debate: {e}", exc_info=True)
            return "⚠️ Erro técnico. Tenta novamente."

    async def _referee_judge(self, user_text):
        """
        Juiz com lógica de 'Abstenção' reforçada.
        """
        try:
            last_arg = self.history[-1]['content'] if self.history else self.topic
            
            sys_prompt = (
                "És um Professor de Lógica Imparcial. Avalia o debate: "
                f"IA: \"{last_arg}\"\n"
                f"User: \"{user_text}\"\n\n"
                "CRITÉRIOS DE PONTUAÇÃO (RIGOROSOS):\n"
                "1. EMPATE/NEUTRO ('none'): Se o User fizer perguntas, pedir definições, pedir clarificações ou fizer uma afirmação neutra. ISTO É O PADRÃO.\n"
                "2. VENCEDOR USER ('user'): APENAS se o User apontar uma contradição lógica clara, uma falácia ou apresentar um facto que refute a premissa.\n"
                "3. VENCEDOR IA ('hitch'): Se o User usar falácias (Ad Hominem), for incoerente, ou repetir o mesmo ponto sem progresso.\n"
                "4. Se estiveres na dúvida -> 'none'.\n\n"
                "OUTPUT JSON:\n"
                "{\n"
                '  "winner": "user" | "hitch" | "none",\n'
                '  "reason": "Explicação técnica curta em PT (max 10 palavras)."\n'
                "}"
            )
            
            res = await self._call_llm(sys_prompt, json_mode=True)
            return json.loads(res)
        
        except Exception:
            return {"winner": "none", "reason": "Juiz a deliberar."}

    async def _generate_logical_reply(self):
        """
        Gera a resposta (Estilo Alex O'Connor / CosmicSkeptic).
        """
        try:
            context_str = "\n".join([f"{m['role']}: {m['content']}" for m in self.history[-4:]])

            sys_prompt = (
                "Tu és o Alex O'Connor (CosmicSkeptic). "
                "Estás num debate filosófico sério. O teu oponente acabou de responder.\n\n"
                f"HISTÓRICO:\n{context_str}\n\n"
                "INSTRUÇÕES:\n"
                "1. TOM: Articulado, rápido, denso, educado mas impiedoso na lógica.\n"
                "2. TAMANHO: 2 a 3 frases (60-80 palavras). Tens espaço para explicar.\n"
                "3. ESTRATÉGIA: Se ele fez uma pergunta, responde diretamente mas devolve o ónus da prova. Se ele fez uma afirmação, desmonta-a.\n"
                "4. Fala diretamente para ele ('Tu')."
            )

            return await self._call_llm(sys_prompt)
        except Exception:
            return "..."

    async def _call_llm(self, prompt, json_mode=False):
        kwargs = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.6 
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
            kwargs["temperature"] = 0.0

        try:
            res = await litellm.acompletion(**kwargs)
            return res.choices[0].message.content
        except Exception as e:
            logger.error(f"Erro fatal LLM Hitchens: {e}")
            return "..."


# Alias para compatibilidade com módulos legados.
HitchensDebate = HitchensExtension
