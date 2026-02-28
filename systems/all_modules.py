import json
import os
import random
from datetime import datetime, timedelta
from PIL import Image, ImageOps

class StudyEngine:
    def __init__(self):
        self.db_path = "data/study_sessions.json"
        os.makedirs("data", exist_ok=True)
        if not os.path.exists(self.db_path):
            with open(self.db_path, 'w') as f: json.dump([], f)

    def schedule_study_session(self, subject: str, duration: int) -> tuple:
        sessions = self._load()
        now = datetime.now()
        next_review = now + timedelta(days=1)
        next_review_iso = next_review.strftime("%Y-%m-%d %H:%M")
        
        entry = {"subject": subject, "duration": duration, "date": now.isoformat(), "next_review": next_review.isoformat()}
        sessions.append(entry)
        self._save(sessions)
        return f"📚 Sessão registada: {subject}.", next_review_iso

    def get_next_review(self) -> str:
        sessions = self._load()
        if not sessions: return "Nada para estudar."
        sessions.sort(key=lambda x: x['next_review'], reverse=True)
        latest = sessions[0]
        dt = datetime.fromisoformat(latest['next_review'])
        return f"📚 Próxima: {latest['subject']} em {dt.strftime('%d/%m %H:%M')}"

    def _load(self):
        try:
            with open(self.db_path, 'r') as f: return json.load(f)
        except: return []
    def _save(self, data):
        with open(self.db_path, 'w') as f: json.dump(data, f, indent=2)


import os
import random
from PIL import Image, ImageOps


class MoodboardEngine:
    def __init__(self):
        pass

    def generate_morning_collage(self):
        """
        Versão 6.0 (Full Mosaic - 8 Imagens):
        - Layout Mosaico: 3 topo + 2 meio + 3 fundo.
        - Preenchimento total do canvas com margens finas.
        """

        # --- 1. Caminhos Absolutos ---
        # Garante que aponta para a raiz do projeto corretamente
        dir_atual = os.path.dirname(os.path.abspath(__file__))
        raiz_projeto = os.path.dirname(dir_atual)  # Sobe de 'systems' para a raiz

        base_dir = os.path.join(raiz_projeto, "assets", "moodboard")
        output_path = os.path.join(raiz_projeto, "assets", "daily_mood.jpg")

        # --- 2. Configurações do Canvas ---
        LARGURA_CANVAS = 1200
        ALTURA_CANVAS = 1200
        COR_FUNDO = (255, 255, 255)  # Branco
        GAP = 15  # Espaço pequeno entre as fotos

        # --- 3. Definir Slots (Layout 3-2-3) ---
        # Formato: (x, y, largura_bruta, altura_bruta)
        slots_brutos = [
            # Linha 1 (3 quadrados)
            (0, 0, 400, 400),
            (400, 0, 400, 400),
            (800, 0, 400, 400),
            # Linha 2 (2 retângulos)
            (0, 400, 600, 400),
            (600, 400, 600, 400),
            # Linha 3 (3 quadrados)
            (0, 800, 400, 400),
            (400, 800, 400, 400),
            (800, 800, 400, 400)
        ]

        QTD_A_USAR = 8

        # --- 4. Encontrar Imagens ---
        imagens_disponiveis = []
        if not os.path.exists(base_dir):
            # Cria a pasta se não existir para evitar erros futuros
            os.makedirs(base_dir, exist_ok=True)
            return None, f"Erro: A pasta '{base_dir}' não existia (criei-a agora). Coloque imagens lá."

        for root, dirs, files in os.walk(base_dir):
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                    imagens_disponiveis.append(os.path.join(root, file))

        if len(imagens_disponiveis) < QTD_A_USAR:
            return None, f"Senhor, preciso de pelo menos 8 imagens em '{base_dir}' para encher este mosaico. Só encontrei {len(imagens_disponiveis)}."

        selecionadas = random.sample(imagens_disponiveis, QTD_A_USAR)

        # --- 5. Gerar Moodboard ---
        try:
            moodboard = Image.new('RGB', (LARGURA_CANVAS, ALTURA_CANVAS), color=COR_FUNDO)
            print(f"🖼️ A gerar Mosaico Full (8 imagens)...")

            for i, caminho_img in enumerate(selecionadas):
                try:
                    img = Image.open(caminho_img).convert('RGB')

                    # Pega nas coordenadas brutas
                    bx, by, bw, bh = slots_brutos[i]

                    # Aplica o GAP (margem)
                    x = bx + (GAP // 2)
                    y = by + (GAP // 2)
                    w = bw - GAP
                    h = bh - GAP

                    # Corta e redimensiona (Smart Crop)
                    img_final = ImageOps.fit(img, (w, h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))

                    moodboard.paste(img_final, (x, y))

                except Exception as e:
                    print(f"⚠️ Erro na imagem {i}: {e}")
                    continue

            # --- 6. Guardar ---
            # Adiciona uma borda final branca à volta de tudo para emoldurar
            moodboard = ImageOps.expand(moodboard, border=20, fill='white')
            moodboard.save(output_path, quality=95)

            # RETORNO IMPORTANTE: O caminho tem de ser o primeiro elemento!
            return output_path, "Moodboard Mosaico (8 Imagens) gerado."

        except Exception as e:
            return None, f"Erro ao guardar moodboard: {e}"

