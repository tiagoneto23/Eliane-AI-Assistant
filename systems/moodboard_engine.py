import os
import random
from PIL import Image, ImageOps


class MoodboardEngine:
    def __init__(self):
        pass

    def generate_morning_collage(self):
        # 1. Configurar Caminhos
        dir_atual = os.path.dirname(os.path.abspath(__file__))
        raiz_projeto = os.path.dirname(dir_atual)
        base_dir = os.path.join(raiz_projeto, "assets", "moodboard")
        output_path = os.path.join(raiz_projeto, "assets", "daily_mood.jpg")

        # 2. Verificar Imagens
        if not os.path.exists(base_dir):
            os.makedirs(base_dir, exist_ok=True)
            return None, f"Erro: Pasta '{base_dir}' vazia."

        imagens = [os.path.join(base_dir, f) for f in os.listdir(base_dir) if
                   f.lower().endswith(('jpg', 'png', 'jpeg'))]

        if len(imagens) < 8:
            return None, f"Erro: Preciso de 8 imagens em 'assets/moodboard'. Encontrei {len(imagens)}."

        # 3. Gerar
        try:
            selecionadas = random.sample(imagens, 8)
            moodboard = Image.new('RGB', (1200, 1200), (255, 255, 255))

            # Layout simples para teste
            slots = [
                (0, 0, 400, 400), (400, 0, 400, 400), (800, 0, 400, 400),
                (0, 400, 600, 400), (600, 400, 600, 400),
                (0, 800, 400, 400), (400, 800, 400, 400), (800, 800, 400, 400)
            ]

            for i, path in enumerate(selecionadas):
                img = Image.open(path).convert('RGB')
                bx, by, bw, bh = slots[i]
                img = ImageOps.fit(img, (bw - 10, bh - 10), method=Image.Resampling.LANCZOS)
                moodboard.paste(img, (bx + 5, by + 5))

            moodboard.save(output_path)
            return output_path, "Gerado."

        except Exception as e:
            return None, f"Erro PIL: {e}"