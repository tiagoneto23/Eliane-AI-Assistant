"""
morning_briefing.py Ã¢â‚¬â€ Briefing Matinal com integraÃƒÂ§ÃƒÂ£o profunda do FomoRadar.

AlteraÃƒÂ§ÃƒÂµes desta versÃƒÂ£o:
  Ã¢â‚¬Â¢ run() ÃƒÂ© agora async Ã¢â‚¬â€ pode ser await-ado diretamente pelo cron job WhatsApp/Twilio
    sem conflito de event loop.
  Ã¢â‚¬Â¢ _fetch_fomo_opportunities() lÃƒÂª o SQLite em asyncio.to_thread para isolar I/O
    sÃƒÂ­ncrono do loop assÃƒÂ­ncrono.
  Ã¢â‚¬Â¢ A chamada ao ElianeBrain passa a ser await-ada diretamente (sem asyncio.run).
  Ã¢â‚¬Â¢ Never Silent Failure: qualquer mÃƒÂ³dulo pode falhar sem abortar o briefing.
"""

import asyncio
import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from core.database import get_db_client

# --- IMPORTAÃƒâ€¡ÃƒÆ’O SEGURA DOS SISTEMAS ---
try:
    from core.brain import ElianeBrain
    from core.tool_registry import ToolRegistry
except ImportError:
    ElianeBrain = None
    ToolRegistry = None

try:
    from systems.moodboard_engine import MoodboardEngine
except ImportError:
    MoodboardEngine = None

try:
    from systems.goals import GoalsAndTasksManager
except ImportError:
    GoalsAndTasksManager = None

try:
    from systems.calendar_driver import CalendarDriver
except ImportError:
    CalendarDriver = None

# ConfiguraÃƒÂ§ÃƒÂ£o de Logs
logger = logging.getLogger(__name__)

# Categorias de alto valor para a query de proximidade de eventos
_FOMO_HIGH_VALUE_CATEGORIES = ("DINHEIRO_EXTRA", "BOLSA/APOIO", "CASTING")


# =========================================================
# HELPERS INTERNOS DE ACESSO AO SQLite
# (executados em thread separada para nÃƒÂ£o bloquear o event loop)
# =========================================================

def _sync_fetch_fomo_opportunities() -> str:
    """
    FunÃƒÂ§ÃƒÂ£o SÃƒÂNCRONA que faz as queries ao SQLite do FomoRadar.
    Deve ser chamada sempre via asyncio.to_thread ou ThreadPoolExecutor.

    Retorna uma string formatada com:
      Ã¢â‚¬Â¢ Itens de prioridade ALTA descobertos nos ÃƒÂºltimos 2 dias.
      Ã¢â‚¬Â¢ Itens das categorias chave com evento nos prÃƒÂ³ximos 14 dias.
    """
    resultado_linhas: list[str] = []

    try:
        with get_db_client() as conn:
            conn.row_factory = sqlite3.Row

            # ------------------------------------------------------------------
            # Query 1: Prioridade ALTA Ã¢â‚¬â€ descobertos nos ÃƒÂºltimos 2 dias
            # ------------------------------------------------------------------
            dois_dias_atras = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")

            cursor = conn.execute(
                """
                SELECT titulo, categoria, local, cidade, data_evento,
                       horario, preco, link, porque_deveria_ir
                FROM eventos
                WHERE prioridade = 'ALTA'
                  AND data_descoberta >= ?
                ORDER BY data_descoberta DESC
                LIMIT 10
                """,
                (dois_dias_atras,),
            )
            rows_alta = cursor.fetchall()

            if rows_alta:
                resultado_linhas.append(
                    f"Ã°Å¸â€Â´ FOMO Ã¢â‚¬â€ PRIORIDADE ALTA (ÃƒÂºltimas 48h):"
                )
                for row in rows_alta:
                    cidade_tag = f" [{row['cidade']}]" if row["cidade"] else ""
                    resultado_linhas.append(
                        f"  Ã¢â‚¬Â¢ {row['titulo']}{cidade_tag} | "
                        f"Data: {row['data_evento'] or 'N/A'} | "
                        f"Ã°Å¸â€œÂ {row['local'] or '?'} | "
                        f"Ã°Å¸â€™Â° {row['preco'] or '?'} | "
                        f"Ã°Å¸â€â€” {row['link'] or 'sem link'}"
                    )
                    if row["porque_deveria_ir"]:
                        resultado_linhas.append(
                            f"    Ã¢â€ Â³ {row['porque_deveria_ir'][:120]}"
                        )
            else:
                resultado_linhas.append(
                    "Ã°Å¸â€Â´ FOMO ALTA: Sem novidades de prioridade ALTA nas ÃƒÂºltimas 48h."
                )

            # ------------------------------------------------------------------
            # Query 2: Categorias chave Ã¢â‚¬â€ eventos nos prÃƒÂ³ximos 14 dias
            # ------------------------------------------------------------------
            hoje = datetime.now().strftime("%Y-%m-%d")
            em_14_dias = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")

            placeholders = ", ".join("?" * len(_FOMO_HIGH_VALUE_CATEGORIES))
            cursor = conn.execute(
                f"""
                SELECT titulo, categoria, local, cidade, data_evento,
                       horario, preco, link, porque_deveria_ir, prioridade
                FROM eventos
                WHERE categoria IN ({placeholders})
                  AND data_evento >= ?
                  AND data_evento <= ?
                ORDER BY data_evento ASC
                LIMIT 10
                """,
                (*_FOMO_HIGH_VALUE_CATEGORIES, hoje, em_14_dias),
            )
            rows_proximos = cursor.fetchall()

            if rows_proximos:
                resultado_linhas.append(
                    "\nÃ°Å¸â€™Â¸ FOMO Ã¢â‚¬â€ DINHEIRO/BOLSAS/CASTINGS nos prÃƒÂ³ximos 14 dias:"
                )
                for row in rows_proximos:
                    cidade_tag = f" [{row['cidade']}]" if row["cidade"] else ""
                    prio_tag = f" Ã¢Â­Â" if row["prioridade"] == "ALTA" else ""
                    resultado_linhas.append(
                        f"  Ã¢â‚¬Â¢ {row['titulo']}{cidade_tag}{prio_tag} | "
                        f"Data: {row['data_evento'] or 'N/A'} | "
                        f"Cat: {row['categoria']} | "
                        f"Ã°Å¸â€™Â° {row['preco'] or '?'} | "
                        f"Ã°Å¸â€â€” {row['link'] or 'sem link'}"
                    )
                    if row["porque_deveria_ir"]:
                        resultado_linhas.append(
                            f"    Ã¢â€ Â³ {row['porque_deveria_ir'][:120]}"
                        )
            else:
                resultado_linhas.append(
                    "\nÃ°Å¸â€™Â¸ FOMO: Sem eventos de Dinheiro/Bolsas/Castings nos prÃƒÂ³ximos 14 dias."
                )

    except sqlite3.Error as exc:
        logger.error(
            "[FomoOpportunities] Erro SQLite ao consultar cofre: %s",
            exc,
            exc_info=True,
        )
        return "(Radar Fomo IndisponÃƒÂ­vel Ã¢â‚¬â€ erro ao ler base de dados)"
    except Exception as exc:
        logger.error(
            "[FomoOpportunities] Erro inesperado ao consultar cofre: %s",
            exc,
            exc_info=True,
        )
        return "(Radar Fomo IndisponÃƒÂ­vel Ã¢â‚¬â€ erro interno)"

    return "\n".join(resultado_linhas) if resultado_linhas else "(Radar Fomo: sem dados relevantes)"


# =========================================================
# CLASSE PRINCIPAL
# =========================================================

class MorningBriefing:
    def __init__(self):
        self.registry = ToolRegistry() if ToolRegistry else None
        self.brain    = ElianeBrain(self.registry) if ElianeBrain else None

        self.moodboard = MoodboardEngine()      if MoodboardEngine      else None
        self.goals     = GoalsAndTasksManager() if GoalsAndTasksManager else None
        self.calendar  = CalendarDriver()       if CalendarDriver       else None

    # -----------------------------------------------------------------------
    # UTILS
    # -----------------------------------------------------------------------

    def _get_date_str(self) -> str:
        """Retorna a data formatada (Ex: SÃƒÂ¡bado, 24 Janeiro)."""
        return datetime.now().strftime("%A, %d %B")

    # -----------------------------------------------------------------------
    # FETCH FOMO OPPORTUNITIES (async Ã¢â‚¬â€ com escape hatch via to_thread)
    # -----------------------------------------------------------------------

    async def _fetch_fomo_opportunities(self) -> str:
        """
        MÃƒÂ©todo assÃƒÂ­ncrono que delega a leitura sÃƒÂ­ncrona do SQLite para uma
        thread separada, garantindo que o event loop da aplicacao nao fica bloqueado.

        Contrato de Never Silent Failure:
        Ã¢â‚¬Â¢ Qualquer excepÃƒÂ§ÃƒÂ£o interna ao _sync_fetch_fomo_opportunities retorna
          uma string descritiva em vez de propagar.
        Ã¢â‚¬Â¢ Se o prÃƒÂ³prio asyncio.to_thread falhar (situaÃƒÂ§ÃƒÂ£o extremamente rara),
          este mÃƒÂ©todo tambÃƒÂ©m captura e retorna string segura.
        """
        try:
            result = await asyncio.to_thread(_sync_fetch_fomo_opportunities)
            return result
        except Exception as exc:
            logger.error(
                "[FomoOpportunities] Falha catastrÃƒÂ³fica no escape hatch de threading: %s",
                exc,
                exc_info=True,
            )
            return "(Radar Fomo IndisponÃƒÂ­vel)"

    # -----------------------------------------------------------------------
    # MÃƒâ€°TODOS DE RECOLHA DE DADOS (async com tratamento individual de erros)
    # -----------------------------------------------------------------------

    async def _get_agenda_text(self) -> str:
        if not self.calendar:
            return "Ã°Å¸â€œâ€¦ Agenda: MÃƒÂ³dulo nÃƒÂ£o carregado."
        try:
            # CalendarDriver pode ser sÃƒÂ­ncrono; isola em thread se necessÃƒÂ¡rio
            return await asyncio.to_thread(self.calendar.get_upcoming_events)
        except Exception as exc:
            logger.error("[MorningBriefing] Erro ao ler agenda: %s", exc, exc_info=True)
            return "Ã°Å¸â€œâ€¦ Agenda: Erro ao ler dados."

    async def _get_goals_text(self) -> str:
        if not self.goals:
            return "Ã°Å¸Å½Â¯ Metas: MÃƒÂ³dulo nÃƒÂ£o carregado."
        try:
            return await asyncio.to_thread(self.goals.list_all)
        except Exception as exc:
            logger.error("[MorningBriefing] Erro ao ler metas: %s", exc, exc_info=True)
            return "Ã°Å¸Å½Â¯ Metas: Erro ao ler dados."

    async def _generate_moodboard(self) -> Optional[str]:
        if not self.moodboard:
            return None
        try:
            logger.info("[MorningBriefing] A gerar Moodboard...")
            path, _ = await asyncio.to_thread(self.moodboard.generate_morning_collage)
            if path:
                logger.info("[MorningBriefing] Moodboard gerado: %s", path)
                return path
            logger.warning("[MorningBriefing] Moodboard retornou caminho vazio.")
            return None
        except Exception as exc:
            logger.error(
                "[MorningBriefing] Erro ao gerar Moodboard: %s", exc, exc_info=True
            )
            return None

    # -----------------------------------------------------------------------
    # RUN Ã¢â‚¬â€ MÃƒÂ©todo principal (ASYNC)
    # -----------------------------------------------------------------------

    async def run(self) -> tuple[str, Optional[str]]:
        """
        Executa o Briefing Matinal de forma assÃƒÂ­ncrona.
        Retorna: (texto_final, caminho_da_imagem_ou_None)

        Garantias:
        Ã¢â‚¬Â¢ Nunca lanÃƒÂ§a excepÃƒÂ§ÃƒÂ£o Ã¢â‚¬â€ o cron job recebe sempre um resultado.
        Ã¢â‚¬Â¢ Cada mÃƒÂ³dulo falha de forma isolada.
        Ã¢â‚¬Â¢ A chamada ao ElianeBrain ÃƒÂ© await-ada directamente (sem asyncio.run).
        Ã¢â‚¬Â¢ Leituras de SQLite e I/O sÃƒÂ­ncrono sÃƒÂ£o executados em asyncio.to_thread.
        """
        logger.info("[MorningBriefing] Ã°Å¸Å’â€¦ A preparar Morning Briefing...")

        # ------------------------------------------------------------------
        # 1. RECOLHA DE DADOS Ã¢â‚¬â€ Todos em paralelo para velocidade mÃƒÂ¡xima
        # ------------------------------------------------------------------
        agenda_task     = asyncio.create_task(self._get_agenda_text())
        goals_task      = asyncio.create_task(self._get_goals_text())
        moodboard_task  = asyncio.create_task(self._generate_moodboard())
        fomo_task       = asyncio.create_task(self._fetch_fomo_opportunities())

        agenda_text, goals_text, image_path, fomo_text = await asyncio.gather(
            agenda_task,
            goals_task,
            moodboard_task,
            fomo_task,
            return_exceptions=False,  # excepÃƒÂ§ÃƒÂµes jÃƒÂ¡ sÃƒÂ£o tratadas internamente
        )

        logger.info("[MorningBriefing] Dados recolhidos. FomoRadar: %d chars", len(fomo_text))

        # ------------------------------------------------------------------
        # 2. GERAÃƒâ€¡ÃƒÆ’O DO TEXTO COM O CÃƒâ€°REBRO
        # ------------------------------------------------------------------
        final_text = ""
        try:
            if self.brain:
                system_prompt = f"""
Gera o Briefing Matinal para o User.
Data: {self._get_date_str()}

=== DADOS DO SISTEMA ===

{agenda_text}

{goals_text}

=== FOMO RADAR Ã¢â‚¬â€ OPORTUNIDADES ATIVAS ===
{fomo_text}

=== INSTRUÃƒâ€¡Ãƒâ€¢ES ===
1. SÃƒÂª motivadora mas estoica (Estilo Marcus Aurelius).
2. Resume a agenda e destaca a prioridade do dia.
3. Se a agenda estiver vazia, sugere foco nas Metas.
4. Destaca a oportunidade mais acionÃƒÂ¡vel e urgente do FomoRadar no teu resumo \
   Ã¢â‚¬â€ inclui o tÃƒÂ­tulo, a data e o link se disponÃƒÂ­vel.
5. Se o FomoRadar estiver indisponÃƒÂ­vel, omite essa secÃƒÂ§ÃƒÂ£o silenciosamente.
6. SÃƒÂª breve (MÃƒÂ¡ximo 3 parÃƒÂ¡grafos).
7. ComeÃƒÂ§a com "Ã°Å¸Å’â€¦ Bom dia."
"""
                # Simula input do utilizador com o contexto completo injetado
                user_simulation = (
                    f"Gera o meu briefing matinal. "
                    f"Agenda: {agenda_text} | "
                    f"Metas: {goals_text} | "
                    f"FomoRadar: {fomo_text}"
                )

                # await directo Ã¢â‚¬â€ estamos dentro de um contexto async, sem asyncio.run
                final_text = await self.brain.process_input(
                    user_text=user_simulation,
                    context="SISTEMA: Este ÃƒÂ© um pedido automÃƒÂ¡tico de Cron Job. SÃƒÂª direta.",
                )

                # Limpeza: Remove prefixos de imagem se o cÃƒÂ©rebro os incluir
                if final_text and "IMAGE_PATH::" in final_text:
                    final_text = final_text.split("IMAGE_PATH::")[0].strip()

            else:
                # Modo de seguranÃƒÂ§a Ã¢â‚¬â€ sem ElianeBrain
                fomo_section = (
                    f"\n\n{fomo_text}"
                    if "IndisponÃƒÂ­vel" not in fomo_text and "sem dados" not in fomo_text
                    else ""
                )
                final_text = (
                    f"Ã°Å¸Å’â€¦ **Bom dia (Modo de SeguranÃƒÂ§a)**\n\n"
                    f"{agenda_text}\n\n"
                    f"{goals_text}"
                    f"{fomo_section}\n\n"
                    "(CÃƒÂ©rebro Offline)"
                )

        except Exception as exc:
            logger.error(
                "[MorningBriefing] Erro ao gerar texto do Briefing: %s",
                exc,
                exc_info=True,
            )
            # Fallback mÃƒÂ­nimo garantido Ã¢â‚¬â€ o utilizador recebe sempre alguma coisa
            final_text = (
                f"Ã°Å¸Å’â€¦ **Bom dia.**\n"
                f"Confere a tua agenda:\n{agenda_text}\n\n"
                f"{goals_text}"
            )

        logger.info("[MorningBriefing] Ã¢Å“â€¦ Morning Briefing concluÃƒÂ­do.")
        return final_text, image_path

